#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Author Database - 作者信息库
存储常用合作者信息，支持按中英文名查找并自动构建 author_info.json

数据库位置: ~/.claude/author_database.json
"""

import os
import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# Windows 下强制 stdout/stderr 使用 UTF-8，避免中文和特殊符号编码错误
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DB_PATH = Path.home() / ".claude" / "author_database.json"


# ─────────────────────────── 数据库 I/O ───────────────────────────

def load_db() -> Dict:
    """加载数据库，不存在则返回空库"""
    if DB_PATH.exists():
        with open(DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"version": "1.0", "authors": {}, "aliases": {}}


def save_db(db: Dict):
    """保存数据库"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db["last_updated"] = datetime.now().strftime("%Y-%m-%d")
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


# ─────────────────────────── 查找逻辑 ───────────────────────────

def resolve_name(db: Dict, query: str) -> Optional[str]:
    """
    将查询名解析为数据库主键。
    优先级：精确匹配主键 → aliases 表 → 不区分大小写匹配主键/aliases
    """
    # 精确匹配主键
    if query in db["authors"]:
        return query

    # aliases 精确匹配
    aliases = db.get("aliases", {})
    if query in aliases:
        return aliases[query]

    # 不区分大小写
    query_lower = query.lower()
    for key in db["authors"]:
        if key.lower() == query_lower:
            return key
    for alias, primary in aliases.items():
        if alias.lower() == query_lower:
            return primary

    return None


def get_author(query: str, db: Dict = None) -> Optional[Dict]:
    """按名字（中/英）查询作者 profile"""
    if db is None:
        db = load_db()
    primary = resolve_name(db, query)
    if primary:
        return db["authors"][primary]
    return None


# ─────────────────────────── CRUD ───────────────────────────

def add_author(profile: Dict) -> Tuple[bool, str]:
    """
    添加或更新作者。
    自动注册 name_en 和 name_cn 到 aliases 表。
    返回 (成功, 消息)
    """
    name = (profile.get("name") or "").strip()
    if not name:
        return False, "作者姓名 (name) 不能为空"

    db = load_db()
    is_update = name in db["authors"]

    profile = dict(profile)  # 不修改原始对象
    profile["name"] = name
    profile["last_updated"] = datetime.now().strftime("%Y-%m-%d")

    # 注册别名
    aliases = db.setdefault("aliases", {})
    for field in ("name_en", "name_cn"):
        alt = (profile.get(field) or "").strip()
        if alt and alt != name:
            aliases[alt] = name

    db["authors"][name] = profile
    save_db(db)

    action = "更新" if is_update else "新增"
    return True, f"[OK] 已{action}作者: {name}"


def remove_author(query: str) -> Tuple[bool, str]:
    """删除作者及其所有 aliases"""
    db = load_db()
    primary = resolve_name(db, query)
    if not primary:
        return False, f"未找到作者: {query}"

    del db["authors"][primary]

    # 清理 aliases
    aliases = db.get("aliases", {})
    stale = [k for k, v in aliases.items() if v == primary]
    for k in stale:
        del aliases[k]

    save_db(db)
    return True, f"[OK] 已删除: {primary}"


# ─────────────────────────── 构建 author_info.json ───────────────────────────

def build_author_info(
    author_names: List[str],
    corresponding_name: str,
    title: str = "",
    conflict_of_interest: str = "The authors declare no competing interests.",
    output_path: str = "author_info.json"
) -> Dict:
    """
    从数据库按顺序组装 author_info.json。

    - affiliations 自动去重并编号
    - 库中有 bio 字段时自动填充 author_bios
    - 找不到的作者打印警告并跳过
    """
    db = load_db()

    aff_index: Dict[str, int] = {}   # affiliation_text -> 1-based 编号
    aff_list: List[str] = []
    authors_out: List[Dict] = []
    missing: List[str] = []
    bios_out: List[Dict] = []

    for name in author_names:
        profile = get_author(name, db)
        if not profile:
            missing.append(name)
            continue

        # 处理 affiliations
        author_affils = profile.get("affiliations") or []
        aff_ids = []
        for aff in author_affils:
            if aff not in aff_index:
                aff_list.append(aff)
                aff_index[aff] = len(aff_list)
            aff_ids.append(str(aff_index[aff]))

        is_corr = (profile["name"] == corresponding_name or name == corresponding_name)
        entry = {
            "name": profile["name"],
            "affiliation": ",".join(aff_ids),
            "is_corresponding": is_corr,
            "email": profile.get("email", ""),
        }
        if profile.get("orcid"):
            entry["orcid"] = profile["orcid"]

        authors_out.append(entry)

        # Author bio
        if profile.get("bio"):
            bios_out.append({"name": profile["name"], "bio": profile["bio"]})

    if missing:
        print(f"[WARN] 以下作者在数据库中未找到，已跳过: {', '.join(missing)}", file=sys.stderr)

    # 通讯作者详情
    corr_profile = get_author(corresponding_name, db)
    if corr_profile:
        corresponding = {
            "name": corr_profile["name"],
            "email": corr_profile.get("email", ""),
            "affiliation": (corr_profile.get("affiliations") or [""])[0],
        }
    else:
        print(f"[WARN] 通讯作者 '{corresponding_name}' 在数据库中未找到", file=sys.stderr)
        corresponding = {"name": corresponding_name, "email": "", "affiliation": ""}

    result = {
        "title": title,
        "authors": authors_out,
        "affiliations": aff_list,
        "corresponding": corresponding,
        "conflict_of_interest": conflict_of_interest,
    }
    if bios_out:
        result["author_bios"] = bios_out

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"[OK] author_info.json 已生成: {output_path}")

    return result


# ─────────────────────────── CLI ───────────────────────────

def cmd_add(args):
    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)
    elif args.json:
        data = json.loads(args.json)
    else:
        print("从 stdin 读取 JSON...")
        data = json.load(sys.stdin)

    # 支持单个对象或列表（批量导入）
    profiles = data if isinstance(data, list) else [data]
    for profile in profiles:
        ok, msg = add_author(profile)
        print(msg)


def cmd_get(args):
    profile = get_author(args.name)
    if profile:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        print(f"未找到作者: {args.name}", file=sys.stderr)
        sys.exit(1)


def cmd_list(args):
    db = load_db()
    authors = db.get("authors", {})
    if not authors:
        print("作者库为空")
        return
    print(f"共 {len(authors)} 位作者:\n")
    for name, p in authors.items():
        name_en = p.get("name_en", "")
        email = p.get("email", "")
        affils = p.get("affiliations") or []
        first_aff = affils[0][:50] if affils else ""
        en_part = f" / {name_en}" if name_en else ""
        print(f"  {name}{en_part}")
        print(f"    邮箱: {email}")
        if first_aff:
            print(f"    单位: {first_aff}")
        print()


def cmd_remove(args):
    ok, msg = remove_author(args.name)
    print(msg)
    if not ok:
        sys.exit(1)


def cmd_build(args):
    author_names = [n.strip() for n in args.authors.split(",") if n.strip()]
    build_author_info(
        author_names=author_names,
        corresponding_name=args.corresponding,
        title=args.title or "",
        conflict_of_interest=args.coi,
        output_path=args.output,
    )


def main():
    parser = argparse.ArgumentParser(
        description="作者信息库 — 存储/查询/构建投稿作者信息",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"数据库位置: {DB_PATH}"
    )
    sub = parser.add_subparsers(dest="command", help="子命令")

    # add
    p_add = sub.add_parser("add", help="添加或更新作者")
    grp = p_add.add_mutually_exclusive_group()
    grp.add_argument("--json", "-j", help="JSON 字符串（单个或列表）")
    grp.add_argument("--file", "-f", help="JSON 文件路径")

    # get
    p_get = sub.add_parser("get", help="查询作者信息（支持中英文名）")
    p_get.add_argument("name", help="作者姓名")

    # list
    sub.add_parser("list", help="列出所有作者")

    # remove
    p_rm = sub.add_parser("remove", help="删除作者")
    p_rm.add_argument("name", help="作者姓名")

    # build-info
    p_build = sub.add_parser("build-info", help="构建 author_info.json")
    p_build.add_argument("--authors", "-a", required=True,
                         help="按顺序的作者姓名，逗号分隔，如 '张三,李四,王五'")
    p_build.add_argument("--corresponding", "-c", required=True,
                         help="通讯作者姓名")
    p_build.add_argument("--title", "-t", default="", help="论文标题")
    p_build.add_argument("--coi", default="The authors declare no competing interests.",
                         help="利益冲突声明")
    p_build.add_argument("--output", "-o", default="author_info.json",
                         help="输出文件路径（默认: author_info.json）")

    args = parser.parse_args()

    dispatch = {
        "add": cmd_add,
        "get": cmd_get,
        "list": cmd_list,
        "remove": cmd_remove,
        "build-info": cmd_build,
    }

    if args.command in dispatch:
        dispatch[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

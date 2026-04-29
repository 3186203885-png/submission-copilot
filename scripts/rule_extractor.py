#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rule Extractor - 规则提取器
此脚本不直接调用 LLM API，而是接收 Kimi 已解析好的 Schema JSON
用于保存和加载期刊规则 Schema
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Dict, Optional


# 默认 Schema 模板
DEFAULT_SCHEMA_TEMPLATE = {
    "journal_name": "",
    "journal_abbrev": "",
    "rules": {
        "manuscript": {
            "max_word_count": 7000,
            "min_word_count": 2000,
            "max_figures": 8,
            "max_tables": 6,
            "max_references": 100,
            "min_references": 15,
            "format": {
                "abstract": "structured",
                "references": "numbered"
            },
            "min_keywords": 3,
            "max_keywords": 6
        },
        "figures": {
            "allowed_formats": ["TIFF", "JPEG", "EPS", "PNG"],
            "preferred_formats": ["TIFF"],
            "min_resolution_dpi": 300,
            "recommended_dpi": 300,
            "color_mode": "RGB",
            "max_file_size_mb": 10,
            "max_count": 8
        },
        "tables": {
            "allowed_formats": ["DOCX", "XLSX"],
            "max_count": 6
        },
        "title_page": {
            "required_fields": ["title", "authors", "affiliations", "corresponding_email"],
            "max_title_length": 150,
            "recommended_title_length": 120
        },
        "cover_letter": {
            "required_elements": ["editor_name", "submission_statement", "conflict_of_interest"],
            "max_length": 1000,
            "max_words": 500
        }
    },
    "review_mode": "single_blind",
    "requires_coi": True,
    "requires_data_availability": False,
    "requires_highlights": False,
    "supports_open_access": True
}


def get_cache_path(journal_abbrev: str, cache_dir: str = ".submission_cache") -> str:
    """获取缓存文件路径"""
    os.makedirs(cache_dir, exist_ok=True)
    return os.path.join(cache_dir, f"{journal_abbrev}_schema.json")


def save_schema(schema: Dict, cache_dir: str = ".submission_cache") -> str:
    """
    保存 Schema 到本地缓存
    
    Args:
        schema: 期刊规则 Schema（由 Kimi 解析生成）
        cache_dir: 缓存目录
    
    Returns:
        str: 缓存文件路径
    """
    journal_abbrev = schema.get("journal_abbrev", "unknown")
    if not journal_abbrev:
        journal_abbrev = hashlib.md5(
            schema.get("journal_name", "unknown").encode()
        ).hexdigest()[:8]
    
    cache_path = get_cache_path(journal_abbrev, cache_dir)
    
    # 填充默认值（对于未指定的字段）
    for key, value in DEFAULT_SCHEMA_TEMPLATE.items():
        if key not in schema:
            schema[key] = value
    
    with open(cache_path, 'w', encoding='utf-8') as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    
    return cache_path


def load_schema(journal_abbrev: str, cache_dir: str = ".submission_cache") -> Optional[Dict]:
    """
    从本地缓存加载 Schema
    
    Args:
        journal_abbrev: 期刊缩写
        cache_dir: 缓存目录
    
    Returns:
        Optional[Dict]: Schema 字典，不存在则返回 None
    """
    cache_path = get_cache_path(journal_abbrev, cache_dir)
    
    if os.path.exists(cache_path):
        with open(cache_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None


def list_cached_schemas(cache_dir: str = ".submission_cache") -> list:
    """列出所有已缓存的 Schema"""
    if not os.path.exists(cache_dir):
        return []
    
    schemas = []
    for filename in os.listdir(cache_dir):
        if filename.endswith("_schema.json"):
            abbrev = filename.replace("_schema.json", "")
            schema = load_schema(abbrev, cache_dir)
            if schema:
                schemas.append({
                    "abbrev": abbrev,
                    "name": schema.get("journal_name", "Unknown")
                })
    return schemas


def main():
    """主函数"""
    import argparse
    import sys
    
    parser = argparse.ArgumentParser(
        description="规则提取器 - 保存/加载期刊 Schema（不调用 API，由 Kimi 直接解析）"
    )
    parser.add_argument("--save", "-s", action="store_true", help="从 stdin 读取 Schema 并保存")
    parser.add_argument("--load", "-l", help="加载已缓存的 Schema（提供 journal_abbrev）")
    parser.add_argument("--list", "-L", action="store_true", help="列出所有已缓存的 Schema")
    parser.add_argument("--cache-dir", "-c", default=".submission_cache", help="缓存目录")
    parser.add_argument("--output", "-o", help="输出文件路径（与 --save 一起使用）")
    
    args = parser.parse_args()
    
    # 列出所有缓存
    if args.list:
        schemas = list_cached_schemas(args.cache_dir)
        if schemas:
            print("已缓存的期刊规则:")
            for s in schemas:
                print(f"  - {s['abbrev']}: {s['name']}")
        else:
            print("暂无缓存的期刊规则")
        return
    
    # 加载已缓存的 Schema
    if args.load:
        schema = load_schema(args.load, args.cache_dir)
        if schema:
            print(json.dumps(schema, ensure_ascii=False, indent=2))
        else:
            print(f"✗ 未找到缓存: {args.load}", file=sys.stderr)
            sys.exit(1)
        return
    
    # 从 stdin 读取 Schema 并保存
    if args.save:
        try:
            schema = json.load(sys.stdin)
            cache_path = save_schema(schema, args.cache_dir)
            print(f"[OK] 规则已缓存: {cache_path}")
            print(f"  期刊: {schema.get('journal_name', 'Unknown')}")
            print(f"  缩写: {schema.get('journal_abbrev', 'N/A')}")
            
            # 如果指定了输出路径，同时保存到该路径
            if args.output:
                with open(args.output, 'w', encoding='utf-8') as f:
                    json.dump(schema, f, ensure_ascii=False, indent=2)
                print(f"[OK] 已保存到: {args.output}")
            
        except json.JSONDecodeError as e:
            print(f"✗ JSON 解析错误: {e}", file=sys.stderr)
            sys.exit(1)
        return
    
    # 无参数时显示帮助
    parser.print_help()


if __name__ == "__main__":
    main()

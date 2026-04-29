#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local File Router - 本地文件路由器
自动扫描并分类本地投稿相关文件
"""

import os
import re
import json
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from docx import Document
except ImportError:
    Document = None

try:
    from PIL import Image
except ImportError:
    Image = None

# 引入 content_extractor（同目录）
try:
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).parent))
    from content_extractor import extract_all_from_folder
    _CONTENT_EXTRACTOR_AVAILABLE = True
except ImportError:
    _CONTENT_EXTRACTOR_AVAILABLE = False


# 文件分类规则
CLASSIFICATION_RULES = {
    "manuscript": {
        "ext": [".docx", ".tex"],
        "keywords": ["abstract", "introduction", "method", "result", "conclusion", "background"],
        "word_count_threshold": 1000
    },
    "figures": {
        "ext": [".tiff", ".tif", ".jpg", ".jpeg", ".png", ".eps", ".pdf"],
        "name_patterns": [r"fig\d+", r"figure\d+", r"图\d+", r"img\d+"]
    },
    "tables": {
        "ext": [".docx", ".xlsx", ".csv"],
        "name_patterns": [r"tab\d+", r"table\d+", r"表\d+"]
    },
    "author_info": {
        "ext": [".docx", ".json", ".yaml", ".yml", ".txt"],
        "name_patterns": [r"author", r"info", r"affiliation", r"作者", r"单位"]
    },
    "supplementary": {
        "ext": [".docx", ".pdf", ".zip"],
        "name_patterns": [r"supp", r"supplementary", r"附录", r"supporting"]
    }
}


def calculate_file_hash(filepath: str) -> str:
    """计算文件 MD5 Hash"""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def extract_text_preview(filepath: str, max_chars: int = 500) -> str:
    """提取文档前 N 个字符作为预览"""
    ext = Path(filepath).suffix.lower()
    
    if ext == ".docx" and Document:
        try:
            doc = Document(filepath)
            text = ""
            for para in doc.paragraphs[:20]:  # 读取前20段
                text += para.text + "\n"
                if len(text) >= max_chars:
                    break
            return text[:max_chars].lower()
        except Exception:
            return ""
    elif ext in [".txt", ".md", ".tex"]:
        try:
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read(max_chars).lower()
        except Exception:
            return ""
    return ""


def count_words(filepath: str) -> int:
    """计算文档字数"""
    ext = Path(filepath).suffix.lower()
    
    if ext == ".docx" and Document:
        try:
            doc = Document(filepath)
            text = " ".join([p.text for p in doc.paragraphs])
            # 简单的字数统计（按空格分词）
            return len(text.split())
        except Exception:
            return 0
    return 0


def get_image_info(filepath: str) -> Dict:
    """获取图片元数据"""
    info = {"format": None, "width": 0, "height": 0, "dpi": None}
    
    if not Image:
        return info
    
    try:
        with Image.open(filepath) as img:
            info["format"] = img.format
            info["width"], info["height"] = img.size
            
            # 尝试获取 DPI
            if "dpi" in img.info:
                dpi = img.info["dpi"]
                if isinstance(dpi, tuple):
                    info["dpi"] = int(dpi[0])
                else:
                    info["dpi"] = int(dpi)
    except Exception:
        pass
    
    return info


def classify_file(filepath: str) -> Optional[str]:
    """根据规则分类单个文件"""
    filename = Path(filepath).name.lower()
    ext = Path(filepath).suffix.lower()
    
    for category, rules in CLASSIFICATION_RULES.items():
        # 检查扩展名
        if ext not in rules["ext"]:
            continue
        
        # 检查文件名模式
        for pattern in rules.get("name_patterns", []):
            if re.search(pattern, filename, re.IGNORECASE):
                return category
        
        # 对于 manuscript，需要进一步检查内容特征
        if category == "manuscript":
            preview = extract_text_preview(filepath)
            keyword_matches = sum(1 for kw in rules["keywords"] if kw in preview)
            if keyword_matches >= 3:  # 至少匹配3个关键词
                return category
    
    return None


def scan_directory(directory: str) -> Dict:
    """扫描目录并分类所有文件"""
    manifest = {
        "scan_time": "",
        "base_directory": directory,
        "manuscript": None,
        "figures": [],
        "tables": [],
        "author_info": None,
        "supplementary": [],
        "others": [],
        "files_hash": {}
    }
    
    directory = Path(directory).resolve()
    
    for filepath in directory.rglob("*"):
        if not filepath.is_file():
            continue
        
        # 跳过隐藏文件和缓存目录
        if any(part.startswith(".") for part in filepath.parts):
            continue
        
        str_path = str(filepath)
        relative_path = str(filepath.relative_to(directory))
        
        # 计算文件 Hash
        file_hash = calculate_file_hash(str_path)
        manifest["files_hash"][relative_path] = file_hash
        
        # 分类文件
        category = classify_file(str_path)
        
        if category == "manuscript":
            word_count = count_words(str_path)
            manifest["manuscript"] = {
                "path": relative_path,
                "absolute_path": str_path,
                "word_count": word_count,
                "hash": file_hash
            }
        
        elif category == "figures":
            img_info = get_image_info(str_path)
            manifest["figures"].append({
                "path": relative_path,
                "absolute_path": str_path,
                "filename": filepath.name,
                "format": img_info["format"],
                "width": img_info["width"],
                "height": img_info["height"],
                "dpi": img_info["dpi"],
                "hash": file_hash
            })
        
        elif category == "tables":
            manifest["tables"].append({
                "path": relative_path,
                "absolute_path": str_path,
                "filename": filepath.name,
                "hash": file_hash
            })
        
        elif category == "author_info":
            manifest["author_info"] = {
                "path": relative_path,
                "absolute_path": str_path,
                "hash": file_hash
            }
        
        elif category == "supplementary":
            manifest["supplementary"].append({
                "path": relative_path,
                "absolute_path": str_path,
                "filename": filepath.name,
                "hash": file_hash
            })
        
        else:
            manifest["others"].append({
                "path": relative_path,
                "absolute_path": str_path,
                "filename": filepath.name
            })
    
    # 排序：图表按文件名排序
    manifest["figures"].sort(key=lambda x: x["filename"])
    manifest["tables"].sort(key=lambda x: x["filename"])
    
    return manifest


def save_manifest(manifest: Dict, output_path: str = "files_manifest.json"):
    """保存清单到 JSON 文件"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"[OK] 文件清单已保存: {output_path}")


def load_manifest(path: str = "files_manifest.json") -> Optional[Dict]:
    """加载已有的清单文件"""
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def detect_changes(old_manifest: Dict, new_manifest: Dict) -> List[str]:
    """检测文件变化"""
    changes = []
    old_hashes = old_manifest.get("files_hash", {})
    new_hashes = new_manifest.get("files_hash", {})
    
    # 检测修改和新增
    for path, hash_val in new_hashes.items():
        if path not in old_hashes:
            changes.append(f"[新增] {path}")
        elif old_hashes[path] != hash_val:
            changes.append(f"[修改] {path}")
    
    # 检测删除
    for path in old_hashes:
        if path not in new_hashes:
            changes.append(f"[删除] {path}")
    
    return changes


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="本地文件路由器 - 自动分类投稿文件")
    parser.add_argument("--dir", "-d", default=".", help="扫描目录 (默认: 当前目录)")
    parser.add_argument("--output", "-o", default="files_manifest.json", help="输出文件路径")
    parser.add_argument("--check", "-c", action="store_true", help="检测文件变化（需已有清单）")
    parser.add_argument("--extract-info", "-e", action="store_true",
                        help="自动从草稿文件提取作者信息，输出 author_info_extracted.json")
    
    args = parser.parse_args()
    
    print(f"🔍 扫描目录: {args.dir}")
    
    new_manifest = scan_directory(args.dir)
    
    # 检测变化
    if args.check:
        old_manifest = load_manifest(args.output)
        if old_manifest:
            changes = detect_changes(old_manifest, new_manifest)
            if changes:
                print("\n📋 检测到文件变化:")
                for change in changes:
                    print(f"  {change}")
            else:
                print("\n[OK] 文件无变化")
    
    # 打印摘要
    print("\n📊 扫描结果:")
    if new_manifest["manuscript"]:
        print(f"  [OK] Manuscript: {new_manifest['manuscript']['path']} ({new_manifest['manuscript']['word_count']} 词)")
    else:
        print(f"  [WARN] Manuscript: 未检测到")
    
    print(f"  [OK] Figures: {len(new_manifest['figures'])} 个")
    for fig in new_manifest["figures"]:
        dpi_info = f"{fig['dpi']}dpi" if fig['dpi'] else "未知dpi"
        print(f"    - {fig['filename']} ({fig['format']}, {dpi_info})")
    
    print(f"  [OK] Tables: {len(new_manifest['tables'])} 个")
    
    if new_manifest["author_info"]:
        print(f"  [OK] Author Info: {new_manifest['author_info']['path']}")
    else:
        print(f"  [WARN] Author Info: 未检测到")
    
    print(f"  [OK] Supplementary: {len(new_manifest['supplementary'])} 个")
    
    # 保存清单
    save_manifest(new_manifest, args.output)

    # 自动提取作者信息（可选）
    if args.extract_info:
        if not _CONTENT_EXTRACTOR_AVAILABLE:
            print("\n[WARN] content_extractor 不可用，跳过作者信息提取")
        else:
            print("\n🔍 自动提取作者信息...")
            ms_path = new_manifest["manuscript"]["absolute_path"] if new_manifest["manuscript"] else None
            extracted = extract_all_from_folder(args.dir, manuscript_path=ms_path)
            extract_output = Path(args.output).parent / "author_info_extracted.json"
            with open(extract_output, 'w', encoding='utf-8') as f:
                json.dump(extracted, f, ensure_ascii=False, indent=2)
            print(f"[OK] 作者信息已提取: {extract_output}")
            print(f"  来源: {extracted.get('_meta', {}).get('extracted_from', 'unknown')}")
            if extracted.get("title"):
                print(f"  标题: {extracted['title']}")
            print(f"  作者: {len(extracted.get('authors', []))} 人")
            for a in extracted.get('authors', []):
                corr = '*' if a.get('is_corresponding') else ''
                orcid = f" [{a['orcid']}]" if a.get('orcid') else ''
                print(f"    - {a['name']}{corr}  (affil: {a.get('affiliation', '')}){orcid}")
            print(f"  单位: {len(extracted.get('affiliations', []))} 个")
            corr = extracted.get('corresponding', {})
            print(f"  通讯作者: {corr.get('name', 'N/A')} <{corr.get('email', 'N/A')}>")
            
            # 提示：若 author_db 中已存在作者，会自动 enrichment
            if any(a.get('orcid') for a in extracted.get('authors', [])):
                print("  [INFO] 部分作者信息已通过 author_db 自动补全")


if __name__ == "__main__":
    main()

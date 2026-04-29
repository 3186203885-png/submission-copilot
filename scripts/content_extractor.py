#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Content Extractor - 从用户提供的草稿文件（含 Manuscript）中提取信息
并自动对齐为 author_info.json 标准格式，支持 author_db  enrichment。
"""

import re
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional

# 引入 author_db
try:
    sys.path.insert(0, str(Path(__file__).parent))
    from author_db import get_author, load_db
    _AUTHOR_DB_AVAILABLE = True
except ImportError:
    _AUTHOR_DB_AVAILABLE = False

try:
    from docx import Document
except ImportError:
    Document = None


# ─────────────────────────── 基础解析工具 ───────────────────────────

def parse_authors_from_line(author_line: str) -> List[Dict]:
    """解析作者行，提取姓名和单位编号"""
    authors = []
    # 按逗号分割，但避免分割括号内的内容
    parts = re.split(r',\s+(?![^\(]*\))', author_line)
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        # 提取上标/普通数字作为单位编号
        aff_match = re.findall(r'(\d+)', part)
        affiliation_ids = [int(x) for x in aff_match] if aff_match else []
        # 清洗姓名：去掉数字、星号、 dagger 等多余符号
        name = re.sub(r'[\d¹²³⁴⁵⁶⁷⁸⁹⁰]+', '', part).strip(' *,†\u200b')
        is_corresponding = '*' in part or '†' in part
        
        if name and len(name) > 1:
            authors.append({
                "name": name,
                "affiliation_ids": affiliation_ids,
                "is_corresponding": is_corresponding
            })
    
    return authors


def looks_like_author_line(text: str) -> bool:
    """判断一段文本是否像作者行"""
    if len(text) > 500 or len(text) < 3:
        return False
    # 排除常见非作者行
    lower = text.lower()
    if any(k in lower for k in ['abstract', 'introduction', 'keywords', 'references', 'background', 'method']):
        return False
    # 英文姓名模式：Firstname Lastname, Firstname M. Lastname
    if re.search(r'[A-Z][a-z]+(?:\s+[A-Z]\.?\s*)?\s+[A-Z][a-z]+', text):
        return ',' in text or ' and ' in text
    # 中文姓名模式：多个2-4字的名字用逗号或顿号分隔
    if re.search(r'[\u4e00-\u9fff]{2,4}[,，、\s]+[\u4e00-\u9fff]{2,4}', text):
        return True
    return False


def looks_like_affiliation(text: str) -> bool:
    """判断一段文本是否像单位信息"""
    return bool(re.match(r'^(\d+)[:.\s]+(.+)', text.strip()))


def looks_like_title(text: str) -> bool:
    """判断一段文本是否像论文标题"""
    text = text.strip()
    if not text:
        return False
    if len(text) < 15 or len(text) > 300:
        return False
    lower = text.lower()
    exclude_keywords = ['abstract', 'introduction', 'keywords', 'references', 
                        'acknowledgment', 'figure', 'table', 'author', 'corresponding',
                        'doi:', 'http', 'www.', 'email:', 'tel:']
    if any(k in lower for k in exclude_keywords):
        return False
    # 标题通常首字母大写，且包含多个单词
    if text.count(' ') >= 2:
        return True
    if len(text) >= 10 and any(c.isupper() for c in text):
        return True
    return False


# ─────────────────────────── 从 Title Page 草稿提取 ───────────────────────────

def extract_from_title_page_draft(docx_path: str) -> Dict:
    """从 Title Page 草稿中提取信息"""
    if not Document:
        return {}
    
    result = {
        "title": None,
        "authors": [],
        "affiliations": [],
        "corresponding_author": {}
    }
    
    try:
        doc = Document(docx_path)
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        
        if not paragraphs:
            return result
        
        # 提取标题：优先找粗体段落
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            if len(text) > 20 and len(text) < 300:
                if para.runs and para.runs[0].bold:
                    result["title"] = text
                    break
        
        if not result["title"]:
            result["title"] = paragraphs[0]
        
        # 提取作者行
        for para in doc.paragraphs:
            text = para.text.strip()
            if looks_like_author_line(text):
                result["authors"] = parse_authors_from_line(text)
                break
        
        # 提取单位信息
        for para in doc.paragraphs:
            text = para.text.strip()
            match = re.match(r'^(\d+)[:.\s]+(.+)', text)
            if match:
                aff_id = int(match.group(1))
                aff_text = match.group(2).strip()
                result["affiliations"].append({
                    "id": aff_id,
                    "text": aff_text
                })
        
        # 提取通讯作者信息
        for para in doc.paragraphs:
            text = para.text.strip()
            lower_text = text.lower()
            if "corresponding" in lower_text or "通讯作者" in text:
                email_match = re.search(r'[\w.-]+@[\w.-]+\.\w+', text)
                if email_match:
                    result["corresponding_author"]["email"] = email_match.group(0)
                # 尝试提取通讯作者姓名
                name_match = re.search(r'(?:Corresponding\s+[Aa]uthor[:\s]+)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)', text)
                if name_match:
                    result["corresponding_author"]["name"] = name_match.group(1).strip()
        
        return result
        
    except Exception as e:
        print(f"Error extracting title page: {e}")
        return result


# ─────────────────────────── 从 Manuscript 提取 ───────────────────────────

def extract_from_manuscript(docx_path: str, max_paragraphs: int = 40) -> Dict:
    """
    从 Manuscript 正文中提取标题、作者、单位、通讯作者信息。
    适用于非匿名投稿的原始稿件，或作者信息未被完全剥离的版本。
    """
    if not Document:
        return {}
    
    result = {
        "title": None,
        "authors": [],
        "affiliations": [],
        "corresponding_author": {}
    }
    
    try:
        doc = Document(docx_path)
        paragraphs = [p.text.strip() for p in doc.paragraphs[:max_paragraphs] if p.text.strip()]
        
        if not paragraphs:
            return result
        
        # 找到 Abstract / Keywords / Introduction 之前的边界
        abstract_idx = len(paragraphs)
        for i, text in enumerate(paragraphs):
            lower = text.lower()
            if any(lower.startswith(k) for k in ['abstract', 'keywords', 'key words', '1. introduction', '1 introduction']):
                abstract_idx = i
                break
        
        front_matter = paragraphs[:abstract_idx]
        if not front_matter:
            front_matter = paragraphs[:min(10, len(paragraphs))]
        
        # 提取标题：通常是 front_matter 中第一个像标题的段落
        for text in front_matter:
            if looks_like_title(text):
                result["title"] = text
                break
        
        if not result["title"] and front_matter:
            result["title"] = front_matter[0]
        
        # 提取作者行：在 front_matter 中，位于标题之后
        title_idx = front_matter.index(result["title"]) if result["title"] in front_matter else -1
        for text in front_matter[title_idx + 1:]:
            if looks_like_author_line(text):
                result["authors"] = parse_authors_from_line(text)
                break
        
        # 提取单位信息：front_matter 中作者行之后的编号行
        affs_found = False
        for text in front_matter:
            if looks_like_affiliation(text):
                match = re.match(r'^(\d+)[:.\s]+(.+)', text)
                if match:
                    aff_id = int(match.group(1))
                    aff_text = match.group(2).strip()
                    result["affiliations"].append({
                        "id": aff_id,
                        "text": aff_text
                    })
                    affs_found = True
        
        # 如果没有编号单位，尝试从作者行附近抓取包含 University/Institute/College 的段落
        if not affs_found:
            for text in front_matter:
                lower = text.lower()
                if any(k in lower for k in ['university', 'institute', 'college', 'school of', 'department', 'faculty of']):
                    # 避免把标题误抓
                    if text != result.get("title") and not looks_like_author_line(text):
                        result["affiliations"].append({
                            "id": len(result["affiliations"]) + 1,
                            "text": text.strip()
                        })
        
        # 提取通讯作者信息：全文搜索 Corresponding / Email / 通讯作者
        for para in doc.paragraphs[:max_paragraphs]:
            text = para.text.strip()
            lower = text.lower()
            if "corresponding" in lower or "通讯作者" in text or "email" in lower:
                email_match = re.search(r'[\w.-]+@[\w.-]+\.\w+', text)
                if email_match and not result["corresponding_author"].get("email"):
                    result["corresponding_author"]["email"] = email_match.group(0)
                # 尝试提取姓名
                name_patterns = [
                    r'(?:Corresponding\s+[Aa]uthor[:\s]*)([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
                    r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\s*[,;]*\s*[Ee]-?mail',
                ]
                for pat in name_patterns:
                    m = re.search(pat, text)
                    if m and not result["corresponding_author"].get("name"):
                        result["corresponding_author"]["name"] = m.group(1).strip()
                        break
        
        return result
        
    except Exception as e:
        print(f"Error extracting manuscript: {e}")
        return result


# ─────────────────────────── 格式标准化 ───────────────────────────

def normalize_extracted_data(extracted: Dict) -> Dict:
    """
    将提取的原始数据转换为标准的 author_info.json 格式。
    
    输入格式（extracted）:
        authors: [{"name": "", "affiliation_ids": [1,2], "is_corresponding": bool}]
        affiliations: [{"id": 1, "text": ""}]
        corresponding_author: {"name": "", "email": ""}
    
    输出格式（author_info）:
        authors: [{"name": "", "affiliation": "1,2", "is_corresponding": bool}]
        affiliations: ["text1", "text2"]
        corresponding: {"name": "", "email": "", "affiliation": ""}
    """
    authors_raw = extracted.get("authors", [])
    affs_raw = extracted.get("affiliations", [])
    corr_raw = extracted.get("corresponding_author", {})
    
    # 构建单位列表（按 id 排序，缺失的 id 跳过）
    aff_map = {}
    for a in affs_raw:
        aff_map[a.get("id", len(aff_map) + 1)] = a.get("text", "")
    
    # 按 id 排序生成列表
    sorted_ids = sorted(aff_map.keys())
    affiliations_list = [aff_map[i] for i in sorted_ids if aff_map.get(i)]
    
    # 重新编号：原始 id -> 新 1-based 索引
    id_remap = {orig_idx: new_idx for new_idx, orig_idx in enumerate(sorted_ids, 1)}
    
    # 转换 authors
    authors_out = []
    for a in authors_raw:
        old_ids = a.get("affiliation_ids", [])
        new_ids = [str(id_remap.get(oid, oid)) for oid in old_ids if oid in id_remap]
        authors_out.append({
            "name": a.get("name", ""),
            "affiliation": ",".join(new_ids) if new_ids else "",
            "is_corresponding": a.get("is_corresponding", False)
        })
    
    # 确定通讯作者
    corr_name = corr_raw.get("name", "")
    corr_email = corr_raw.get("email", "")
    
    # 如果 authors 中只有一个 is_corresponding=True，但 corr_name 为空，则补全
    if not corr_name:
        for a in authors_out:
            if a.get("is_corresponding"):
                corr_name = a["name"]
                break
    
    # 通讯作者默认使用第一个单位
    corr_affiliation = affiliations_list[0] if affiliations_list else ""
    
    corresponding = {
        "name": corr_name,
        "email": corr_email,
        "affiliation": corr_affiliation
    }
    
    return {
        "title": extracted.get("title", ""),
        "authors": authors_out,
        "affiliations": affiliations_list,
        "corresponding": corresponding,
        "conflict_of_interest": "The authors declare no competing interests."
    }


# ─────────────────────────── author_db enrichment ───────────────────────────

def enrich_with_author_db(author_info: Dict) -> Dict:
    """
    用本地 author_db  enrichment 作者信息。
    - 补充缺失的 email
    - 补充 ORCID
    - 如果提取的单位为空，但 DB 中有，则使用 DB 中的单位
    """
    if not _AUTHOR_DB_AVAILABLE:
        return author_info
    
    db = load_db()
    authors = author_info.get("authors", [])
    affiliations = author_info.get("affiliations", [])
    corresponding = author_info.get("corresponding", {})
    
    aff_index = {text: i + 1 for i, text in enumerate(affiliations)}
    new_affiliations = list(affiliations)
    
    for author in authors:
        profile = get_author(author.get("name", ""), db)
        if not profile:
            continue
        
        # 补充 ORCID
        if profile.get("orcid") and "orcid" not in author:
            author["orcid"] = profile["orcid"]
        
        # 补充 email（仅对通讯作者）
        if profile.get("email") and author.get("is_corresponding"):
            corresponding["email"] = profile.get("email")
        
        # 单位 enrichment
        db_affils = profile.get("affiliations", [])
        if db_affils:
            aff_ids = []
            for aff in db_affils:
                if aff not in aff_index:
                    new_affiliations.append(aff)
                    aff_index[aff] = len(new_affiliations)
                aff_ids.append(str(aff_index[aff]))
            author["affiliation"] = ",".join(aff_ids)
            
            # 如果通讯作者是此人，更新其 affiliation
            if corresponding.get("name") == author.get("name"):
                corresponding["affiliation"] = db_affils[0]
    
    author_info["affiliations"] = new_affiliations
    author_info["corresponding"] = corresponding
    return author_info


# ─────────────────────────── 文件夹级入口 ───────────────────────────

def extract_all_from_folder(folder_path: str, manuscript_path: Optional[str] = None) -> Dict:
    """
    扫描文件夹，自动识别并提取所有草稿文件中的作者信息。
    
    优先级：
        1. 独立的 Title Page 草稿文件（*title*.docx, *Title*.docx）
        2. Manuscript 正文（从前 N 段提取）
    
    返回结果为标准 author_info.json 格式，并已做 author_db enrichment。
    """
    folder = Path(folder_path)
    combined_data = {
        "source_files": [],
        "title": None,
        "authors": [],
        "affiliations": [],
        "corresponding_author": {}
    }
    
    extracted_from = None
    
    # 1. 查找 Title Page 草稿
    title_patterns = ['*title*.docx', '*Title*.docx', '*title page*.docx', '*Title Page*.docx']
    for pattern in title_patterns:
        for file in folder.glob(pattern):
            # 避免匹配 manuscript 本身
            if 'manuscript' in file.name.lower() and 'title' not in file.name.lower():
                continue
            print(f"Found title page draft: {file.name}")
            data = extract_from_title_page_draft(str(file))
            combined_data["source_files"].append(str(file))
            if data.get("title"):
                combined_data["title"] = data["title"]
            if data.get("authors"):
                combined_data["authors"] = data["authors"]
            if data.get("affiliations"):
                combined_data["affiliations"] = data["affiliations"]
            if data.get("corresponding_author"):
                combined_data["corresponding_author"].update(data["corresponding_author"])
            extracted_from = "title_page_draft"
            break
        if extracted_from:
            break
    
    # 2. 如果没有独立的 Title Page，或信息不完整，从 Manuscript 补充
    if not extracted_from or not combined_data.get("authors"):
        ms_path = manuscript_path
        if not ms_path:
            # 尝试从文件夹中找 manuscript
            for pattern in ['*manuscript*.docx', '*.docx']:
                candidates = list(folder.glob(pattern))
                # 排除标题页草稿
                candidates = [c for c in candidates if 'title' not in c.name.lower()]
                if candidates:
                    ms_path = str(candidates[0])
                    break
        
        if ms_path and os.path.exists(ms_path):
            print(f"Extracting from manuscript: {Path(ms_path).name}")
            data = extract_from_manuscript(ms_path)
            combined_data["source_files"].append(ms_path)
            
            if data.get("title") and not combined_data.get("title"):
                combined_data["title"] = data["title"]
            if data.get("authors") and not combined_data.get("authors"):
                combined_data["authors"] = data["authors"]
            if data.get("affiliations"):
                # 如果之前没有单位，或单位更少，用 manuscript 的
                if len(data["affiliations"]) >= len(combined_data.get("affiliations", [])):
                    combined_data["affiliations"] = data["affiliations"]
            if data.get("corresponding_author"):
                combined_data["corresponding_author"].update(data["corresponding_author"])
            
            if not extracted_from:
                extracted_from = "manuscript"
    
    # 3. 标准化格式
    author_info = normalize_extracted_data(combined_data)
    
    # 4. author_db enrichment
    author_info = enrich_with_author_db(author_info)
    
    # 5. 添加元数据
    author_info["_meta"] = {
        "extracted_from": extracted_from or "none",
        "source_files": combined_data["source_files"]
    }
    
    return author_info


# ─────────────────────────── CLI ───────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="从草稿文件或 Manuscript 中提取作者信息")
    parser.add_argument("--folder", "-f", required=True, help="文件夹路径")
    parser.add_argument("--manuscript", "-m", help="指定 Manuscript 路径（可选）")
    parser.add_argument("--output", "-o", default="author_info_extracted.json", help="输出文件")
    parser.add_argument("--to-author-info", action="store_true",
                        help="直接输出为标准 author_info.json 格式")
    args = parser.parse_args()
    
    data = extract_all_from_folder(args.folder, manuscript_path=args.manuscript)
    
    # 默认清理掉 _meta 再保存（可选保留）
    output_data = dict(data)
    if not args.to_author_info and "_meta" in output_data:
        # 旧格式兼容：保留原始 extracted 结构
        pass
    
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n[OK] 作者信息已提取: {args.output}")
    print(f"  来源: {data.get('_meta', {}).get('extracted_from', 'unknown')}")
    print(f"  标题: {data.get('title', 'N/A')}")
    print(f"  作者: {len(data.get('authors', []))} 人")
    for a in data.get('authors', []):
        affil = a.get('affiliation', '')
        corr = '*' if a.get('is_corresponding') else ''
        orcid = f" [{a['orcid']}]" if a.get('orcid') else ''
        print(f"    - {a['name']}{corr}  (affil: {affil}){orcid}")
    print(f"  单位: {len(data.get('affiliations', []))} 个")
    for i, aff in enumerate(data.get('affiliations', []), 1):
        print(f"    {i}. {aff}")
    corr = data.get('corresponding', {})
    print(f"  通讯作者: {corr.get('name', 'N/A')} <{corr.get('email', 'N/A')}>")


if __name__ == "__main__":
    main()

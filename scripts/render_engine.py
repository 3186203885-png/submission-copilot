#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Document Render Engine - 文档渲染引擎
生成 Title Page、Cover Letter 等投稿附属文件
"""

import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

try:
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
except ImportError:
    Document = None

try:
    from docxtpl import DocxTemplate
except ImportError:
    DocxTemplate = None


# 输出目录（默认值，可通过参数或环境变量覆盖）
DEFAULT_OUTPUT_DIR = "./Submission_Ready"
OUTPUT_DIR = os.environ.get("SUBMISSION_OUTPUT_DIR", DEFAULT_OUTPUT_DIR)


def set_output_dir(path: str):
    """设置全局输出目录"""
    global OUTPUT_DIR
    OUTPUT_DIR = path


def ensure_output_dir():
    """确保输出目录存在"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    return OUTPUT_DIR


def load_template(template_path: str) -> Optional[DocxTemplate]:
    """加载模板文件"""
    if not DocxTemplate:
        raise ImportError("需要安装 docxtpl: pip install docxtpl")
    
    if not os.path.exists(template_path):
        return None
    
    return DocxTemplate(template_path)


SUPERSCRIPT_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"

def to_superscript(num_str: str) -> str:
    """将数字字符串转为 Unicode 上标字符"""
    return "".join([SUPERSCRIPT_DIGITS[int(c)] for c in num_str if c.isdigit()])


def get_default_title_page_template() -> str:
    """获取默认 Title Page 模板路径"""
    # 优先使用用户自定义模板
    custom_template = "./templates/title_page_template.docx"
    if os.path.exists(custom_template):
        return custom_template
    
    # 使用内置模板
    builtin_template = os.path.join(
        os.path.dirname(__file__), "..", "assets", "title_page_template.docx"
    )
    if os.path.exists(builtin_template):
        return builtin_template
    
    return None


def get_default_cover_letter_template() -> str:
    """获取默认 Cover Letter 模板路径"""
    custom_template = "./templates/cover_letter_template.docx"
    if os.path.exists(custom_template):
        return custom_template
    
    builtin_template = os.path.join(
        os.path.dirname(__file__), "..", "assets", "cover_letter_template.docx"
    )
    if os.path.exists(builtin_template):
        return builtin_template
    
    return None


def render_title_page(
    title: str,
    authors: List[Dict],
    affiliations: List[str],
    corresponding_author: Dict,
    word_count: int,
    figure_count: int,
    table_count: int,
    output_path: Optional[str] = None,
    conflict_of_interest: Optional[str] = None,
    funding_statement: Optional[str] = None,
    data_availability: Optional[str] = None,
    author_contributions: Optional[str] = None,
) -> str:
    """
    生成 Title Page
    
    Args:
        title: 论文标题
        authors: 作者列表 [{"name": "", "is_corresponding": bool}]
        affiliations: 单位列表
        corresponding_author: 通讯作者 {"name": "", "email": ""}
        word_count: 字数
        figure_count: 图表数
        table_count: 表格数
        output_path: 输出路径（可选）
    
    Returns:
        str: 生成的文件路径
    """
    ensure_output_dir()
    
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "Title_Page.docx")
    
    # 构造作者行（带单位上标 Unicode 字符，用于模板渲染）
    author_parts = []
    for author in authors:
        name = author["name"]
        aff_ids = author.get("affiliation", "")
        if aff_ids:
            name = f"{name}{to_superscript(aff_ids)}"
        if author.get("is_corresponding"):
            name = f"{name}*"
        author_parts.append(name)
    author_line = ", ".join(author_parts)
    
    aff_text = "\n".join([f"{i+1}. {aff}" for i, aff in enumerate(affiliations)])
    
    # 构造 ORCID 块
    orcid_lines = []
    for author in authors:
        if author.get("orcid"):
            orcid_lines.append(f"{author['name']}: https://orcid.org/{author['orcid']}")
    orcid_block = "\n".join(orcid_lines)
    
    # 构造声明块
    decl_parts = []
    if orcid_block:
        decl_parts.append(f"ORCID:\n{orcid_block}")
    if conflict_of_interest:
        decl_parts.append(f"Conflict of Interest:\n{conflict_of_interest}")
    if funding_statement:
        decl_parts.append(f"Funding:\n{funding_statement}")
    if data_availability:
        decl_parts.append(f"Data Availability:\n{data_availability}")
    if author_contributions:
        decl_parts.append(f"Author Contributions:\n{author_contributions}")
    declarations = "\n\n".join(decl_parts)
    
    context = {
        "title": title,
        "authors": authors,
        "author_names": author_line,
        "author_list": author_line,
        "affiliations": aff_text,
        "corresponding_name": corresponding_author.get("name", ""),
        "corresponding_email": corresponding_author.get("email", ""),
        "word_count": word_count,
        "figure_count": figure_count,
        "table_count": table_count,
        "declarations": declarations,
        "date": datetime.now().strftime("%Y-%m-%d")
    }
    
    # 尝试使用模板
    template_path = get_default_title_page_template()
    
    if template_path and DocxTemplate:
        try:
            template = DocxTemplate(template_path)
            template.render(context)
            template.save(output_path)
            print(f"[OK] Title Page generated: {output_path}")
            return output_path
        except Exception as e:
            print(f"[WARN] Template render failed, using default format: {e}")
    
    # 使用默认格式生成
    if not Document:
        raise ImportError("需要安装 python-docx: pip install python-docx")
    
    doc = Document()
    
    # 标题 (14pt, 加粗)
    title_para = doc.add_paragraph()
    title_run = title_para.add_run(title)
    title_run.bold = True
    title_run.font.size = Pt(14)
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()  # 空行
    
    # 作者 (12pt) 带单位上标
    author_para = doc.add_paragraph()
    author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for i, author in enumerate(authors):
        name_run = author_para.add_run(author["name"])
        name_run.font.size = Pt(12)
        
        aff_ids = author.get("affiliation", "")
        if aff_ids:
            sup_run = author_para.add_run(aff_ids.replace(",", ""))
            sup_run.font.size = Pt(10)
            sup_run.font.superscript = True
            if "," in aff_ids:
                # 多个单位用逗号分隔上标数字，但这里直接连续上标即可
                pass
        
        if author.get("is_corresponding"):
            star_run = author_para.add_run("*")
            star_run.font.size = Pt(12)
        
        if i < len(authors) - 1:
            sep_run = author_para.add_run(", ")
            sep_run.font.size = Pt(12)
    
    doc.add_paragraph()
    
    # 单位 (12pt)
    for i, aff in enumerate(affiliations, 1):
        aff_para = doc.add_paragraph()
        aff_run = aff_para.add_run(f"{i}. {aff}")
        aff_run.font.size = Pt(12)
        aff_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 通讯作者 (12pt)
    corr_para = doc.add_paragraph()
    corr_run = corr_para.add_run(f"*Corresponding Author: {corresponding_author.get('name', '')}")
    corr_run.font.size = Pt(12)
    corr_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    email_para = doc.add_paragraph()
    email_run = email_para.add_run(f"E-mail: {corresponding_author.get('email', '')}")
    email_run.font.size = Pt(12)
    email_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 统计信息 (12pt)
    stats_para1 = doc.add_paragraph()
    stats_run1 = stats_para1.add_run(f"Word count: {word_count}")
    stats_run1.font.size = Pt(12)
    
    stats_para2 = doc.add_paragraph()
    stats_run2 = stats_para2.add_run(f"Number of figures: {figure_count}")
    stats_run2.font.size = Pt(12)
    
    stats_para3 = doc.add_paragraph()
    stats_run3 = stats_para3.add_run(f"Number of tables: {table_count}")
    stats_run3.font.size = Pt(12)
    
    # 声明区域
    if declarations:
        doc.add_paragraph()
        decl_para = doc.add_paragraph()
        decl_run = decl_para.add_run(declarations)
        decl_run.font.size = Pt(12)
    
    doc.save(output_path)
    print(f"[OK] Title Page generated: {output_path}")
    return output_path


def render_cover_letter(
    editor_name: str,
    journal_name: str,
    title: str,
    authors: List[str],
    submission_statement: str,
    conflict_of_interest: str,
    corresponding_author: Dict,
    output_path: Optional[str] = None
) -> str:
    """
    生成 Cover Letter
    
    Args:
        editor_name: 编辑姓名
        journal_name: 期刊名称
        title: 论文标题
        authors: 作者列表
        submission_statement: 投稿声明
        conflict_of_interest: 利益冲突声明
        corresponding_author: 通讯作者 {"name": "", "email": "", "affiliation": ""}
        output_path: 输出路径（可选）
    
    Returns:
        str: 生成的文件路径
    """
    ensure_output_dir()
    
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "Cover_Letter.docx")
    
    context = {
        "date": datetime.now().strftime("%B %d, %Y"),
        "editor_name": editor_name or "Editor-in-Chief",
        "journal_name": journal_name,
        "title": title,
        "authors": ", ".join(authors),
        "submission_statement": submission_statement,
        "conflict_of_interest": conflict_of_interest,
        "corresponding_name": corresponding_author.get("name", ""),
        "corresponding_email": corresponding_author.get("email", ""),
        "corresponding_affiliation": corresponding_author.get("affiliation", "")
    }
    
    template_path = get_default_cover_letter_template()
    
    if template_path and DocxTemplate:
        try:
            template = DocxTemplate(template_path)
            template.render(context)
            template.save(output_path)
            print(f"[OK] Cover Letter generated: {output_path}")
            return output_path
        except Exception as e:
            print(f"[WARN] Template render failed, using default format: {e}")
    
    # 使用默认格式
    if not Document:
        raise ImportError("需要安装 python-docx")
    
    doc = Document()
    
    # Helper function to add 12pt paragraph
    def add_12pt_para(text, bold=False):
        p = doc.add_paragraph()
        r = p.add_run(text)
        r.font.size = Pt(12)
        if bold:
            r.bold = True
        return p
    
    # 日期
    add_12pt_para(datetime.now().strftime("%B %d, %Y"))
    doc.add_paragraph()
    
    # 编辑
    add_12pt_para(f"Dear {context['editor_name']},")
    doc.add_paragraph()
    
    # 投稿声明
    add_12pt_para("Submission Statement:", bold=True)
    add_12pt_para(context["submission_statement"])
    doc.add_paragraph()
    
    # 论文信息
    add_12pt_para(f"Title: {context['title']}")
    add_12pt_para(f"Authors: {context['authors']}")
    doc.add_paragraph()
    
    # 利益冲突
    add_12pt_para("Conflict of Interest:", bold=True)
    add_12pt_para(context["conflict_of_interest"])
    doc.add_paragraph()
    
    # 结尾
    add_12pt_para("Sincerely,")
    doc.add_paragraph()
    add_12pt_para(context["corresponding_name"])
    add_12pt_para(context["corresponding_affiliation"])
    add_12pt_para(f"Email: {context['corresponding_email']}")
    
    doc.save(output_path)
    print(f"[OK] Cover Letter generated: {output_path}")
    return output_path


def render_highlights(
    highlights: List[str],
    output_path: Optional[str] = None
) -> str:
    """
    生成 Highlights 文件
    
    Args:
        highlights: 要点列表（通常3-5条）
        output_path: 输出路径（可选）
    
    Returns:
        str: 生成的文件路径
    """
    ensure_output_dir()
    
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "Highlights.docx")
    
    if not Document:
        raise ImportError("需要安装 python-docx")
    
    doc = Document()
    
    # 标题 (14pt, 加粗)
    title = doc.add_paragraph()
    title_run = title.add_run("Highlights")
    title_run.bold = True
    title_run.font.size = Pt(14)
    
    doc.add_paragraph()
    
    # 要点 (12pt)
    for highlight in highlights:
        p = doc.add_paragraph(style='List Bullet')
        r = p.add_run(highlight)
        r.font.size = Pt(12)
    
    doc.save(output_path)
    print(f"[OK] Highlights generated: {output_path}")
    return output_path


def render_author_list(
    authors: List[Dict],
    affiliations: List[str],
    output_path: Optional[str] = None
) -> str:
    """
    生成 Author List
    按作者顺序列出每位作者的详细信息（单位、邮箱、ORCID、是否通讯）
    """
    ensure_output_dir()
    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "Author_List.docx")
    
    if not Document:
        raise ImportError("需要安装 python-docx")
    
    doc = Document()
    
    # 标题
    title = doc.add_paragraph()
    title_run = title.add_run("Author List")
    title_run.bold = True
    title_run.font.size = Pt(14)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    doc.add_paragraph()
    
    # 表格：Order | Full Name | Affiliation | Email | ORCID | Corresponding
    table = doc.add_table(rows=1, cols=6)
    table.style = 'Table Grid'
    
    hdr_cells = table.rows[0].cells
    headers = ["Order", "Full Name", "Affiliation", "Email", "ORCID", "Corresponding"]
    for i, h in enumerate(headers):
        hdr_cells[i].text = h
        for paragraph in hdr_cells[i].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(11)
    
    for idx, author in enumerate(authors, 1):
        row_cells = table.add_row().cells
        
        # Order
        row_cells[0].text = str(idx)
        
        # Full Name
        row_cells[1].text = author.get("name", "")
        
        # Affiliation（解析编号为完整文本）
        aff_ids = author.get("affiliation", "")
        aff_texts = []
        if aff_ids:
            for n in aff_ids.split(","):
                n = n.strip()
                if n.isdigit():
                    idx_aff = int(n) - 1
                    if 0 <= idx_aff < len(affiliations):
                        aff_texts.append(affiliations[idx_aff])
        row_cells[2].text = "; ".join(aff_texts)
        
        # Email
        row_cells[3].text = author.get("email", "")
        
        # ORCID
        row_cells[4].text = author.get("orcid", "")
        
        # Corresponding
        row_cells[5].text = "Yes" if author.get("is_corresponding") else "No"
        
        # 统一字号
        for cell in row_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(11)
    
    doc.save(output_path)
    print(f"[OK] Author List generated: {output_path}")
    return output_path


def render_author_bios(
    author_bios: List[Dict],
    output_path: Optional[str] = None
) -> str:
    """
    生成 Author Biography 文件

    Args:
        author_bios: 作者简介列表 [{"name": "", "bio": ""}]
        output_path: 输出路径（可选）

    Returns:
        str: 生成的文件路径
    """
    ensure_output_dir()

    if not output_path:
        output_path = os.path.join(OUTPUT_DIR, "Author_Biography.docx")

    if not Document:
        raise ImportError("需要安装 python-docx")

    doc = Document()

    # 标题 (14pt, 加粗)
    title = doc.add_paragraph()
    title_run = title.add_run("Author Biography")
    title_run.bold = True
    title_run.font.size = Pt(14)

    doc.add_paragraph()

    # 作者简介 (12pt)
    for bio_entry in author_bios:
        name_para = doc.add_paragraph()
        name_run = name_para.add_run(bio_entry.get("name", ""))
        name_run.bold = True
        name_run.font.size = Pt(12)

        bio_para = doc.add_paragraph()
        bio_run = bio_para.add_run(bio_entry.get("bio", ""))
        bio_run.font.size = Pt(12)
        doc.add_paragraph()

    doc.save(output_path)
    print(f"[OK] Author Biography generated: {output_path}")
    return output_path


def copy_and_rename_files(
    files_manifest: Dict,
    naming_scheme: str = "numbered"
):
    """
    复制并重命名图表文件
    
    Args:
        files_manifest: 文件清单
        naming_scheme: 命名方案 (numbered/named)
    """
    ensure_output_dir()
    
    # 处理图表
    figures = files_manifest.get("figures", [])
    for i, fig in enumerate(figures, 1):
        src_path = fig.get("absolute_path")
        if not src_path or not os.path.exists(src_path):
            continue
        
        ext = Path(src_path).suffix
        if naming_scheme == "numbered":
            dst_name = f"Figure_{i}{ext}"
        else:
            dst_name = f"{fig['filename']}"
        
        dst_path = os.path.join(OUTPUT_DIR, dst_name)
        shutil.copy2(src_path, dst_path)
        print(f"[OK] Copied: {dst_name}")
    
    # 处理表格
    tables = files_manifest.get("tables", [])
    for i, tab in enumerate(tables, 1):
        src_path = tab.get("absolute_path")
        if not src_path or not os.path.exists(src_path):
            continue
        
        ext = Path(src_path).suffix
        dst_name = f"Table_{i}{ext}"
        dst_path = os.path.join(OUTPUT_DIR, dst_name)
        shutil.copy2(src_path, dst_path)
        print(f"[OK] Copied: {dst_name}")


def generate_submission_package(
    manuscript_path: str,
    files_manifest: Dict,
    author_info: Dict,
    schema: Dict,
    highlights: Optional[List[str]] = None,
    with_highlights: bool = False,
    with_author_bios: bool = False,
    output_dir: Optional[str] = None
) -> Dict:
    """
    生成完整的投稿文件包

    Args:
        manuscript_path: 主文档路径
        files_manifest: 文件清单
        author_info: 作者信息
        schema: 期刊规则
        highlights: 要点列表（可选，优先于 author_info 中的 highlights）
        with_highlights: 是否生成 Highlights 文件
        with_author_bios: 是否生成 Author Biography 文件
        output_dir: 自定义输出目录（覆盖全局 OUTPUT_DIR）

    Returns:
        Dict: 生成的文件列表
    """
    # 确定输出目录：优先使用显式指定的路径，
    # 否则在论文所在文件夹下以期刊缩写或清理后的名称新建子目录
    if output_dir:
        set_output_dir(output_dir)
    else:
        # 优先使用期刊缩写，否则使用 "Submission_Ready"
        journal_abbrev = schema.get("journal_abbrev", "").strip()
        folder_name = journal_abbrev if journal_abbrev else "Submission_Ready"
        
        if manuscript_path:
            manuscript_parent = Path(manuscript_path).parent
            set_output_dir(str(manuscript_parent / folder_name))
        else:
            set_output_dir(f"./{folder_name}")

    generated_files = []
    
    # 1. 生成 Title Page
    title = author_info.get("title", "Unknown Title")
    authors = author_info.get("authors", [])
    affiliations = author_info.get("affiliations", [])
    corresponding = author_info.get("corresponding", {})
    
    word_count = files_manifest.get("manuscript", {}).get("word_count", 0)
    figure_count = len(files_manifest.get("figures", []))
    table_count = len(files_manifest.get("tables", []))
    
    # 从 author_info 读取各类声明，未提供时使用通用默认值
    coi = author_info.get("conflict_of_interest", "The authors declare no competing interests.")
    funding = author_info.get("funding_statement")
    if not funding:
        funding = "This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors."
    data_avail = author_info.get("data_availability")
    if not data_avail:
        data_avail = "Data sharing is not applicable to this article as no datasets were generated or analyzed during the current study."
    contributions = author_info.get("author_contributions", "")
    
    title_page_path = render_title_page(
        title=title,
        authors=authors,
        affiliations=affiliations,
        corresponding_author=corresponding,
        word_count=word_count,
        figure_count=figure_count,
        table_count=table_count,
        conflict_of_interest=coi,
        funding_statement=funding,
        data_availability=data_avail,
        author_contributions=contributions
    )
    generated_files.append(title_page_path)
    
    # 2. 生成 Author List
    author_list_path = render_author_list(
        authors=authors,
        affiliations=affiliations
    )
    generated_files.append(author_list_path)
    
    # 3. 生成 Cover Letter
    cover_letter_path = render_cover_letter(
        editor_name="Editor-in-Chief",
        journal_name=schema.get("journal_name", "Unknown Journal"),
        title=title,
        authors=[a["name"] for a in authors],
        submission_statement=f"We wish to submit our manuscript entitled \"{title}\" for consideration for publication in {schema.get('journal_name', 'your journal')}.",
        conflict_of_interest=author_info.get("conflict_of_interest", "The authors declare no competing interests."),
        corresponding_author=corresponding
    )
    generated_files.append(cover_letter_path)
    
    # 4. 生成 Highlights（根据参数或 schema 要求）
    effective_highlights = highlights or author_info.get("highlights", [])
    if (with_highlights or schema.get("requires_highlights")) and effective_highlights:
        highlights_path = render_highlights(effective_highlights)
        generated_files.append(highlights_path)

    # 5. 生成 Author Biography（根据参数）
    if with_author_bios:
        author_bios = author_info.get("author_bios", [])
        if author_bios:
            bios_path = render_author_bios(author_bios)
            generated_files.append(bios_path)
        else:
            print("[WARN] author_bios field not found in author_info, skipping")
    
    # 6. 复制图表文件
    copy_and_rename_files(files_manifest)
    
    # 7. 复制主文档
    manuscript_dst = os.path.join(OUTPUT_DIR, "Manuscript.docx")
    shutil.copy2(manuscript_path, manuscript_dst)
    generated_files.append(manuscript_dst)
    print(f"[OK] Copied manuscript: Manuscript.docx")
    
    return {
        "output_directory": OUTPUT_DIR,
        "generated_files": generated_files,
        "timestamp": datetime.now().isoformat()
    }


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="文档渲染引擎")
    subparsers = parser.add_subparsers(dest="command", help="子命令")
    
    # title-page 子命令
    tp_parser = subparsers.add_parser("title-page", help="生成 Title Page")
    tp_parser.add_argument("--title", required=True, help="论文标题")
    tp_parser.add_argument("--authors", required=True, help="作者列表（逗号分隔）")
    tp_parser.add_argument("--affiliations", required=True, help="单位列表（分号分隔）")
    tp_parser.add_argument("--corresponding-name", required=True, help="通讯作者姓名")
    tp_parser.add_argument("--corresponding-email", required=True, help="通讯作者邮箱")
    tp_parser.add_argument("--word-count", type=int, default=0, help="字数")
    tp_parser.add_argument("--figure-count", type=int, default=0, help="图表数")
    tp_parser.add_argument("--table-count", type=int, default=0, help="表格数")
    
    # cover-letter 子命令
    cl_parser = subparsers.add_parser("cover-letter", help="生成 Cover Letter")
    cl_parser.add_argument("--editor", default="Editor-in-Chief", help="编辑姓名")
    cl_parser.add_argument("--journal", required=True, help="期刊名称")
    cl_parser.add_argument("--title", required=True, help="论文标题")
    cl_parser.add_argument("--authors", required=True, help="作者列表（逗号分隔）")
    cl_parser.add_argument("--statement", required=True, help="投稿声明")
    cl_parser.add_argument("--coi", default="The authors declare no competing interests.", 
                          help="利益冲突声明")
    cl_parser.add_argument("--corr-name", required=True, help="通讯作者姓名")
    cl_parser.add_argument("--corr-email", required=True, help="通讯作者邮箱")
    cl_parser.add_argument("--corr-affil", default="", help="通讯作者单位")
    
    # highlights 子命令
    hl_parser = subparsers.add_parser("highlights", help="生成 Highlights")
    hl_parser.add_argument("--items", nargs="+", required=True, help="要点列表")
    
    # full-package 子命令
    pkg_parser = subparsers.add_parser("full-package", help="生成完整投稿包")
    pkg_parser.add_argument("--manifest", required=True, help="文件清单路径")
    pkg_parser.add_argument("--author-info", required=True, help="作者信息 JSON 路径")
    pkg_parser.add_argument("--schema", required=True, help="期刊规则 Schema 路径")
    pkg_parser.add_argument("--output-dir", help="自定义输出目录（默认: ./Submission_Ready）")
    pkg_parser.add_argument("--with-highlights", action="store_true", help="生成 Highlights 文件")
    pkg_parser.add_argument("--with-author-bios", action="store_true", help="生成 Author Biography 文件")

    # author-bios 子命令
    ab_parser = subparsers.add_parser("author-bios", help="生成 Author Biography")
    ab_parser.add_argument("--bios-json", required=True, help="包含 author_bios 列表的 JSON 文件路径")
    
    args = parser.parse_args()
    
    if args.command == "title-page":
        authors = [{"name": name.strip(), "is_corresponding": False} 
                   for name in args.authors.split(",")]
        if authors:
            authors[-1]["is_corresponding"] = True  # 最后一个设为通讯作者
        
        affiliations = [aff.strip() for aff in args.affiliations.split(";")]
        
        render_title_page(
            title=args.title,
            authors=authors,
            affiliations=affiliations,
            corresponding_author={"name": args.corresponding_name, "email": args.corresponding_email},
            word_count=args.word_count,
            figure_count=args.figure_count,
            table_count=args.table_count
        )
    
    elif args.command == "cover-letter":
        render_cover_letter(
            editor_name=args.editor,
            journal_name=args.journal,
            title=args.title,
            authors=[a.strip() for a in args.authors.split(",")],
            submission_statement=args.statement,
            conflict_of_interest=args.coi,
            corresponding_author={
                "name": args.corr_name,
                "email": args.corr_email,
                "affiliation": args.corr_affil
            }
        )
    
    elif args.command == "highlights":
        render_highlights(args.items)
    
    elif args.command == "full-package":
        # 加载 JSON 文件
        with open(args.manifest, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
        with open(args.author_info, 'r', encoding='utf-8') as f:
            author_info = json.load(f)
        with open(args.schema, 'r', encoding='utf-8') as f:
            schema = json.load(f)

        manuscript_path = manifest.get("manuscript", {}).get("absolute_path")
        if not manuscript_path:
            print("[ERROR] Manuscript path not found")
            return

        result = generate_submission_package(
            manuscript_path=manuscript_path,
            files_manifest=manifest,
            author_info=author_info,
            schema=schema,
            with_highlights=args.with_highlights,
            with_author_bios=args.with_author_bios,
            output_dir=args.output_dir
        )

        print("\n" + "="*50)
        print("Submission package generated successfully")
        print("="*50)
        print(f"输出目录: {result['output_directory']}")
        print("\n生成文件:")
        for f in result['generated_files']:
            print(f"  [OK] {f}")

    elif args.command == "author-bios":
        with open(args.bios_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # 支持直接传 author_bios 列表，或包含 author_bios 字段的 author_info.json
        bios = data if isinstance(data, list) else data.get("author_bios", [])
        if not bios:
            print("[ERROR] author_bios data not found")
            return
        render_author_bios(bios)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Compliance Validator - 合规审查核心
执行三级合规检查：Fatal / Warning / Hint
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

try:
    from docx import Document
except ImportError:
    Document = None


# 章节锚点定义
SECTION_ANCHORS = {
    "abstract": ["abstract", "摘要", "summary"],
    "introduction": ["introduction", "引言", "背景", "background"],
    "methods": ["methods", "materials and methods", "methodology", "方法", "材料与方法"],
    "results": ["results", "结果", "findings"],
    "discussion": ["discussion", "讨论"],
    "conclusion": ["conclusion", "结论", "concluding remarks"],
    "references": ["references", "参考文献", "bibliography", "literature cited"],
    "acknowledgements": ["acknowledgements", "致谢", "acknowledgments", "funding"],
    "conflict_of_interest": ["conflict of interest", "competing interests", "利益冲突", "conflicts of interest"],
    "data_availability": ["data availability", "data availability statement", "数据可用性", "数据获取"],
    "ethics": ["ethics", "ethical", "ethics statement", "伦理", "伦理声明"],
    "author_contributions": ["author contributions", "作者贡献", "credit authorship"],
    "supplementary": ["supplementary", "supporting information", "附录", "补充材料"]
}


class ValidationResult:
    """验证结果"""
    def __init__(self):
        self.fatal_errors: List[Dict] = []
        self.warnings: List[Dict] = []
        self.hints: List[Dict] = []
    
    def add_fatal(self, rule_id: str, message: str, details: Dict = None, interactive: bool = False):
        self.fatal_errors.append({
            "level": "fatal",
            "rule_id": rule_id,
            "message": message,
            "details": details or {},
            "interactive": interactive
        })
    
    def add_warning(self, rule_id: str, message: str, details: Dict = None, suggestion: str = None):
        self.warnings.append({
            "level": "warning",
            "rule_id": rule_id,
            "message": message,
            "details": details or {},
            "suggestion": suggestion
        })
    
    def add_hint(self, rule_id: str, message: str, details: Dict = None):
        self.hints.append({
            "level": "hint",
            "rule_id": rule_id,
            "message": message,
            "details": details or {}
        })
    
    def to_dict(self) -> Dict:
        return {
            "summary": {
                "fatal_count": len(self.fatal_errors),
                "warning_count": len(self.warnings),
                "hint_count": len(self.hints),
                "passed": len(self.fatal_errors) == 0
            },
            "fatal_errors": self.fatal_errors,
            "warnings": self.warnings,
            "hints": self.hints
        }


def extract_sections(docx_path: str) -> Dict[str, List[str]]:
    """从文档中提取各章节内容"""
    sections = {key: [] for key in SECTION_ANCHORS.keys()}
    sections["_uncategorized"] = []
    
    if not Document:
        return sections
    
    try:
        doc = Document(docx_path)
        current_section = "_uncategorized"
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            
            # 检测是否是章节标题
            text_lower = text.lower()
            is_heading = para.style.name.startswith("Heading") or len(text) < 100
            
            if is_heading:
                for section_key, anchors in SECTION_ANCHORS.items():
                    for anchor in anchors:
                        if anchor in text_lower:
                            current_section = section_key
                            break
            
            sections[current_section].append(text)
        
        return sections
    except Exception as e:
        print(f"Error extracting sections: {e}")
        return sections


def is_blind_review_safe(manuscript_path: str, author_names: List[str], affiliations: List[str]) -> Tuple[bool, List[str]]:
    """检查双盲评审模式下是否泄露作者信息"""
    if not Document:
        return True, []
    
    leaks = []
    
    try:
        doc = Document(manuscript_path)
        full_text = "\n".join([p.text for p in doc.paragraphs])
        full_text_lower = full_text.lower()
        
        # 检查作者姓名
        for name in author_names:
            if name.lower() in full_text_lower:
                # 排除作者列表部分（通常在开头）
                lines = full_text.split("\n")
                for i, line in enumerate(lines[5:], start=5):  # 跳过前5行
                    if name.lower() in line.lower():
                        leaks.append(f"第 {i} 行发现作者姓名: '{name}'")
        
        # 检查单位信息
        for aff in affiliations:
            if len(aff) > 5 and aff.lower() in full_text_lower:  # 避免匹配短词
                lines = full_text.split("\n")
                for i, line in enumerate(lines[5:], start=5):
                    if aff.lower() in line.lower():
                        leaks.append(f"第 {i} 行发现单位信息: '{aff[:50]}...'")
        
        return len(leaks) == 0, leaks
    except Exception:
        return True, []


def validate_manuscript(
    manuscript_path: str,
    schema: Dict,
    figures: List[Dict],
    tables: List[Dict],
    author_info: Optional[Dict] = None
) -> ValidationResult:
    """
    执行完整合规检查
    
    Args:
        manuscript_path: 主文档路径
        schema: 期刊规则 Schema
        figures: 图表清单
        tables: 表格清单
        author_info: 作者信息（可选）
    
    Returns:
        ValidationResult: 验证结果
    """
    result = ValidationResult()
    
    if not Document:
        result.add_fatal("SYS001", "缺少 python-docx 库，无法解析文档")
        return result
    
    # 提取文档章节
    sections = extract_sections(manuscript_path)
    
    # 获取规则
    manuscript_rules = schema.get("rules", {}).get("manuscript", {})
    figure_rules = schema.get("rules", {}).get("figures", {})
    title_page_rules = schema.get("rules", {}).get("title_page", {})
    
    # ========== Fatal Checks ==========

    # F001: 字数检查 - 统计全文所有段落（不依赖章节识别）
    try:
        doc_full = Document(manuscript_path)
        full_text = " ".join([p.text for p in doc_full.paragraphs])
        word_count = len(full_text.split())
    except Exception:
        word_count = 0
    max_words = manuscript_rules.get("max_word_count", 10000)
    if word_count > max_words:
        result.add_fatal(
            "F001",
            f"字数超限: {word_count}/{max_words}",
            {"actual": word_count, "limit": max_words}
        )

    # F002: 通讯作者邮箱
    corresponding = (author_info or {}).get("corresponding", {})
    if not corresponding.get("email"):
        result.add_fatal(
            "F002",
            "缺少通讯作者邮箱",
            {"field": "corresponding.email"},
            interactive=True
        )
    
    # F003: 利益冲突声明
    if schema.get("rules", {}).get("requires_coi", True):
        coi_section = sections.get("conflict_of_interest", [])
        if not coi_section or len("".join(coi_section)) < 10:
            result.add_fatal(
                "F003",
                "缺少利益冲突声明",
                {"section": "conflict_of_interest"},
                interactive=True
            )
    
    # F004: 数据可用性声明
    if schema.get("rules", {}).get("requires_data_availability", False):
        da_section = sections.get("data_availability", [])
        if not da_section or len("".join(da_section)) < 10:
            result.add_fatal(
                "F004",
                "缺少数据可用性声明",
                {"section": "data_availability"},
                interactive=True
            )
    
    # F005: 图表数量 (兼容 figures.max_count 和 manuscript.max_figures 两种字段名)
    max_figures = figure_rules.get("max_count") or manuscript_rules.get("max_figures", 10)
    if len(figures) > max_figures:
        result.add_fatal(
            "F005",
            f"图表数量超限: {len(figures)}/{max_figures}",
            {"actual": len(figures), "limit": max_figures}
        )
    
    # F006: 缺少摘要
    abstract_text = " ".join(sections.get("abstract", []))
    if len(abstract_text) < 50:
        result.add_fatal(
            "F006",
            "缺少摘要或摘要过短",
            {"abstract_length": len(abstract_text)}
        )
    
    # F007: 关键词检查 - 搜索文档中的 Keywords 行
    min_keywords = manuscript_rules.get("min_keywords", 3)
    max_keywords = manuscript_rules.get("max_keywords", 6)
    if min_keywords > 0:
        try:
            doc_kw = Document(manuscript_path)
            full_text_kw = "\n".join([p.text for p in doc_kw.paragraphs])
            kw_match = re.search(
                r'(?:keywords?|key\s+words?)[:\s]+(.+)',
                full_text_kw,
                re.IGNORECASE
            )
            if kw_match:
                kw_text = kw_match.group(1).strip()
                keywords = [k.strip() for k in re.split(r'[;,·•]\s*', kw_text) if k.strip()]
                if len(keywords) < min_keywords:
                    result.add_fatal(
                        "F007",
                        f"关键词数量不足: 发现 {len(keywords)} 个，至少需要 {min_keywords} 个",
                        {"found": len(keywords), "min_required": min_keywords},
                        interactive=True
                    )
                elif max_keywords and len(keywords) > max_keywords:
                    result.add_warning(
                        "W007",
                        f"关键词数量过多: {len(keywords)} 个（建议不超过 {max_keywords} 个）",
                        {"found": len(keywords), "max_recommended": max_keywords}
                    )
            else:
                result.add_fatal(
                    "F007",
                    f"未找到关键词行（至少需要 {min_keywords} 个关键词）",
                    {"min_required": min_keywords},
                    interactive=True
                )
        except Exception:
            pass  # 解析失败时跳过关键词检查
    
    # ========== Warning Checks ==========
    
    # W001: 双盲评审泄密风险
    review_mode = schema.get("review_mode", "single_blind")
    if review_mode == "double_blind" and author_info:
        author_names = [a.get("name", "") for a in author_info.get("authors", []) if a.get("name")]
        affiliations_list = author_info.get("affiliations", [])
        is_safe, leaks = is_blind_review_safe(manuscript_path, author_names, affiliations_list)
        if not is_safe:
            result.add_warning(
                "W001",
                "双盲评审: 正文疑似包含作者单位/姓名",
                {"leaks": leaks[:3]},  # 最多显示3处
                suggestion="检查页眉、页脚、致谢、作者单位描述等处"
            )
    
    # W002: 参考文献数量
    references = sections.get("references", [])
    ref_count = len([r for r in references if re.match(r"^\[?\d+\]?[\.\s]", r.strip())])
    min_refs = manuscript_rules.get("min_references", 10)
    max_refs = manuscript_rules.get("max_references", 100)
    if ref_count < min_refs or ref_count > max_refs:
        result.add_warning(
            "W002",
            f"参考文献数量异常: {ref_count}（建议范围: {min_refs}-{max_refs}）",
            {"actual": ref_count, "recommended_range": [min_refs, max_refs]}
        )
    
    # W003: 图片分辨率
    min_dpi = figure_rules.get("min_resolution_dpi", 300)
    low_res_images = [f for f in figures if f.get("dpi") and f["dpi"] < min_dpi]
    for img in low_res_images:
        result.add_warning(
            "W003",
            f"图片分辨率不足: {img['filename']} ({img.get('dpi', '未知')}dpi，推荐 {min_dpi}dpi)",
            {"file": img["filename"], "current_dpi": img.get("dpi"), "recommended_dpi": min_dpi},
            suggestion="请使用高分辨率图源重新导出"
        )
    
    # W005: 标题长度检查
    # 这里简化处理，实际应从 title_page 数据中获取
    max_title = title_page_rules.get("max_title_length", 200)
    
    # W006: 伦理声明
    has_ethics_keywords = any(kw in abstract_text.lower() for kw in 
                              ["patient", "patients", "human", "humans", "animal", "animals", 
                               "clinical", "trial", "subject", "subjects"])
    ethics_section = sections.get("ethics", [])
    if has_ethics_keywords and (not ethics_section or len("".join(ethics_section)) < 10):
        result.add_warning(
            "W006",
            "本文涉及人体/动物研究，建议添加伦理声明",
            {"detected_keywords": ["patient", "clinical"]}  # 简化
        )
    
    # ========== Hint Checks ==========
    
    # H001: 图片文件大小提示
    for img in figures:
        file_size = os.path.getsize(img.get("absolute_path", "")) if img.get("absolute_path") else 0
        if file_size > 0 and file_size < 100 * 1024:  # < 100KB
            result.add_hint(
                "H001",
                f"图片文件较小 ({file_size/1024:.1f}KB)，建议检查清晰度: {img['filename']}",
                {"file": img["filename"], "size_kb": file_size/1024}
            )
    
    # H004: ORCID 建议
    if author_info and not all(a.get("orcid") for a in author_info.get("authors", [])):
        result.add_hint(
            "H004",
            "建议为所有作者添加 ORCID 以提升学术可见性",
            {"authors_without_orcid": len([a for a in author_info.get("authors", []) if not a.get("orcid")])}
        )
    
    return result


def save_validation_report(result: ValidationResult, output_path: str = "validation_report.json"):
    """保存验证报告"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)
    print(f"[OK] 验证报告已保存: {output_path}")


def print_validation_summary(result: ValidationResult):
    """打印验证摘要"""
    summary = result.to_dict()["summary"]
    
    print("\n" + "="*50)
    print("📋 合规检查结果")
    print("="*50)
    
    if summary["fatal_count"] > 0:
        print(f"\n[FATAL] 致命错误: {summary['fatal_count']} 项")
        for err in result.fatal_errors:
            print(f"   [{err['rule_id']}] {err['message']}")
            if err.get("interactive"):
                print(f"      └─ 支持交互补充")
    
    if summary["warning_count"] > 0:
        print(f"\n[WARNING] 警告: {summary['warning_count']} 项")
        for warn in result.warnings:
            print(f"   [{warn['rule_id']}] {warn['message']}")
            if warn.get("suggestion"):
                print(f"      └─ 建议: {warn['suggestion']}")
    
    if summary["hint_count"] > 0:
        print(f"\n[HINT] 提示: {summary['hint_count']} 项")
        for hint in result.hints:
            print(f"   [{hint['rule_id']}] {hint['message']}")
    
    if summary["passed"]:
        print("\n✅ 所有检查通过！")
    else:
        print(f"\n❌ 发现 {summary['fatal_count']} 项致命错误，需要修正")
    
    print("="*50)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="合规审查核心")
    parser.add_argument("--manuscript", "-m", required=True, help="主文档路径")
    parser.add_argument("--schema", "-s", required=True, help="期刊规则 Schema 路径")
    parser.add_argument("--manifest", "-f", help="文件清单路径 (files_manifest.json)")
    parser.add_argument("--output", "-o", default="validation_report.json", help="输出报告路径")
    
    args = parser.parse_args()
    
    # 加载 Schema
    with open(args.schema, 'r', encoding='utf-8') as f:
        schema = json.load(f)
    
    # 加载文件清单（如果有）
    figures = []
    tables = []
    author_info = None
    
    if args.manifest and os.path.exists(args.manifest):
        with open(args.manifest, 'r', encoding='utf-8') as f:
            manifest = json.load(f)
        figures = manifest.get("figures", [])
        tables = manifest.get("tables", [])
        author_info = manifest.get("author_info")
    
    # 执行验证
    print(f"🔍 开始验证: {args.manuscript}")
    print(f"📖 期刊规则: {schema.get('journal_name', 'Unknown')}")
    
    result = validate_manuscript(args.manuscript, schema, figures, tables, author_info)
    
    # 打印摘要
    print_validation_summary(result)
    
    # 保存报告
    save_validation_report(result, args.output)


if __name__ == "__main__":
    main()

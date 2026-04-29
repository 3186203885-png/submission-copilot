#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Submission Wizard - 交互式投稿向导
整合声明审查、版本生成、子文件夹组织和最终检查提醒
"""

import os
import sys
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime

# 尝试导入 docx
try:
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False
    print("[WARN] python-docx 未安装，将使用基本功能")


class SubmissionWizard:
    """交互式投稿向导"""
    
    def __init__(self, schema: Dict, author_info: Dict, manifest: Dict, 
                 manuscript_path: str, output_base_dir: str = "./Submission_Ready"):
        """
        初始化向导
        
        Args:
            schema: 期刊规则 Schema
            author_info: 作者信息
            manifest: 文件清单
            manuscript_path: 主文档路径
            output_base_dir: 输出基础目录
        """
        self.schema = schema
        self.author_info = author_info
        self.manifest = manifest
        self.manuscript_path = manuscript_path
        self.output_base_dir = output_base_dir
        
        # 收集需要生成的声明类型
        self.required_declarations = []
        self.user_choices = {
            "declarations": {},
            "generate_anonymous": False,
            "generate_full": True,
            "separate_folders": True
        }
        
    def analyze_schema_requirements(self) -> List[Dict]:
        """
        分析期刊指南中的声明要求
        
        Returns:
            List[Dict]: 需要的声明列表
        """
        declarations = []
        
        # 检查伦理声明
        rules = self.schema.get("rules", {})
        
        # 从 manuscript_rules 中获取 requires_ethics
        manuscript_rules = rules.get("manuscript", {})
        if manuscript_rules.get("requires_ethics"):
            declarations.append({
                "type": "ethics",
                "name": "伦理声明 (Ethics Statement)",
                "description": "涉及人体/动物研究的伦理审批信息",
                "required": True,
                "prompt": "期刊要求提供伦理声明。请输入伦理审批信息（如：本研究经XX大学伦理委员会批准，批准号：XXX）："
            })
        
        # 检查 AI 使用声明
        if manuscript_rules.get("requires_ai_declaration"):
            declarations.append({
                "type": "ai",
                "name": "AI 使用声明 (AI Declaration)",
                "description": "说明是否使用 AI 工具辅助写作",
                "required": True,
                "prompt": "期刊要求声明 AI 使用情况。请输入 AI 使用声明（如：本研究未使用 AI 工具；或说明使用了哪些 AI 工具及用途）："
            })
        
        # 检查数据可用性声明
        if self.schema.get("requires_data_availability"):
            declarations.append({
                "type": "data_availability",
                "name": "数据可用性声明 (Data Availability)",
                "description": "说明研究数据的获取方式",
                "required": True,
                "prompt": "期刊要求提供数据可用性声明。请输入数据获取方式（如：数据可根据合理要求向通讯作者索取）："
            })
        
        # 检查代码可用性声明
        if manuscript_rules.get("requires_code_availability"):
            declarations.append({
                "type": "code_availability",
                "name": "代码可用性声明 (Code Availability)",
                "description": "说明研究代码的获取方式",
                "required": False,
                "prompt": "是否提供代码可用性声明？（建议提供以增强研究可重复性）"
            })
        
        # 检查临床试验注册
        if manuscript_rules.get("requires_trial_registration"):
            declarations.append({
                "type": "trial_registration",
                "name": "临床试验注册 (Trial Registration)",
                "description": "临床试验的注册信息",
                "required": True,
                "prompt": "期刊要求提供临床试验注册信息。请输入注册号和注册平台（如：ClinicalTrials.gov, NCTXXXXXXXX）："
            })
        
        # 检查作者贡献声明
        if "author_contributions" in rules.get("title_page", {}).get("required_fields", []):
            declarations.append({
                "type": "contributions",
                "name": "作者贡献声明 (Author Contributions)",
                "description": "说明每位作者的具体贡献",
                "required": True,
                "prompt": "请输入作者贡献声明（如：A 设计研究；B 收集数据；C 分析数据并撰写初稿）："
            })
        
        # 检查资助声明
        if "funding" in rules.get("title_page", {}).get("required_fields", []):
            declarations.append({
                "type": "funding",
                "name": "资助声明 (Funding)",
                "description": "说明研究资助来源",
                "required": False,
                "prompt": "是否有研究资助需要声明？（如有，请输入资助机构和项目编号）"
            })
        
        # 检查利益冲突 - 虽然通常必需，但也询问
        if self.schema.get("requires_coi", True):
            declarations.append({
                "type": "conflict_of_interest",
                "name": "利益冲突声明 (Conflict of Interest)",
                "description": "声明潜在的利益冲突",
                "required": True,
                "prompt": "请输入利益冲突声明（如：作者声明无利益冲突；或说明具体利益冲突）："
            })
        
        return declarations
    
    def interactive_declaration_collection(self):
        """交互式收集声明信息"""
        print("\n" + "=" * 60)
        print("📋 投稿声明信息收集")
        print("=" * 60)
        print(f"期刊：{self.schema.get('journal_name', 'Unknown')}")
        print(f"根据期刊指南要求，需要收集以下声明信息：\n")
        
        declarations = self.analyze_schema_requirements()
        
        if not declarations:
            print("✅ 根据当前期刊指南，没有额外的声明要求。\n")
            return
        
        print(f"发现 {len(declarations)} 项声明要求：\n")
        
        for i, decl in enumerate(declarations, 1):
            print(f"{i}. {decl['name']}")
            print(f"   说明：{decl['description']}")
            if decl['required']:
                print(f"   ⚠️  此项为必填")
            else:
                print(f"   💡 此项为建议提供")
            print()
        
        # 逐项询问
        for decl in declarations:
            print(f"\n{'='*60}")
            print(f"【{decl['name']}】")
            
            # 检查 author_info 中是否已有此项
            existing = self.author_info.get("declarations", {}).get(decl['type'], "")
            
            if existing:
                print(f"✓ 发现已有信息：{existing[:100]}...")
                use_existing = input("是否使用已有信息？(Y/n): ").strip().lower()
                if use_existing != 'n':
                    self.user_choices["declarations"][decl['type']] = existing
                    continue
            
            if decl['required']:
                print(f"⚠️  此项为必填，必须提供")
                while True:
                    value = input(f"{decl['prompt']}\n> ").strip()
                    if value:
                        self.user_choices["declarations"][decl['type']] = value
                        break
                    print("❌ 此项不能为空，请重新输入")
            else:
                print(f"💡 此项为建议提供")
                choice = input(f"是否需要包含 {decl['name']}？(y/N): ").strip().lower()
                if choice == 'y':
                    value = input(f"{decl['prompt']}\n> ").strip()
                    if value:
                        self.user_choices["declarations"][decl['type']] = value
        
        print("\n" + "=" * 60)
        print("✅ 声明信息收集完成")
        print("=" * 60)
    
    def interactive_version_selection(self):
        """交互式选择生成版本"""
        print("\n" + "=" * 60)
        print("📦 投稿版本选择")
        print("=" * 60)
        
        review_mode = self.schema.get("review_mode", "single_blind")
        print(f"期刊审稿模式：{review_mode}")
        
        if review_mode == "double_blind":
            print("\n⚠️  该期刊采用双盲审稿模式，需要提交匿名版本")
            print("   - 匿名版：去除所有作者身份信息（用于审稿）")
            print("   - 完整版：包含完整作者信息（用于接受后发表）")
            
            while True:
                print("\n请选择要生成的版本：")
                print("  1. 仅生成匿名版")
                print("  2. 仅生成完整版")
                print("  3. 同时生成匿名版和完整版（推荐）")
                
                choice = input("\n请输入选项 (1/2/3): ").strip()
                
                if choice == "1":
                    self.user_choices["generate_anonymous"] = True
                    self.user_choices["generate_full"] = False
                    break
                elif choice == "2":
                    self.user_choices["generate_anonymous"] = False
                    self.user_choices["generate_full"] = True
                    break
                elif choice == "3":
                    self.user_choices["generate_anonymous"] = True
                    self.user_choices["generate_full"] = True
                    break
                else:
                    print("❌ 无效选项，请重新输入")
        else:
            print("\n该期刊采用单盲审稿模式，通常只需要完整版")
            choice = input("是否同时生成匿名版作为备用？(y/N): ").strip().lower()
            self.user_choices["generate_anonymous"] = (choice == 'y')
            self.user_choices["generate_full"] = True
        
        # 询问文件夹组织方式
        print("\n" + "=" * 60)
        print("📁 文件组织方式")
        print("=" * 60)
        
        if self.user_choices["generate_anonymous"] and self.user_choices["generate_full"]:
            print("\n建议将不同版本放在不同子文件夹中：")
            print("  - Anonymous/    匿名版文件")
            print("  - Full_Info/    完整版文件")
            
            sep_choice = input("\n是否使用子文件夹组织？(Y/n): ").strip().lower()
            self.user_choices["separate_folders"] = (sep_choice != 'n')
        else:
            self.user_choices["separate_folders"] = False
        
        print("\n✅ 版本选择完成")
    
    def create_output_structure(self) -> Dict[str, str]:
        """
        创建输出目录结构
        
        Returns:
            Dict[str, str]: 各版本的输出目录路径
        """
        journal_abbrev = self.schema.get("journal_abbrev", "Submission").strip()
        timestamp = datetime.now().strftime("%Y%m%d")
        base_dir = Path(self.output_base_dir) / f"{journal_abbrev}_{timestamp}"
        
        dirs = {}
        
        if self.user_choices["separate_folders"]:
            if self.user_choices["generate_anonymous"]:
                dirs["anonymous"] = str(base_dir / "Anonymous")
            if self.user_choices["generate_full"]:
                dirs["full"] = str(base_dir / "Full_Info")
        else:
            dirs["default"] = str(base_dir)
        
        # 创建目录
        for path in dirs.values():
            os.makedirs(path, exist_ok=True)
        
        return dirs
    
    def generate_title_page(self, output_dir: str, anonymous: bool = False) -> str:
        """
        生成 Title Page
        
        Args:
            output_dir: 输出目录
            anonymous: 是否为匿名版
            
        Returns:
            str: 生成的文件路径
        """
        if not HAS_DOCX:
            print("[ERROR] 需要安装 python-docx")
            return None
        
        output_path = os.path.join(output_dir, "Title_Page.docx")
        
        doc = Document()
        
        # 标题
        title = self.author_info.get("title", "Unknown Title")
        title_para = doc.add_paragraph()
        title_run = title_para.add_run(title)
        title_run.bold = True
        title_run.font.size = Pt(14)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_paragraph()
        
        if anonymous:
            # 匿名版：隐藏作者信息
            author_para = doc.add_paragraph()
            author_run = author_para.add_run("[Author names withheld for peer review]")
            author_run.italic = True
            author_run.font.size = Pt(12)
            author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            doc.add_paragraph()
            
            aff_para = doc.add_paragraph()
            aff_run = aff_para.add_run("[Affiliations withheld for peer review]")
            aff_run.italic = True
            aff_run.font.size = Pt(12)
            aff_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            doc.add_paragraph()
            
            corr_para = doc.add_paragraph()
            corr_run = corr_para.add_run("[Corresponding author contact withheld]")
            corr_run.italic = True
            corr_run.font.size = Pt(12)
            corr_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            # 完整版：显示所有信息
            authors = self.author_info.get("authors", [])
            author_line = ""
            for i, author in enumerate(authors):
                author_line += author.get("name", "")
                if author.get("is_corresponding"):
                    author_line += "*"
                if i < len(authors) - 1:
                    author_line += ", "
            
            author_para = doc.add_paragraph()
            author_run = author_para.add_run(author_line)
            author_run.font.size = Pt(12)
            author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            doc.add_paragraph()
            
            # 单位
            affiliations = self.author_info.get("affiliations", [])
            for i, aff in enumerate(affiliations, 1):
                aff_para = doc.add_paragraph()
                aff_run = aff_para.add_run(f"{i}. {aff}")
                aff_run.font.size = Pt(12)
                aff_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            doc.add_paragraph()
            
            # 通讯作者
            corresponding = self.author_info.get("corresponding", {})
            if corresponding.get("email"):
                corr_para = doc.add_paragraph()
                corr_run = corr_para.add_run(f"*Corresponding author: {corresponding['email']}")
                corr_run.italic = True
                corr_run.font.size = Pt(12)
                corr_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        doc.add_paragraph()
        doc.add_paragraph()
        
        # 添加收集到的声明
        declarations = self.user_choices.get("declarations", {})
        
        # 利益冲突
        if "conflict_of_interest" in declarations:
            doc.add_paragraph()
            coi_para = doc.add_paragraph()
            coi_title = coi_para.add_run("Conflict of Interest: ")
            coi_title.bold = True
            coi_title.font.size = Pt(12)
            coi_text = coi_para.add_run(declarations["conflict_of_interest"])
            coi_text.font.size = Pt(12)
        
        # 资助声明
        if "funding" in declarations:
            doc.add_paragraph()
            fund_para = doc.add_paragraph()
            fund_title = fund_para.add_run("Funding: ")
            fund_title.bold = True
            fund_title.font.size = Pt(12)
            fund_text = fund_para.add_run(declarations["funding"])
            fund_text.font.size = Pt(12)
        
        # 伦理声明
        if "ethics" in declarations:
            doc.add_paragraph()
            ethics_para = doc.add_paragraph()
            ethics_title = ethics_para.add_run("Ethics Statement: ")
            ethics_title.bold = True
            ethics_title.font.size = Pt(12)
            ethics_text = ethics_para.add_run(declarations["ethics"])
            ethics_text.font.size = Pt(12)
        
        # 数据可用性
        if "data_availability" in declarations:
            doc.add_paragraph()
            data_para = doc.add_paragraph()
            data_title = data_para.add_run("Data Availability: ")
            data_title.bold = True
            data_title.font.size = Pt(12)
            data_text = data_para.add_run(declarations["data_availability"])
            data_text.font.size = Pt(12)
        
        # AI 使用声明
        if "ai" in declarations:
            doc.add_paragraph()
            ai_para = doc.add_paragraph()
            ai_title = ai_para.add_run("AI Usage Declaration: ")
            ai_title.bold = True
            ai_title.font.size = Pt(12)
            ai_text = ai_para.add_run(declarations["ai"])
            ai_text.font.size = Pt(12)
        
        # 作者贡献
        if "contributions" in declarations:
            doc.add_paragraph()
            contrib_para = doc.add_paragraph()
            contrib_title = contrib_para.add_run("Author Contributions: ")
            contrib_title.bold = True
            contrib_title.font.size = Pt(12)
            contrib_text = contrib_para.add_run(declarations["contributions"])
            contrib_text.font.size = Pt(12)
        
        doc.save(output_path)
        print(f"[OK] Title Page generated: {output_path}")
        return output_path
    
    def generate_cover_letter(self, output_dir: str, anonymous: bool = False) -> str:
        """
        生成 Cover Letter
        
        Args:
            output_dir: 输出目录
            anonymous: 是否为匿名版
            
        Returns:
            str: 生成的文件路径
        """
        if not HAS_DOCX:
            print("[ERROR] 需要安装 python-docx")
            return None
        
        output_path = os.path.join(output_dir, "Cover_Letter.docx")
        
        doc = Document()
        
        # 日期
        date_para = doc.add_paragraph()
        date_run = date_para.add_run(datetime.now().strftime("%B %d, %Y"))
        date_run.font.size = Pt(12)
        
        doc.add_paragraph()
        
        # 称呼
        editor_name = self.author_info.get("editor_name", "Editor-in-Chief")
        editor_para = doc.add_paragraph()
        editor_run = editor_para.add_run(f"Dear {editor_name},")
        editor_run.font.size = Pt(12)
        
        doc.add_paragraph()
        
        # 投稿声明
        title = self.author_info.get("title", "Unknown Title")
        journal_name = self.schema.get("journal_name", "your journal")
        
        statement_para = doc.add_paragraph()
        statement_text = f"We wish to submit our manuscript entitled \"{title}\" for consideration for publication in {journal_name}."
        statement_run = statement_para.add_run(statement_text)
        statement_run.font.size = Pt(12)
        
        doc.add_paragraph()
        
        # 如果是匿名版，说明匿名投稿
        if anonymous:
            anon_para = doc.add_paragraph()
            anon_text = "Note: This submission is prepared for double-blind peer review. Author identities have been removed from the manuscript."
            anon_run = anon_para.add_run(anon_text)
            anon_run.italic = True
            anon_run.font.size = Pt(12)
            doc.add_paragraph()
        
        # 利益冲突声明
        declarations = self.user_choices.get("declarations", {})
        coi_text = declarations.get("conflict_of_interest", "The authors declare no competing interests.")
        
        coi_para = doc.add_paragraph()
        coi_title = coi_para.add_run("Conflict of Interest: ")
        coi_title.bold = True
        coi_title.font.size = Pt(12)
        coi_content = coi_para.add_run(coi_text)
        coi_content.font.size = Pt(12)
        
        doc.add_paragraph()
        
        # 结尾
        closing_para = doc.add_paragraph()
        closing_run = closing_para.add_run("Sincerely,")
        closing_run.font.size = Pt(12)
        
        doc.add_paragraph()
        
        if anonymous:
            # 匿名版使用占位符
            name_para = doc.add_paragraph()
            name_run = name_para.add_run("[Name withheld for peer review]")
            name_run.italic = True
            name_run.font.size = Pt(12)
            
            affil_para = doc.add_paragraph()
            affil_run = affil_para.add_run("[Affiliation withheld for peer review]")
            affil_run.italic = True
            affil_run.font.size = Pt(12)
        else:
            # 完整版使用真实信息
            corresponding = self.author_info.get("corresponding", {})
            name_para = doc.add_paragraph()
            name_run = name_para.add_run(corresponding.get("name", ""))
            name_run.font.size = Pt(12)
            
            affil = corresponding.get("affiliation", "")
            if affil:
                affil_para = doc.add_paragraph()
                affil_run = affil_para.add_run(affil)
                affil_run.font.size = Pt(12)
            
            email = corresponding.get("email", "")
            if email:
                email_para = doc.add_paragraph()
                email_run = email_para.add_run(f"Email: {email}")
                email_run.font.size = Pt(12)
        
        doc.save(output_path)
        print(f"[OK] Cover Letter generated: {output_path}")
        return output_path
    
    def copy_manuscript(self, output_dir: str, anonymous: bool = False) -> str:
        """
        复制主文档
        
        Args:
            output_dir: 输出目录
            anonymous: 是否为匿名版
            
        Returns:
            str: 复制后的文件路径
        """
        if anonymous:
            dst_name = "Manuscript_Anonymous.docx"
        else:
            dst_name = "Manuscript.docx"
        
        dst_path = os.path.join(output_dir, dst_name)
        
        # 如果只是复制文件
        if not anonymous:
            shutil.copy2(self.manuscript_path, dst_path)
        else:
            # 匿名版需要处理文档（简化版，仅复制）
            # 实际使用时可能需要更复杂的匿名化处理
            print("[WARN] 匿名版主文档需要手动确认已去除作者信息")
            shutil.copy2(self.manuscript_path, dst_path)
        
        print(f"[OK] Manuscript copied: {dst_path}")
        return dst_path
    
    def generate_package(self) -> Dict:
        """
        生成完整的投稿包
        
        Returns:
            Dict: 生成结果
        """
        print("\n" + "=" * 60)
        print("🚀 开始生成投稿文件包")
        print("=" * 60)
        
        # 创建目录结构
        dirs = self.create_output_structure()
        generated_files = []
        
        # 生成完整版
        if self.user_choices["generate_full"]:
            print("\n📄 生成完整版文件...")
            full_dir = dirs.get("full") or dirs.get("default")
            
            title_page = self.generate_title_page(full_dir, anonymous=False)
            if title_page:
                generated_files.append(("完整版-标题页", title_page))
            
            cover_letter = self.generate_cover_letter(full_dir, anonymous=False)
            if cover_letter:
                generated_files.append(("完整版-投稿信", cover_letter))
            
            manuscript = self.copy_manuscript(full_dir, anonymous=False)
            if manuscript:
                generated_files.append(("完整版-正文", manuscript))
        
        # 生成匿名版
        if self.user_choices["generate_anonymous"]:
            print("\n📄 生成匿名版文件...")
            anon_dir = dirs.get("anonymous") or dirs.get("default")
            
            title_page_anon = self.generate_title_page(anon_dir, anonymous=True)
            if title_page_anon:
                generated_files.append(("匿名版-标题页", title_page_anon))
            
            cover_letter_anon = self.generate_cover_letter(anon_dir, anonymous=True)
            if cover_letter_anon:
                generated_files.append(("匿名版-投稿信", cover_letter_anon))
            
            manuscript_anon = self.copy_manuscript(anon_dir, anonymous=True)
            if manuscript_anon:
                generated_files.append(("匿名版-正文", manuscript_anon))
        
        # 保存配置摘要
        summary = {
            "journal": self.schema.get("journal_name"),
            "generated_at": datetime.now().isoformat(),
            "versions": {
                "full": self.user_choices["generate_full"],
                "anonymous": self.user_choices["generate_anonymous"]
            },
            "declarations": list(self.user_choices["declarations"].keys()),
            "files": generated_files
        }
        
        summary_path = os.path.join(
            dirs.get("default") or list(dirs.values())[0], 
            "generation_summary.json"
        )
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        print("\n" + "=" * 60)
        print("✅ 投稿文件包生成完成")
        print("=" * 60)
        
        for name, path in generated_files:
            print(f"  [{name}] {path}")
        
        return summary
    
    def final_check_reminder(self):
        """最终检查提醒"""
        print("\n" + "=" * 60)
        print("⚠️  提交前最终检查清单")
        print("=" * 60)
        
        print("""
【必须检查项】

1. 📄 参考文献
   □ 检查所有引用文献是否完整（作者、年份、标题、期刊/出版社、页码）
   □ 确认文中引用与参考文献列表一一对应
   □ 检查参考文献格式是否符合期刊要求
   □ 确认 DOI 或 URL 链接有效（如需要）

2. 🖼️ 图表质量
   □ 图片分辨率 ≥ 300 DPI（印刷要求）
   □ 图表字体清晰可读
   □ 图表标题和说明完整
   □ 图表编号连续且正确引用

3. 📊 数据完整性
   □ 检查表格数据与正文描述一致
   □ 统计结果数值正确
   □ 单位标注统一规范

4. ✍️ 语言和格式
   □ 拼写和语法检查（建议使用 Grammarly 或类似工具）
   □ 统一使用英式/美式英语
   □ 术语使用一致
   □ 标点符号规范

5. 🔒 匿名性检查（双盲审稿）
   □ 删除页眉页脚中的作者信息
   □ 删除致谢中的个人感谢
   □ 检查参考文献中是否有自引暴露身份
   □ 删除文档属性中的作者信息

6. 📋 声明完整性
   □ 利益冲突声明
   □ 资助声明
   □ 伦理声明（如涉及人体/动物研究）
   □ 数据可用性声明
   □ AI 使用声明（如适用）

【建议检查项】

7. 📧 联系方式
   □ 通讯作者邮箱有效
   □ 通讯作者地址完整

8. 📝 投稿系统准备
   □ 准备好 ORCID 账号
   □ 准备好推荐审稿人名单（如需要）
   □ 准备好回避审稿人名单（如需要）
   □ 阅读并理解期刊的版权协议

""")
        
        print("=" * 60)
        print("💡 提示：完成以上检查后再提交，可大大提高投稿成功率！")
        print("=" * 60)


def main():
    """主函数 - 命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Submission Wizard - 交互式投稿向导")
    parser.add_argument("--schema", "-s", required=True, help="期刊规则 Schema 路径")
    parser.add_argument("--author-info", "-a", required=True, help="作者信息 JSON 路径")
    parser.add_argument("--manifest", "-m", required=True, help="文件清单路径")
    parser.add_argument("--manuscript", "-ms", required=True, help="主文档路径")
    parser.add_argument("--output-dir", "-o", default="./Submission_Ready", help="输出基础目录")
    parser.add_argument("--non-interactive", action="store_true", help="非交互模式（使用默认配置）")
    
    args = parser.parse_args()
    
    # 加载数据
    with open(args.schema, 'r', encoding='utf-8') as f:
        schema = json.load(f)
    
    with open(args.author_info, 'r', encoding='utf-8') as f:
        author_info = json.load(f)
    
    with open(args.manifest, 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    
    # 初始化向导
    wizard = SubmissionWizard(
        schema=schema,
        author_info=author_info,
        manifest=manifest,
        manuscript_path=args.manuscript,
        output_base_dir=args.output_dir
    )
    
    # 交互式收集信息
    if not args.non_interactive:
        wizard.interactive_declaration_collection()
        wizard.interactive_version_selection()
    
    # 生成文件包
    result = wizard.generate_package()
    
    # 最终检查提醒
    wizard.final_check_reminder()
    
    print(f"\n🎉 所有任务完成！输出目录: {args.output_dir}")


if __name__ == "__main__":
    main()

# 工作流详细文档

## 流程一：初次构建流 (Initial Build)

### 触发条件
```bash
cloud skill 期刊投稿检查 --guideline [URL] --dir ./
```

### 执行步骤

#### Step 1: 路由分类文件 + 作者信息收集

**1.1 文件扫描**
**组件**: Local File Router
**输入**: `--dir` 指定的本地目录
**输出**: `files_manifest.json`

**1.2 作者信息收集（核心 - 数据库中心制）**
**组件**: Author Database (author_db.py)
**数据库**: `~/.claude/author_database.json`

**处理逻辑**:
```python
# 1. 显示数据库中的已有作者
python3 scripts/author_db.py list

# 2. 用户提供作者名单
authors_input = "First Author, Second Author, Third Author, Corresponding Author"

# 3. 检查每位作者是否在库中
for author in authors_input.split(','):
    profile = get_author(author.strip())
    if profile:
        # 直接读取完整信息
        print(f"✅ {author}: 已找到")
    else:
        # 交互式询问新作者信息
        print(f"⚠️  {author}: 未找到，需要补充信息")
        new_profile = prompt_author_info(author)
        # 自动保存到数据库
        add_author(new_profile)

# 4. 确定通讯作者
corresponding = "Corresponding Author"

# 5. 从数据库构建本次投稿的 author_info 结构
author_info = build_author_info(
    author_names=[...],
    corresponding_name=corresponding,
    title="Paper Title"
)
```

**交互式作者信息收集示例：**

```
============================================================
👥 作者信息收集
============================================================

数据库中已有作者（共 11 位）：
  1. First Author - Department of X, Example University
  2. Second Author - Institute of Y
  3. Third Author - School of Z, Example University
  4. Corresponding Author - Example Research Center
  ...

请输入本次投稿的作者（按顺序，逗号分隔）：
> First Author, Second Author, Third Author, Corresponding Author

✅ 所有作者已找到！

请输入通讯作者姓名：
> Corresponding Author

✅ 通讯作者: Corresponding Author (corresponding.author@example.com)

是否将新作者 "New Author" 添加到数据库？(Y/n): Y
  邮箱: newauthor@example.com
  单位: Department of X, University of Y
✅ 已保存到作者数据库
```

---

#### Step 2: 云端解析指南并缓存 Schema
**组件**: Rule Extractor Agent
**输入**: `--guideline` 提供的 URL 或本地 PDF
**输出**: `./.submission_cache/{journal_abbrev}_schema.json`

**处理逻辑**:
1. 判断输入类型（URL / 本地文件）
2. 若是 URL，获取页面内容或 PDF
3. 调用云端 LLM 解析指南
4. 解析返回的 JSON，保存至本地缓存
5. 若缓存已存在同名期刊，自动覆盖

---

#### Step 3: 本地增量读取正文并执行三级质检
**组件**: Compliance Validator
**输入**: `files_manifest.json`, `{journal}_schema.json`, 本地论文文件
**输出**: `validation_report.json`

**3.1 断点提取正文段落**
```python
def extract_sections(docx_path):
    """根据锚点提取各章节"""
    doc = Document(docx_path)
    sections = {}
    current_section = None
    
    for para in doc.paragraphs:
        text = para.text.strip()
        # 检测章节标题
        if is_section_anchor(text):
            current_section = identify_section(text)
            sections[current_section] = []
        elif current_section:
            sections[current_section].append(text)
    
    return sections
```

**3.2 执行三级检查**

| 级别 | 检查项 | 示例 |
|------|--------|------|
| 🔴 Fatal | 字数超限 | word_count > schema.max_word_count |
| 🔴 Fatal | 缺通讯作者邮箱 | not author_db.get_author(corresponding).email |
| 🔴 Fatal | 缺利益冲突声明 | "conflict of interest" not in sections |
| 🟡 Warning | 双盲模式泄密 | affiliation/author name in blind mode |
| 🟡 Warning | 图表数量超限 | figure_count > schema.max_figures |
| 🔵 Hint | 图片分辨率不足 | dpi < schema.min_resolution_dpi |

**3.3 增量机制**
- 计算文件 Hash (MD5)
- 对比上次执行记录
- 仅对修改过的文件重新检查

---

#### Step 4: 触发交互补充必填项
**条件**: 存在 🔴 Fatal Error
**交互方式**: 终端 QA 弹框

**处理逻辑**:
```python
for error in fatal_errors:
    if error.type == "missing_corresponding_email":
        # 查询数据库
        corr_author = author_db.get_author(corresponding_name)
        if not corr_author or not corr_author.get('email'):
            answer = prompt_user(f"通讯作者 {corresponding_name} 缺少邮箱，请输入：")
            if answer:
                # 更新数据库
                author_db.add_author({
                    "name": corresponding_name,
                    "email": answer,
                    # ... 其他信息
                })
```

---

#### Step 5: 渲染引擎生成配套文件
**组件**: Document Render Engine (Submission Wizard 调用)
**输入**: 模板文件, 从 author_db 构建的结构化数据
**输出**: `./Submission_Ready/*.docx`

**渲染流程**:
1. **查询作者数据库**，获取完整作者信息
2. 加载对应期刊模板（若无则使用默认模板）
3. 将作者数据注入模板变量
4. 生成 Title Page
5. **生成 Cover Letter**（⚠️ **必须根据期刊指南要求定制**）
6. **生成 Author List**（作者信息汇总表，方便投稿系统录入）
7. 生成 Highlights（如需要）
8. 复制图表文件（重命名为期刊要求格式）
9. 生成 `validation_report.json`

**⚠️ Cover Letter 撰写原则：严禁套用固定模板！**

Cover Letter 必须根据期刊投稿指南的具体要求撰写，不同期刊要求差异很大：

| 期刊 | Cover Letter 特殊要求 |
|------|---------------------|
| **JMS** | 必须包含 4 个部分：Contribution to JMS、AI Use Compliance、Use of Previously Published Data、Reviewer Eligibility |
| **SMJ** | 需要解释研究的理论贡献和实践意义 |
| **AMJ** | 需要说明方法论的严谨性 |
| **OS** | 可能需要阐述对组织理论的独特贡献 |

**撰写流程：**
1. 从期刊 Schema 中提取 `cover_letter.required_sections`
2. 根据每个 required_section 的 description 撰写对应内容
3. 如期刊有指定格式（如 JMS 的 4 点要求），严格按照格式撰写
4. 如期刊无特殊要求，使用通用学术 Cover Letter 格式

**示例 - JMS Cover Letter 结构（来自期刊指南）：**
```
1. Contribution to JMS
   - 说明论文如何推进 JMS 的学术辩论
   - 引用 JMS 相关文献说明关联性
   - 解释为什么 JMS 是最佳发表平台

2. AI Use Compliance  
   - 确认符合 JMS AI 政策 (DOI: 10.1111/joms.13045)
   - 声明 AI 使用情况（使用标准 AI 声明模板）

3. Use of Previously Published Data
   - 如使用已发表数据，说明新贡献
   - 如未使用，明确声明

4. Reviewer Eligibility
   - 列出已审阅过本文的人员（不可作为审稿人）
   - 如无人审阅，明确声明
```

**重要：** 如果用户提供的期刊指南中有 Cover Letter 的具体要求，必须严格按照要求撰写，不可套用模板！

**与作者数据库的集成：**
```python
# 投稿向导内部调用
from scripts.author_db import build_author_info

# 动态组装 author_info
author_info = build_author_info(
    author_names=["First Author", "Second Author", "Third Author", "Corresponding Author"],
    corresponding_name="Corresponding Author",
    title="Example Manuscript Title",
    conflict_of_interest="The authors declare no competing interests."
)

# 直接使用组装好的数据生成文件
generate_title_page(author_info)
generate_cover_letter(author_info, journal_schema)
```

**输出目录结构（无 author_info.json）：**
```
./Submission_Ready/
├── Title_Page.docx          # 从数据库动态生成
├── Cover_Letter.docx        # 从数据库动态生成
├── Author_List.docx         # 作者信息汇总表（投稿系统录入用）
├── Highlights.docx (可选)
├── Figure_1.tiff
├── Table_1.docx
├── Manuscript.docx
└── validation_report.json
```

**注意：** 不再生成 `author_info_xxx.json` 文件

**Author List 用途：**
- **投稿系统录入参考**：包含所有作者的姓名、单位、邮箱、ORCID、是否通讯作者
- **核对工具**：在投稿系统中逐个录入作者时，对照此表填写
- **信息完整**：避免遗漏 ORCID、邮箱等细节

---

## 流程二：终检验证流 (Verification Loop)

### 触发条件
```bash
cloud skill 期刊投稿检查 --verify ./Submission_Ready
```

### 使用场景
用户在初次构建后，根据 Fatal Error 提示进行了修正，现在需要封箱前的最终核对。

### 执行步骤

#### Step 1: 跳过云端解析
直接读取 `./.submission_cache/` 下的本地 Schema 缓存，**不上传任何内容到云端**。

#### Step 2: 盘点目录下的物理文件清单完整度
**检查清单 (Inventory Check)**:

```python
INVENTORY_CHECKLIST = [
    {"file": "Title_Page.docx", "required": True},
    {"file": "Cover_Letter.docx", "required": True},
    {"file": "Highlights.docx", "required": "schema.requires_highlights"},
    {"file": "*.tiff", "required": "schema.figures_required", "count_match": "manifest.figure_count"},
    {"file": "Manuscript.docx", "required": True}
]
```

**注意：** 不需要检查 `author_info.json`

**输出**: `inventory_report.json`

**检查清单 (Inventory Check) 包含 Author List：**
```python
INVENTORY_CHECKLIST = [
    {"file": "Title_Page.docx", "required": True},
    {"file": "Cover_Letter.docx", "required": True},
    {"file": "Author_List.docx", "required": True},  # 作者信息汇总表
    {"file": "Highlights.docx", "required": "schema.requires_highlights"},
    {"file": "*.tiff", "required": "schema.figures_required", "count_match": "manifest.figure_count"},
    {"file": "Manuscript.docx", "required": True}
]
```

#### Step 3: 执行最后一次纯本地合规快检
- 仅执行轻量级检查（不再解析正文）
- 验证文件命名规范
- 验证文件格式合规性
- 验证文件数量匹配

#### Step 4: 终端打印 Final Checklist
若全部通过，输出：

```
✅ =========================================
✅  终检验证通过！
✅ =========================================

📦 文件清单:
   ✓ Title_Page.docx
   ✓ Cover_Letter.docx
   ✓ Author_List.docx          # 作者信息汇总表
   ✓ Highlights.docx
   ✓ Figure_1.tiff
   ✓ Figure_2.tiff
   ✓ Manuscript.docx

📋 合规状态:
   ✓ 字数: 5200/7000
   ✓ 图表: 2/8
   ✓ 分辨率: 300dpi ✓
   ✓ 必填项: 完整
   ✓ 作者信息: 已验证（来自数据库）

📝 Author List 核对:
   - 作者顺序: 4 人
   - 通讯作者: Corresponding Author
   - ORCID: 1 个已填写
   - 邮箱: 4 个完整

🎉 随时可向期刊系统提交！
```

---

## 断点续跑机制

### 状态文件
```json
{
  "last_run": "2026-04-09T13:41:00",
  "files_hash": {
    "main.docx": "a1b2c3d4...",
    "fig1.tiff": "e5f6g7h8..."
  },
  "completed_steps": ["file_router", "author_collection", "rule_extraction"],
  "pending_steps": ["compliance_check", "render"],
  "validation_results": {...},
  "authors": ["First Author", "Second Author", "Third Author", "Corresponding Author"],
  "corresponding": "Corresponding Author"
}
```

**注意：** 状态文件中记录作者名单，而非 author_info.json 路径

### 恢复逻辑
1. 读取状态文件
2. 重新计算文件 Hash
3. Hash 未变的文件跳过检查
4. **重新查询作者数据库**获取最新信息
5. 从断点步骤继续执行

---

## 作者数据库维护流程

### 定期更新作者信息
```bash
# 查看所有作者
python3 scripts/author_db.py list

# 更新作者信息（如换了单位）
python3 scripts/author_db.py add --json '{
  "name": "First Author",
  "email": "new.email@example.com",
  "affiliations": [
    "New Department, Example University, Country"
  ]
}'
# 同名作者会自动更新

# 删除作者
python3 scripts/author_db.py remove "Author Name"
```

### 备份作者数据库
```bash
# 数据库位置
~/.claude/author_database.json

# 建议定期备份
cp ~/.claude/author_database.json ~/backups/author_db_$(date +%Y%m%d).json
```

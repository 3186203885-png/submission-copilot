---
name: submission-copilot
description: |
  期刊投稿辅助系统 (Submission Copilot)。用于自动化检查论文投稿合规性、生成投稿附属文件（Title Page、Cover Letter 等）。
  在以下场景触发：
  1. 用户提及"投稿"、"期刊"、"manuscript"、"submission"、"cover letter"、"title page" 等关键词
  2. 需要检查论文格式是否符合期刊指南要求
  3. 需要生成投稿所需的附属文件（Cover Letter、Title Page、Highlight 等）
  4. 需要解析期刊 Guidelines 并提取投稿规则
  5. 本地论文文件夹需要合规性体检或终检验证
  6. 用户需要验证投稿文件完整性
---

# Submission Copilot - 期刊投稿辅助系统

> **隐私安全承诺**
> - 论文正文与作者信息**仅本地处理**，永不上云
> - 仅将公开的期刊指南 URL/PDF 传至云端解析
> - 所有处理完成后内存立即清空

## 核心设计理念：作者数据库中心制

**所有作者信息统一存储在本地数据库中**，不再为每次投稿创建单独的 author_info.json 文件。

### 作者数据库位置
```
~/.claude/author_database.json  (由 scripts/author_db.py 管理)
```

### 固定调用路径（Kimi 必遵）
**每次提取作者信息时，必须从仓库根目录调用脚本，禁止硬编码本机绝对路径：**
```
python scripts/author_db.py
```
- 作者姓名、单位、邮箱、ORCID 统一从此数据库读取
- 基金信息（`funding_statement`）若未来写入数据库，同样从此脚本提取
- 投稿时直接执行 `build-info` 动态组装，不再创建分散的 `author_info.json`

### 工作流程中的作者信息处理

```
用户提供的作者信息
       ↓
[查询] 是否已存在于 author_db.py 数据库？
       ↓
   是 → 直接读取完整信息
   否 → [交互] 询问详细信息 → [自动保存] 到数据库
       ↓
构建临时的 author_info 结构 → 生成投稿文件
```

**原则：**
- ✅ 作者信息**一次性录入**，永久复用
- ✅ 新作者自动**入库保存**
- ✅ 不再创建 `author_info_xxx.json` 分散文件
- ✅ 投稿时直接从数据库**动态组装** author_info

---

## 工作流程

当用户请求检查论文投稿时，按以下步骤执行：

### 步骤 1: 本地文件扫描与作者信息收集

**1.1 扫描文件**
```bash
python3 scripts/file_router.py --dir ./
```

**1.2 收集作者信息（核心步骤）**

**流程：**
```bash
# 1. 列出数据库中的已有作者
python3 scripts/author_db.py list

# 2. 用户提供作者名单后，检查每位作者是否在库中
# 3. 缺失的作者信息，交互式询问用户
# 4. 新作者自动添加到数据库
python3 scripts/author_db.py add --json '{"name": "...", "email": "...", "affiliations": [...]}'

# 5. 从数据库构建本次投稿的 author_info
python3 scripts/author_db.py build-info --authors "Author1,Author2,Author3" --corresponding "Author1" --title "..."
```

**交互式作者信息收集示例：**

```
============================================================
👥 作者信息收集
============================================================

当前数据库中有以下作者：
  1. First Author (Department of X, Example University)
  2. Second Author (Institute of Y)
  3. Third Author (School of Z, Example University)
  4. Corresponding Author (Example Research Center)

请输入本次投稿的作者（按顺序，逗号分隔）：
> First Author, Second Author, Third Author, Corresponding Author

请输入通讯作者：
> Corresponding Author

✅ 所有作者信息完整，已从数据库读取。

⚠️  未找到作者 "New Author"，需要补充信息：
  邮箱: newauthor@example.com
  单位 1: Department of X, University of Y
  是否添加更多单位？(y/N): n

✅ 已新增作者: New Author
```

---

### 步骤 2: 解析期刊指南（由 Kimi 完成）

**不要调用外部 API，直接由 Kimi 解析：**

1. 读取用户提供的期刊指南（URL 或本地 PDF）
2. 提取关键规则，输出为以下 JSON 格式：

```json
{
  "journal_name": "期刊全称",
  "journal_abbrev": "期刊缩写",
  "rules": {
    "manuscript": {
      "max_word_count": 7000,
      "max_figures": 8,
      "max_tables": 6,
      "min_keywords": 3,
      "max_keywords": 6
    },
    "figures": {
      "allowed_formats": ["TIFF", "JPEG", "EPS"],
      "min_resolution_dpi": 300
    },
    "title_page": {
      "required_fields": ["title", "authors", "affiliations", "corresponding_email"]
    },
    "cover_letter": {
      "required": true,
      "required_sections": [
        {
          "name": "contribution_to_journal",
          "description": "Explain how manuscript advances debates in this journal",
          "required": true
        },
        {
          "name": "ai_compliance", 
          "description": "Confirm compliance with journal's AI policy",
          "required": true
        },
        {
          "name": "previously_published_data",
          "description": "Explain if using previously published data",
          "required": false
        },
        {
          "name": "reviewer_eligibility",
          "description": "List individuals familiar with the paper who cannot be reviewers",
          "required": false
        }
      ],
      "editor_salutation": "Dear Editor,",
      "closing": "Sincerely,"
    }
  },
  "review_mode": "single_blind",
  "requires_coi": true,
  "requires_data_availability": false
}
```

3. 保存到本地缓存：
```bash
echo '{...}' | python3 scripts/rule_extractor.py --save
```

---

### 步骤 3: 信息补全与验证

**合并作者数据库信息与期刊要求：**

1. 从 author_db.py 数据库读取完整的作者信息
2. 对比期刊 Schema 的要求字段
3. **缺失字段交互式询问用户**：
   - 通讯作者邮箱（如数据库中未提供）
   - 利益冲突声明（如期刊要求但未提供）
   - 伦理声明（如涉及人体/动物研究）
   - 数据可用性声明（如期刊要求）

---

### 步骤 4: 合规检查

执行本地脚本进行检查：
```bash
python3 scripts/compliance_validator.py \
    --manuscript <path> \
    --schema <schema_path> \
    --manifest <manifest_path>
```

脚本会输出三级预警（Fatal/Warning/Hint）到 `validation_report.json`

---

### 步骤 5: 交互式生成投稿文件包

使用增强版投稿向导，从**作者数据库**动态组装信息：

```bash
python3 scripts/submission_wizard.py \
    --schema <schema_path> \
    --authors "First Author,Second Author,Third Author,Corresponding Author" \
    --corresponding "Corresponding Author" \
    --manifest <manifest_path> \
    --manuscript <manuscript_path> \
    --output-dir ./Submission_Ready
```

**向导内部工作流程：**

1. **🔍 查询作者数据库**
   ```python
   # 自动执行：
   for author in authors:
       profile = author_db.get_author(author)
       if not profile:
           # 交互式询问新作者信息
           # 自动保存到数据库
   ```

2. **📋 声明审查与收集**
   - 自动分析期刊指南中的声明要求
   - 检测是否需要：伦理声明、AI 使用声明、数据可用性声明等
   - 交互式询问用户

3. **📦 版本选择（匿名版/完整版）**
   - 自动识别期刊审稿模式
   - 生成匿名版和/或完整版

4. **⚠️ 最终检查提醒**

**注意：** 向导会**自动调用 author_db.py**，不需要手动创建 author_info.json 文件。

---

## 作者数据库使用指南

### 查看已有作者
```bash
python3 scripts/author_db.py list
```

### 添加新作者
```bash
# 方式 1: 交互式
python3 scripts/author_db.py add --json '{
  "name": "Author Name",
  "name_en": "English Name",
  "name_cn": "中文名",
  "email": "author@example.com",
  "orcid": "0000-0000-0000-0000",
  "affiliations": [
    "Department of X, University of Y, City, Country"
  ],
  "bio": "Author bio (50 words max)"
}'

# 方式 2: 批量导入 JSON 文件
python3 scripts/author_db.py add --file ./new_authors.json
```

### 查询作者信息
```bash
python3 scripts/author_db.py get "Author Name"
```

### 构建投稿用的 author_info（投稿向导内部自动调用）
```bash
python3 scripts/author_db.py build-info \
    --authors "Author1,Author2,Author3" \
    --corresponding "Author1" \
    --title "Paper Title" \
    --coi "The authors declare no competing interests."
```

---

## 与传统流程的对比

| 传统流程 | 新流程（数据库中心制） |
|----------|------------------------|
| 每次投稿创建 `author_info_xxx.json` | ✅ 作者信息统一存入数据库，永久复用 |
| 同一作者信息重复录入 | ✅ 自动识别已有作者，直接读取 |
| 多论文作者信息分散在各文件 | ✅ 单一数据库，便于管理和更新 |
| 需要手动管理多个 JSON 文件 | ✅ 投稿时动态组装，无临时文件残留 |

---

## 核心组件

| 组件 | 脚本路径 | 功能 |
|------|----------|------|
| **Author Database** | [scripts/author_db.py](scripts/author_db.py) | **作者信息库管理（核心）** |
| Local File Router | [scripts/file_router.py](scripts/file_router.py) | 自动分类本地文件 |
| Rule Extractor | [scripts/rule_extractor.py](scripts/rule_extractor.py) | 保存期刊 Schema |
| Compliance Validator | [scripts/compliance_validator.py](scripts/compliance_validator.py) | 三级合规检查 |
| **Submission Wizard** | [scripts/submission_wizard.py](scripts/submission_wizard.py) | **交互式投稿向导（推荐）** |
| Render Engine | [scripts/render_engine.py](scripts/render_engine.py) | 基础文件生成 |

---

## Title Page 与 Author List 生成规范

### 标准输出文件
每次生成投稿包时，必须同时产出以下两个作者信息文件：
- `Title_Page.docx` — 投稿系统要求的标题页
- `Author_List.docx` — 按作者顺序汇总的详细信息表，便于投稿系统录入

### Title_Page.docx 格式要求

1. **作者名字带单位上标**
   - 按 `author_db.py` 中 `affiliation` 字段的数字编号，渲染为 **Unicode 上标**或 Word 上标格式
   - 示例：`First Author¹, Second Author²³, Corresponding Author⁴*`

2. **通讯作者标识**
   - 通讯作者名字后加 `*`
   - 单独一行显示：`*Corresponding Author: {Name}`
   - 再单独一行显示：`E-mail: {email}`

3. **自动附加声明区域（底部）**
   默认必须包含以下板块（按此顺序）：
   - **ORCID**：列出所有有 ORCID 的作者链接
   - **Conflict of Interest**：默认 `The authors declare no competing interests.`
   - **Funding**：默认 `This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.`（若数据库或输入中提供了具体基金信息，则覆盖默认值）
   - **Data Availability**：默认 `Data sharing is not applicable to this article as no datasets were generated or analyzed during the current study.`
   - **Author Contributions**（如有提供）

4. **字体规范**
   - 标题：14pt，加粗，居中
   - 作者、单位、通讯信息、声明：12pt
   - 单位编号上标：10pt

### Author_List.docx 格式要求

**用途：** 方便在期刊投稿系统中逐个录入作者信息时对照使用。

**表格列（必须按此顺序）：**
| 列名 | 说明 |
|------|------|
| Order | 作者顺序（1, 2, 3...） |
| Full Name | 作者全名 |
| Affiliation | **完整单位文本**（根据 affiliation 编号从 `affiliations` 列表解析） |
| Email | 邮箱地址（从 `author_db.py` 数据库读取） |
| ORCID | ORCID 号码 |
| Corresponding | 是否通讯作者（Yes / No） |

**字体规范：**
- 标题：14pt，加粗，居中
- 表头：11pt，加粗
- 表格内容：11pt

---

## 三级预警处理规则

| 级别 | 图标 | 处理 | 说明 |
|------|------|------|------|
| 🔴 Fatal | F | 阻断流程 | 字数超限、缺通讯作者邮箱、缺利益冲突声明 |
| 🟡 Warning | W | 高亮提示 | 双盲模式泄密、图表分辨率不足 |
| 🔵 Hint | H | 仅打印 | 图片可优化、建议添加 ORCID |

详细规则定义见 [references/validation-rules.md](references/validation-rules.md)

---

## 输出目录结构

### 使用 Submission Wizard（推荐）

```
./Submission_Ready/
└── {期刊缩写}_{日期}/              # 例如：JMS_20250412/
    ├── Anonymous/                  # 匿名版（用于双盲审稿）
    │   ├── Title_Page.docx
    │   ├── Cover_Letter.docx
    │   ├── Author_List.docx        # 作者信息汇总表（投稿系统录入用）
    │   └── Manuscript_Anonymous.docx
    ├── Full_Info/                  # 完整版（用于发表）
    │   ├── Title_Page.docx
    │   ├── Cover_Letter.docx
    │   ├── Author_List.docx        # 作者信息汇总表（投稿系统录入用）
    │   └── Manuscript.docx
    └── generation_summary.json     # 生成摘要记录
```

#### Author List 说明

**用途：** 方便在期刊投稿系统中录入作者信息

**包含字段：**
| 字段 | 说明 |
|------|------|
| Order | 作者顺序（1, 2, 3...） |
| Full Name | 作者全名（投稿系统填写用） |
| Affiliation | 完整单位信息 |
| Email | 邮箱地址 |
| ORCID | ORCID 号码（如有） |
| Corresponding | 是否通讯作者 |

**使用场景：**
- 投稿系统要求逐个录入作者信息时，对照此表填写
- 核对作者顺序和单位信息是否准确
- 快速复制邮箱和 ORCID 到投稿系统

### 缓存目录

```
.submission_cache/           # 本地缓存
├── {journal}_schema.json    # 期刊规则
└── generation_summary.json  # 生成记录

~/.claude/author_database.json   # 作者数据库（核心）
```

**注意：** 不再生成 `author_info_xxx.json` 临时文件

---

## 依赖

### Python 依赖
```bash
pip install python-docx docxtpl Pillow
```

### Node.js 模板依赖（可选）
如果需要使用 Node.js 版本的模板生成器：
```bash
npm install -g docx
```

**配置验证**: 所有 Node.js 模板都内置了配置验证功能。当必填信息缺失时，脚本会：
- ❌ 显示缺失的字段列表
- 💡 提供 config.json 示例
- 🛑 退出程序而不生成不完整的文档

**注意：不需要 requests 或其他网络库，Kimi 直接处理网络请求和解析**

---

## 使用示例

### 场景 1：完整投稿流程（推荐）

```bash
# 用户提供：main.docx, 期刊指南 PDF

# Step 1: 扫描文件
python3 scripts/file_router.py --dir ./

# Step 2: 查看作者库，确认作者信息
python3 scripts/author_db.py list

# Step 3: Kimi 解析期刊指南，生成 schema

# Step 4: 运行交互式投稿向导（自动处理作者信息）
python3 scripts/submission_wizard.py \
    --schema .submission_cache/jms_schema.json \
    --authors "First Author,Second Author,Third Author,Corresponding Author" \
    --corresponding "Corresponding Author" \
    --manifest files_manifest.json \
    --manuscript main.docx \
    --output-dir ./Submission_Ready

# 向导会自动：
# 1. 查询 author_db.py 获取完整作者信息
# 2. 发现缺失信息时交互式询问
# 3. 新作者自动添加到数据库
# 4. 生成所有投稿文件
```

### 场景 2：添加新作者到数据库

```bash
# 单独维护作者库
python3 scripts/author_db.py add --json '{
  "name": "New Researcher",
  "name_cn": "新研究者",
  "email": "researcher@university.edu",
  "orcid": "0000-0000-0000-0000",
  "affiliations": [
    "Department of Management, Business School, University Name, City, Country"
  ],
  "bio": "New Researcher is a professor of management at..."
}'

# 确认已添加
python3 scripts/author_db.py list
```

---

## Cover Letter 撰写指南

### ⚠️ 核心原则：根据期刊要求定制，严禁套用模板

Cover Letter 是投稿中极其重要的文件，**不同期刊的要求差异很大**。必须根据期刊投稿指南中的具体要求撰写，不可使用固定模板。

### 期刊 Cover Letter 要求对比

| 期刊 | Cover Letter 要求 | 特殊说明 |
|------|------------------|----------|
| **JMS** | 必须包含 4 个部分 | Contribution to JMS, AI Compliance, Previously Published Data, Reviewer Eligibility |
| **SMJ** | 强调理论贡献 | 需要说明对战略管理理论的贡献 |
| **AMJ** | 强调方法论 | 需要说明研究方法的严谨性 |
| **AMR** | 强调理论创新 | 需要阐述理论构建的独特性 |
| **ASQ** | 强调组织意义 | 需要说明对组织研究的深远影响 |

### 撰写流程

1. **解析期刊指南**
   - 提取 Cover Letter 的具体要求
   - 识别 `cover_letter.required_sections`
   - 注意字数限制（如有）

2. **结构化撰写**
   ```
   Cover Letter
   ├── 开头：投稿声明（期刊名称、论文标题、文章类型）
   ├── 正文：按期刊要求的结构撰写
   │   ├── [期刊要求的第1部分]
   │   ├── [期刊要求的第2部分]
   │   └── ...
   └── 结尾：原创性声明 + 签名
   ```

3. **定制化内容**
   - 引用目标期刊的相关文献
   - 说明与期刊 scope 的契合度
   - 针对期刊特色调整语言风格

### JMS Cover Letter 示例（来自投稿指南）

**JMS 要求必须包含以下 4 个部分：**

```
Dear Editor,

We are pleased to submit our manuscript entitled "[Title]" for consideration 
for publication in the Journal of Management Studies as a Research Article.

1. Contribution to JMS
   
   This manuscript advances the ongoing debate in JMS about [topic]. Our work 
   directly builds upon recent JMS scholarship examining [specific area].
   
   Specifically, we extend the theoretical framework proposed by [Author] (Year) 
   by [contribution]. While prior JMS contributions have examined [existing work], 
   our paper addresses [gap].
   
   Our contribution enriches JMS's mission to advance conceptual knowledge 
   that addresses practice in management. [Explain fit with JMS scope].

2. AI Use Compliance
   
   We confirm that our manuscript complies with JMS's policy on the use of AI 
   in research (DOI: 10.1111/joms.13045). 
   
   During the preparation of this work, the authors used Claude Opus 4.6 solely 
   for the purpose of language polishing and copyediting. After using this tool, 
   the authors reviewed and revised the content as needed and take full 
   responsibility for the final content of the manuscript.

3. Use of Previously Published Data
   
   This paper does not use any previously published data. It is a theoretical 
   manuscript that synthesizes and builds upon existing literature.
   
   [OR if using previous data]
   
   This paper uses data previously published in [Citation]. The current work 
   offers new contribution by [explain novel contribution].

4. Reviewer Eligibility
   
   To the best of our knowledge, no individuals other than the authors have 
   reviewed this manuscript in its current form. The paper has not been presented 
   at conferences or circulated for feedback prior to this submission.
   
   [OR list individuals who cannot be reviewers]

This manuscript is original, has not been published previously, and is not 
under consideration elsewhere. All authors have approved the manuscript and 
agree with its submission to the Journal of Management Studies.

We appreciate your consideration of our work and look forward to your response.

Sincerely,

[Corresponding Author], Ph.D.
Corresponding Author
[Affiliation]
Email: [email]
```

### 通用 Cover Letter 结构（无特殊要求时）

如果期刊投稿指南中没有 Cover Letter 的具体要求：

```
Dear Editor,

We are pleased to submit our manuscript entitled "[Title]" for consideration 
for publication in [Journal Name].

[研究背景和重要性，2-3句话]

[主要发现和贡献，3-4句话]

[与期刊的契合度说明：为什么适合该期刊]

This manuscript is original, has not been published previously, and is not 
under consideration elsewhere. All authors have approved the manuscript and 
agree with its submission to [Journal Name].

We appreciate your consideration of our work and look forward to your response.

Sincerely,

[通讯作者姓名]
[Title]
[Affiliation]
[Email]
```

### 撰写检查清单

- [ ] **已查看**期刊投稿指南中的 Cover Letter 要求
- [ ] **已提取**具体要求（结构、字数、必含内容）
- [ ] **已按**要求调整 Cover Letter 结构
- [ ] **已引用**目标期刊的相关文献（如要求）
- [ ] **已说明**与期刊 scope 的契合度
- [ ] **已包含**所有要求的声明（AI、利益冲突等）

---

## 声明配置指南

### Schema 中的声明字段

```json
{
  "journal_name": "Journal Name",
  "journal_abbrev": "JN",
  "review_mode": "double_blind",
  "rules": {
    "manuscript": {
      "requires_ethics": true,
      "requires_ai_declaration": true,
      "requires_code_availability": false
    }
  },
  "requires_coi": true,
  "requires_data_availability": true
}
```

### 声明字段说明

| 字段 | 类型 | 说明 | 交互提示 |
|------|------|------|----------|
| `requires_ethics` | boolean | 伦理声明 | 询问伦理审批信息 |
| `requires_ai_declaration` | boolean | AI 使用声明 | 询问是否使用 AI 工具 |
| `requires_data_availability` | boolean | 数据可用性 | 询问数据获取方式 |

### 标准 AI 使用声明模板

**存储位置：** `assets/ai_declaration_template.txt`

**标准文本（用于语言润色/校对场景）：**
```
During the preparation of this work, the authors used Claude Opus 4.6 solely for the purpose of language polishing and copyediting. After using this tool, the authors reviewed and revised the content as needed and take full responsibility for the final content of the manuscript.
```

**使用规则：**
- ✅ 当 AI 仅用于语言润色和校对时，**直接使用此标准文本，不做修改**
- 📝 如使用了其他 AI 工具（如 ChatGPT、Grammarly 等），需列出所有工具
- 🔬 如 AI 用于数据分析、图表生成等其他用途，需补充说明使用范围
- ✋ **禁止修改标准文本的措辞**，除非使用场景发生变化

**记忆指令：** 以后任何投稿文件中需要写 AI 使用声明时，默认使用上述标准文本。
| `requires_coi` | boolean | 利益冲突 | 询问利益冲突声明 |

---

## 最终检查清单

完成文件生成后，系统会显示完整的提交前检查清单：

### 📄 参考文献检查
- [ ] 所有引用文献完整
- [ ] 文中引用与参考文献列表对应
- [ ] 格式符合期刊要求

### 🖼️ 图表质量检查
- [ ] 图片分辨率 ≥ 300 DPI
- [ ] 图表编号连续且正确引用

### 🔒 匿名性检查（双盲审稿）
- [ ] 删除页眉页脚中的作者信息
- [ ] 删除致谢中的个人感谢
- [ ] 检查参考文献自引暴露身份

### 📋 声明完整性检查
- [ ] 利益冲突声明
- [ ] 资助声明
- [ ] 伦理声明（如适用）
- [ ] AI 使用声明（如适用）

---

## 迁移指南（从旧版本）

如果您之前有多个 `author_info_xxx.json` 文件：

```bash
# 将现有作者信息导入数据库
python3 scripts/author_db.py add --file ./author_info_old.json

# 删除旧的分散文件
rm author_info_*.json

# 以后直接使用数据库
python3 scripts/author_db.py list
```

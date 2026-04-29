# 架构设计文档

## 双核混合引擎 (Hybrid Architecture)

系统采用"云端重脑力 + 本地强执行"的确定性混合架构，彻底告别纯大模型容易引发的幻觉与 Token 超载。

### 设计原则

1. **云端只做解析**：仅用于解析非结构化的期刊 Guidelines
2. **本地执行验证**：所有合规检查、文件生成本地完成
3. **规则缓存复用**：解析后的结构化规则本地持久化

---

## 1. Local File Router (本地文件路由器)

### 技术栈
- 纯 Python 脚本
- 正则匹配 + 特征字符识别

### 核心功能
毫秒级本地扫盘，自动为文件打标分类：

| 文件类型 | 识别特征 | 扩展名 |
|----------|----------|--------|
| Manuscript | 前 500 字含 "Abstract", "Introduction" | .docx, .tex |
| Figures | 文件名含 "fig", "figure", "图" | .tiff, .jpg, .png, .eps |
| Tables | 文件名含 "tab", "table", "表" | .docx, .xlsx, .csv |
| Author_Info | 文件名含 "author", "info", "affiliation" | .docx, .json, .yaml |
| Supplementary | 文件名含 "supp", "supplementary", "附录" | 任意 |

### 输出格式
```json
{
  "manuscript": {"path": "./main.docx", "word_count": 5200},
  "figures": [
    {"path": "./fig1.tiff", "format": "TIFF", "resolution": "300dpi"},
    {"path": "./fig2.jpg", "format": "JPEG", "resolution": "150dpi"}
  ],
  "tables": [{"path": "./table1.docx", "count": 3}],
  "author_info": {"path": "./authors.docx", "detected": true}
}
```

---

## 2. Rule Extractor Agent (规则提取智能体)

### 技术栈
- 云端 LLM (支持结构化输出 / JSON Schema)

### 核心功能
解析复杂、非结构化的期刊 Guidelines，输出具有绝对约束力的 JSON Schema 规则集。

### 输入
- 期刊指南 URL 或 PDF

### 输出 (JSON Schema)
```json
{
  "journal_name": "Nature",
  "journal_abbrev": "Nat",
  "rules": {
    "manuscript": {
      "max_word_count": 7000,
      "max_figures": 8,
      "format": {"abstract": "structured", "references": "numbered"}
    },
    "figures": {
      "allowed_formats": ["TIFF", "JPEG", "EPS"],
      "min_resolution_dpi": 300,
      "color_mode": "CMYK"
    },
    "title_page": {
      "required_fields": ["title", "authors", "affiliations", "corresponding_email"],
      "max_title_length": 150
    },
    "cover_letter": {
      "required_elements": ["editor_name", "submission_statement", "conflict_of_interest"],
      "max_length": 1000
    }
  }
}
```

### 缓存机制
- 缓存路径：`./.submission_cache/{journal_abbrev}_schema.json`
- 同名期刊再次解析时自动覆盖
- Schema 极小体积，支持秒级调用

---

## 3. Compliance Validator (合规审查核心)

### 技术栈
- Python 预处理脚本
- 本地验证逻辑
- 轻量级 LLM (仅用于文本理解，不上传完整论文)

### 断点提取技术
通过精准识别标题锚点，掐头去尾提取正文段落：

```python
ANCHORS = {
    "abstract": ["Abstract", "摘要"],
    "introduction": ["Introduction", "引言", "背景"],
    "methods": ["Methods", "Materials and Methods", "方法"],
    "results": ["Results", "结果"],
    "discussion": ["Discussion", "讨论"],
    "references": ["References", "参考文献", "Bibliography"],
    "acknowledgements": ["Acknowledgements", "致谢"]
}
```

### 增量与断点机制
- 记录本地文件 Hash 值
- 支持中断后继续
- 仅对修改过的文件进行"增量体检"

### 图表专项核对
- 自动校验图表数量 vs Schema 要求
- 校验格式合规性（TIFF/JPG/EPS）
- 分辨率检测（Pillow 读取 DPI 元数据）

---

## 4. Document Render Engine (文档渲染引擎)

### 技术栈
- Python 模板渲染库
- docxtpl (基于 Jinja2 的 docx 模板)

### 核心功能
将结构化的合规数据精准注入本地 .docx 模板，瞬间生成格式完美的投稿文件。

### 支持模板
| 模板 | 用途 | 路径 |
|------|------|------|
| Title Page | 标题页，含作者信息 | [assets/title_page_template.docx](assets/title_page_template.docx) |
| Cover Letter | 投稿信 | [assets/cover_letter_template.docx](assets/cover_letter_template.docx) |
| Highlights | 要点摘要 | [assets/highlights_template.docx](assets/highlights_template.docx) |

### 模板变量示例 (Title Page)
```jinja2
{{ title }}

{% for author in authors %}
{{ author.name }}{% if author.is_corresponding %}*{% endif %}
{% endfor %}

{% for aff in affiliations %}
{{ aff.number }}. {{ aff.institution }}
{% endfor %}

*Corresponding author: {{ corresponding_email }}
```

### 自定义模板库
用户可导入历史成功投中的自定义模板：
- 放置于 `./templates/` 目录
- 系统优先匹配期刊名称的模板

---

## 数据流向图

```
┌─────────────────────────────────────────────────────────────┐
│                      User Workspace                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ Manuscript  │  │  Figures    │  │  Journal Guidelines │  │
│  │  (local)    │  │  (local)    │  │  (URL/PDF)          │  │
│  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘  │
└─────────┼────────────────┼────────────────────┼─────────────┘
          │                │                    │
          ▼                ▼                    ▼
┌─────────────────────────────────────────────────────────────┐
│                    Local Execution                           │
│  ┌─────────────────┐  ┌─────────────────────────────────┐   │
│  │ File Router     │  │ Rule Extractor (Cloud LLM)      │   │
│  │ - Categorize    │  │ - Parse Guidelines              │   │
│  │ - Extract meta  │  │ - Output JSON Schema            │   │
│  └────────┬────────┘  └──────────────┬────────────────────┘   │
│           │                          │                        │
│           ▼                          ▼                        │
│  ┌──────────────────────────────────────────────────────┐   │
│  │          Compliance Validator (Local)                 │   │
│  │  - Validate against Schema                            │   │
│  │  - Three-level warning system                         │   │
│  └─────────────────────┬────────────────────────────────┘   │
│                        │                                      │
│                        ▼                                      │
│  ┌──────────────────────────────────────────────────────┐   │
│  │          Document Render Engine (Local)               │   │
│  │  - Generate Title Page                                │   │
│  │  - Generate Cover Letter                              │   │
│  │  - Generate Highlights                                │   │
│  └─────────────────────┬────────────────────────────────┘   │
└────────────────────────┼────────────────────────────────────┘
                         │
                         ▼
         ┌───────────────────────────────┐
         │     ./Submission_Ready/       │
         │  - Title_Page.docx            │
         │  - Cover_Letter.docx          │
         │  - validation_report.json     │
         └───────────────────────────────┘
```

---

## 安全与隐私设计

| 数据类型 | 处理方式 | 去向 |
|----------|----------|------|
| 论文正文 | 本地读取、本地分析 | 永不上云 |
| 作者信息 | 本地读取、本地渲染 | 永不上云 |
| 图表文件 | 本地读取元数据 | 永不上云 |
| 期刊指南 | 上传至云端 LLM | 仅解析，不存储 |
| JSON Schema | 本地缓存 | 本地文件 |
| 生成文件 | 本地写入 | 本地目录 |

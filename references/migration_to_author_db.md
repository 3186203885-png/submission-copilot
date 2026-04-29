# 迁移指南：切换到作者数据库中心制

## 概述

Submission Copilot 已从传统的 "每投稿一个 author_info.json" 模式，迁移到 **作者数据库中心制**。

## 主要变化

### ❌ 不再使用的做法
- 为每次投稿创建 `author_info_xxx.json` 文件
- 同一作者信息分散在多个 JSON 文件中
- 手动管理多个作者信息文件

### ✅ 新的做法
- 所有作者信息统一存储在 `~/.claude/author_database.json`
- 投稿时从数据库**动态组装** author_info
- 新作者自动添加到数据库，永久复用

## 快速迁移步骤

### 1. 将现有作者信息导入数据库

如果您之前有 `author_info.json` 文件：

```bash
# 提取作者信息并导入数据库
cd submission-copilot

python3 scripts/author_db.py add --json '{
  "name": "First Author",
  "name_cn": "示例作者一",
  "email": "author1@example.com",
  "orcid": "0000-0000-0000-0001",
  "affiliations": [
    "Department of X, Example University, City, Country"
  ]
}'

python3 scripts/author_db.py add --json '{
  "name": "Second Author",
  "name_cn": "示例作者二",
  "email": "author2@example.com",
  "affiliations": [
    "Institute of Y, Example University, City, Country"
  ]
}'

# 更多作者...
```

### 2. 删除旧的分散文件

```bash
# 删除所有临时的 author_info 文件
rm author_info_*.json
rm author_info.json
```

### 3. 验证数据库

```bash
python3 scripts/author_db.py list
```

## 新的投稿流程

### 场景 1：已有作者在数据库中

```bash
# 1. 查看已有作者
python3 scripts/author_db.py list

# 2. 运行投稿向导（自动查询数据库）
python3 scripts/submission_wizard.py \
    --schema .submission_cache/jms_schema.json \
    --authors "First Author,Second Author,Third Author,Corresponding Author" \
    --corresponding "Corresponding Author" \
    --manuscript main.docx \
    --output-dir ./Submission_Ready
```

**向导会自动：**
1. 查询 `author_db.py` 获取完整作者信息
2. 组装 author_info 结构
3. 生成所有投稿文件

### 场景 2：有新作者

```bash
# 运行投稿向导
python3 scripts/submission_wizard.py \
    --schema .submission_cache/jms_schema.json \
    --authors "First Author,New Author" \
    --corresponding "First Author" \
    --manuscript main.docx

# 交互提示：
# ⚠️  未找到作者 "New Author"，需要补充信息：
#   邮箱: newauthor@example.com
#   单位: Department of X, University of Y
# ✅ 已新增作者: New Author
# ✅ 已生成投稿文件
```

**新作者会自动添加到数据库！**

## 数据库管理命令

### 查看所有作者
```bash
python3 scripts/author_db.py list
```

### 添加/更新作者
```bash
python3 scripts/author_db.py add --json '{
  "name": "Author Name",
  "email": "author@example.com",
  "affiliations": ["Department, University, Country"]
}'
```

### 查询作者信息
```bash
python3 scripts/author_db.py get "Author Name"
```

### 构建投稿用的 author_info
```bash
python3 scripts/author_db.py build-info \
    --authors "Author1,Author2,Author3" \
    --corresponding "Author1" \
    --title "Paper Title"
```

## 文件结构对比

### 旧结构
```
submission-copilot/
├── author_info.json                    # 临时文件（删除）
├── author_info_example_project.json    # 临时文件（删除）
├── author_info_ppr.json                # 临时文件（删除）
└── scripts/
    └── author_db.py                    # 未充分使用
```

### 新结构
```
submission-copilot/
└── scripts/
    └── author_db.py                    # 核心组件 ✅

~/.claude/
└── author_database.json                # 统一数据库 ✅
```

## 好处

| 方面 | 旧方式 | 新方式 |
|------|--------|--------|
| **信息复用** | 每次重复录入 | 一次录入，永久复用 |
| **一致性** | 同一作者信息可能不一致 | 数据库中单一来源 |
| **维护成本** | 需要管理多个 JSON 文件 | 只需维护一个数据库 |
| **查找效率** | 需要翻找多个文件 | 统一查询接口 |
| **信息完整性** | 可能遗漏字段 | 统一字段规范 |

## 常见问题

### Q: 如何更新作者的单位信息？
```bash
python3 scripts/author_db.py add --json '{
  "name": "First Author",
  "affiliations": ["New Department, New University, Country"]
}'
# 同名作者会自动更新
```

### Q: 作者数据库在哪里？
```
~/.claude/author_database.json
```

### Q: 如何备份数据库？
```bash
cp ~/.claude/author_database.json ~/backups/author_db_$(date +%Y%m%d).json
```

### Q: 投稿时还需要准备 author_info.json 吗？
**不需要！** 直接提供作者名字列表，向导会自动查询数据库。

---

**迁移完成！** 现在所有作者信息都统一管理，投稿流程更加简洁高效。

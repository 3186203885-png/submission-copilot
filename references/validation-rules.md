# 三级预警系统规则详解

## 概述

系统采用极其克制的异常拦截机制（Schema Validation），分为三个等级：

| 等级 | 图标 | 英文 | 处理方式 |
|------|------|------|----------|
| 静默放行 | - | Optional | 跳过，不提示 |
| 🔴 致命错误 | F | Fatal | 阻断流程，强制补充 |
| 🟡 警告 | W | Warning | 高亮提示，需确认 |
| 🔵 提示 | H | Hint | 仅打印输出，不阻断 |

---

## 规则定义

### 🔴 Fatal Errors (致命错误)

违反期刊硬性规定，若不修正必将被退回。

#### F001: 字数超限
```yaml
rule_id: F001
name: Manuscript_Word_Count_Exceeded
description: 正文（不含参考文献）字数超过期刊限制
check: word_count > schema.manuscript.max_word_count
severity: fatal
action: block
message: "字数超限: {word_count}/{max_word_count}"
```

#### F002: 缺少通讯作者邮箱
```yaml
rule_id: F002
name: Missing_Corresponding_Email
description: 未检测到通讯作者邮箱
check: not author_info.corresponding_email
severity: fatal
action: block
message: "缺少通讯作者邮箱，投稿无法联系"
interactive: true  # 支持终端弹框补充
```

#### F003: 缺少利益冲突声明
```yaml
rule_id: F003
name: Missing_Conflict_of_Interest
description: 未检测到利益冲突声明
check: "conflict of interest" not in sections.mandatory
check_alt: schema.requires_coi AND not has_coi_section
severity: fatal
action: block
message: "期刊要求利益冲突声明，请在文中添加"
interactive: true
```

#### F004: 缺少数据可用性声明
```yaml
rule_id: F004
name: Missing_Data_Availability
description: 未检测到数据可用性声明
check: schema.requires_data_availability AND not has_data_availability_section
severity: fatal
action: block
message: "期刊要求数据可用性声明"
interactive: true
```

#### F005: 图表数量超限
```yaml
rule_id: F005
name: Figure_Count_Exceeded
description: 图表数量超过期刊限制
check: figure_count > schema.figures.max_count
severity: fatal
action: block
message: "图表数量超限: {figure_count}/{max_count}"
```

#### F006: 缺少摘要
```yaml
rule_id: F006
name: Missing_Abstract
description: 未检测到摘要部分
check: not sections.abstract
severity: fatal
action: block
message: "缺少摘要 (Abstract)，请补充"
```

#### F007: 缺少关键词
```yaml
rule_id: F007
name: Missing_Keywords
description: 未检测到关键词
check: not sections.keywords OR len(keywords) < schema.min_keywords
severity: fatal
action: block
message: "缺少关键词或数量不足（至少 {min_keywords} 个）"
interactive: true
```

---

### 🟡 Warnings (警告)

结构可能导致退回，或需要用户二次确认。

#### W001: 双盲模式泄密风险
```yaml
rule_id: W001
name: Blind_Review_Author_Leak
description: 双盲评审模式下，正文可能包含作者身份信息
check: schema.review_mode == "double_blind" AND (
  contains_author_names(manuscript) OR 
  contains_affiliations(manuscript)
)
severity: warning
action: highlight
message: "⚠️ 双盲评审: 正文疑似包含作者单位/姓名，请确认已删除"
suggestion: "检查页眉、页脚、致谢、作者单位描述等处"
```

#### W002: 参考文献数量异常
```yaml
rule_id: W002
name: Reference_Count_Anomaly
description: 参考文献数量超出合理范围
check: reference_count < schema.min_references OR reference_count > schema.max_references
severity: warning
action: highlight
message: "参考文献数量异常: {ref_count}（建议范围: {min}-{max}）"
```

#### W003: 图片分辨率不足
```yaml
rule_id: W003
name: Low_Resolution_Image
description: 图片分辨率低于推荐值
check: any(img.dpi < schema.figures.recommended_dpi for img in figures)
severity: warning
action: highlight
message: "部分图片分辨率不足（{dpi}dpi，推荐 {recommended}dpi）"
suggestion: "请使用高分辨率图源重新导出"
```

#### W004: 图片格式非最优
```yaml
rule_id: W004
name: Suboptimal_Image_Format
description: 图片格式不是期刊首选格式
check: any(img.format not in schema.figures.preferred_formats for img in figures)
severity: warning
action: highlight
message: "建议使用期刊首选格式: {preferred_formats}"
```

#### W005: 标题长度接近上限
```yaml
rule_id: W005
name: Title_Length_Near_Limit
description: 标题长度接近或略超推荐上限
check: len(title) > schema.title_page.recommended_title_length * 0.9
severity: warning
action: highlight
message: "标题较长（{len}/{max}），建议精简"
```

#### W006: 缺少伦理声明
```yaml
rule_id: W006
name: Missing_Ethics_Statement
description: 涉及人体/动物研究的论文缺少伦理声明
check: (
  contains_keywords(manuscript, ["patient", "human", "animal", "clinical"]) 
  AND not has_ethics_statement
)
severity: warning
action: highlight
message: "本文涉及人体/动物研究，建议添加伦理声明"
```

---

### 🔵 Hints (提示)

格式微调或非强制性建议。

#### H001: 图片可优化清晰度
```yaml
rule_id: H001
name: Image_Clarity_Optimization
description: 图片可以通过调整提升清晰度
check: any(img.file_size < 100KB for img in figures)
severity: hint
action: print_only
message: "💡 提示: 部分图片文件较小，可检查是否清晰"
```

#### H002: 参考文献格式微调
```yaml
rule_id: H002
name: Reference_Format_Suggestion
description: 建议检查参考文献格式一致性
check: has_mixed_citation_styles(references)
severity: hint
action: print_only
message: "💡 提示: 检测到参考文献格式可能不统一，建议统一检查"
```

#### H003: 语言润色建议
```yaml
rule_id: H003
name: Language_Polish_Suggestion
description: 检测到非母语表达痕迹
check: detect_non_native_phrases(abstract)  # 简单启发式
severity: hint
action: print_only
message: "💡 提示: 摘要部分可考虑语言润色"
```

#### H004: ORCID 建议添加
```yaml
rule_id: H004
name: ORCID_Suggestion
description: 建议作者添加 ORCID
check: not all(author.get("orcid") for author in authors)
severity: hint
action: print_only
message: "💡 提示: 建议为所有作者添加 ORCID 以提升学术可见性"
```

#### H005: 开放获取选项
```yaml
rule_id: H005
name: Open_Access_Option
description: 期刊支持开放获取
condition: schema.supports_open_access
severity: hint
action: print_only
message: "💡 提示: 本期刊支持开放获取 (Open Access)，可提升论文可见度"
```

---

## 规则配置文件示例

```json
{
  "validation_rules": {
    "fatal": [
      {"id": "F001", "check": "word_count_exceeded"},
      {"id": "F002", "check": "missing_corresponding_email", "interactive": true},
      {"id": "F003", "check": "missing_coi", "interactive": true},
      {"id": "F004", "check": "missing_data_availability", "interactive": true},
      {"id": "F005", "check": "figure_count_exceeded"},
      {"id": "F006", "check": "missing_abstract"},
      {"id": "F007", "check": "missing_keywords", "interactive": true}
    ],
    "warning": [
      {"id": "W001", "check": "blind_review_leak"},
      {"id": "W002", "check": "reference_count_anomaly"},
      {"id": "W003", "check": "low_resolution_image"},
      {"id": "W004", "check": "suboptimal_image_format"},
      {"id": "W005", "check": "title_length_near_limit"},
      {"id": "W006", "check": "missing_ethics_statement"}
    ],
    "hint": [
      {"id": "H001", "check": "image_clarity_optimization"},
      {"id": "H002", "check": "reference_format_suggestion"},
      {"id": "H003", "check": "language_polish_suggestion"},
      {"id": "H004", "check": "orcid_suggestion"},
      {"id": "H005", "check": "open_access_option"}
    ]
  }
}
```

---

## 终端输出格式

### Fatal Error 输出示例
```
🔴 =========================================
🔴  致命错误：流程已暂停
🔴 =========================================

发现以下必须修正的问题：

1. [F002] 缺少通讯作者邮箱
   └─ 期刊要求提供通讯作者联系方式用于审稿沟通
   
   请输入通讯作者邮箱 (或输入 'skip' 跳过):
   > 

2. [F003] 缺少利益冲突声明
   └─ 期刊要求披露潜在利益冲突
   
   请输入利益冲突声明内容 (无则输入 'none'):
   > 

修正完成后，请重新运行验证流程。
```

### Warning 输出示例
```
🟡 =========================================
🟡  警告：请确认以下问题
🟡 =========================================

1. [W001] 双盲评审泄密风险
   └─ 正文第 3 页发现疑似作者单位信息
   └─ 建议检查: "本研究由 XX 大学医学院完成"
   
   是否确认已删除所有作者身份信息？ [y/N]
   > 

2. [W003] 图片分辨率不足
   └─ Figure_2.jpg: 150dpi (推荐 300dpi)
   
   是否继续提交？ [y/N]
   > 
```

### Hint 输出示例
```
🔵 优化提示 (不阻断流程):

💡 [H001] Figure_3.tiff 文件较小 (85KB)，建议检查清晰度
💡 [H004] 建议为所有作者添加 ORCID
💡 [H005] 本期刊支持开放获取 (Open Access)
```

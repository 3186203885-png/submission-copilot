const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType,
  ExternalHyperlink
} = require("docx");

// ============================================================
// CONFIGURATION — Edit this object or load from config.json
// ============================================================
let CONFIG = {
  date: "Sept 17th, 2025",
  salutation: "Dear Editor,",
  manuscript_title: "Example Manuscript Title",
  journal_name: "Target Journal Name",
  authors: "First Author, Second Author, Corresponding Author",
  // Body paragraphs — each string becomes a paragraph separated by line breaks
  body_paragraphs: [
    'We are submitting our manuscript entitled "{{TITLE}}" for consideration for publication in {{JOURNAL}}. The paper was coauthored by {{AUTHORS}}. We confirm that this manuscript has not been published elsewhere and is not under consideration by another journal.',
    "This paragraph should summarize the research problem and why it matters to the target journal's audience.",
    "This paragraph should summarize the main findings or theoretical contribution without including private author information.",
    "In summary, we believe that our manuscript will be of interest to the readers of {{JOURNAL}} and aligns well with the journal\u2019s aims and scope.",
  ],
  approval_statement:
    "All authors have approved the manuscript and agree with its submission to {{JOURNAL}}. We have no conflicts of interest to disclose.",
  closing: "Thank you for your consideration. I look forward to hearing from you.",
  // Signature block
  signer_name: "Corresponding Author",
  signer_address:
    "Department of X, Example University, City, Country",
  signer_tel: "",
  signer_emails: [
    { text: "corresponding.author@example.com", url: "mailto:corresponding.author@example.com" },
  ],
  signer_links: [
    { label: "Profile", url: "https://example.com/profile" },
  ],
  pageSize: "A4",
  outputPath: "cover_letter.docx",
};

// Try loading config.json if it exists
try {
  const ext = JSON.parse(fs.readFileSync("config.json", "utf8"));
  CONFIG = { ...CONFIG, ...ext };
} catch (_) {}

// ============================================================
// CONFIG VALIDATION
// ============================================================
function validateConfig() {
  const required = [
    { field: "manuscript_title", label: "论文标题 (manuscript_title)" },
    { field: "journal_name", label: "期刊名称 (journal_name)" },
    { field: "authors", label: "作者列表 (authors)" },
    { field: "signer_name", label: "签名者姓名 (signer_name)" },
    { field: "signer_address", label: "签名者地址 (signer_address)" },
  ];
  
  const missing = required.filter(r => {
    const val = CONFIG[r.field];
    return !val || (typeof val === "string" && val.trim() === "");
  });
  
  if (missing.length > 0) {
    console.error("\n❌ 配置信息不完整，请补充以下字段：\n");
    missing.forEach(m => console.error(`   - ${m.label}`));
    console.error("\n您可以通过以下方式提供这些信息：");
    console.error("   1. 在当前目录创建 config.json 文件");
    console.error("   2. 或直接修改脚本中的 CONFIG 对象\n");
    console.error("示例 config.json：");
    console.error(JSON.stringify({
      manuscript_title: "Your Paper Title",
      journal_name: "Target Journal Name",
      authors: "Author A, Author B",
      signer_name: "Your Name",
      signer_address: "Your Institution Address"
    }, null, 2));
    process.exit(1);
  }
  
  // 检查 body_paragraphs
  if (!CONFIG.body_paragraphs || CONFIG.body_paragraphs.length === 0) {
    console.error("\n⚠️  警告: body_paragraphs 为空，将使用默认模板内容\n");
  }
}

validateConfig();

// ============================================================
// HELPERS
// ============================================================
const FONT = "Arial";
const SIZE = 22; // 11pt in half-points

const PAGE_SIZES = {
  A4: { width: 11906, height: 16838 },
  Letter: { width: 12240, height: 15840 },
};

// Common paragraph spacing matching the original document
const BODY_SPACING = { before: 120, after: 120, line: 288, lineRule: "auto" };

function txt(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: SIZE, ...opts });
}

function bodyPara(runs) {
  return new Paragraph({
    spacing: { before: 120, after: 120, line: 288 },
    alignment: AlignmentType.LEFT,
    children: runs,
  });
}

function emptyPara(spacing) {
  if (spacing) {
    return new Paragraph({
      spacing: { before: 120, after: 120, line: 288 },
      alignment: AlignmentType.LEFT,
      children: [txt(" ")],
    });
  }
  return new Paragraph({ children: [] });
}

// Replace template variables in text
function expand(text) {
  return text
    .replace(/\{\{TITLE\}\}/g, CONFIG.manuscript_title)
    .replace(/\{\{JOURNAL\}\}/g, CONFIG.journal_name)
    .replace(/\{\{AUTHORS\}\}/g, CONFIG.authors);
}

// Parse a body paragraph string, rendering {{JOURNAL}} in italics and {{TITLE}} in quotes
function parseBodyText(text) {
  const expanded = text
    .replace(/\{\{AUTHORS\}\}/g, CONFIG.authors);
  
  // Split on {{TITLE}} and {{JOURNAL}} markers to apply formatting
  const parts = [];
  let remaining = expanded;

  // Process TITLE placeholder
  remaining = remaining.replace(/\{\{TITLE\}\}/g, "\x01TITLE\x01");
  // Process JOURNAL placeholder  
  remaining = remaining.replace(/\{\{JOURNAL\}\}/g, "\x02JOURNAL\x02");

  const tokens = remaining.split(/(\x01TITLE\x01|\x02JOURNAL\x02)/);
  for (const token of tokens) {
    if (token === "\x01TITLE\x01") {
      parts.push(txt('"' + CONFIG.manuscript_title + '"'));
    } else if (token === "\x02JOURNAL\x02") {
      parts.push(txt(CONFIG.journal_name, { italics: true }));
    } else if (token) {
      parts.push(txt(token));
    }
  }
  return parts;
}

// ============================================================
// BUILD DOCUMENT
// ============================================================
const children = [];

// --- Date ---
children.push(
  new Paragraph({ children: [txt(CONFIG.date)] })
);

// --- Empty line ---
children.push(emptyPara(true));

// --- Salutation ---
children.push(
  new Paragraph({ children: [txt(CONFIG.salutation)] })
);

// --- Body paragraphs ---
CONFIG.body_paragraphs.forEach((para) => {
  const runs = [new TextRun({ font: FONT, size: SIZE, break: 1 }), ...parseBodyText(para)];
  children.push(bodyPara(runs));
});

// --- Empty line ---
children.push(new Paragraph({ children: [] }));

// --- Approval statement ---
{
  const runs = parseBodyText(CONFIG.approval_statement);
  children.push(
    new Paragraph({
      alignment: AlignmentType.LEFT,
      children: runs,
    })
  );
}

// --- Empty line ---
children.push(new Paragraph({ children: [] }));

// --- Closing ---
children.push(bodyPara([txt(CONFIG.closing)]));

// --- Empty spacer ---
children.push(emptyPara(true));

// --- Sincerely ---
children.push(bodyPara([txt("Sincerely,")]));

// --- Signer name ---
children.push(bodyPara([txt(CONFIG.signer_name)]));

// --- Address ---
children.push(bodyPara([txt(CONFIG.signer_address)]));

// --- Tel ---
if (CONFIG.signer_tel) {
  children.push(bodyPara([txt("Tel: " + CONFIG.signer_tel)]));
}

// --- Email(s) ---
if (CONFIG.signer_emails && CONFIG.signer_emails.length > 0) {
  const emailRuns = [txt("Email: ")];
  CONFIG.signer_emails.forEach((e, i) => {
    if (i > 0) emailRuns.push(txt(" "));
    emailRuns.push(
      new ExternalHyperlink({
        link: e.url,
        children: [txt(e.text, { color: "3370FF", underline: { type: "single" } })],
      })
    );
  });
  children.push(bodyPara(emailRuns));
}

// --- Additional links (Researchgate, etc.) ---
if (CONFIG.signer_links) {
  CONFIG.signer_links.forEach((link) => {
    children.push(
      bodyPara([
        txt(link.label + ": "),
        new ExternalHyperlink({
          link: link.url,
          children: [txt(link.url, { color: "3370FF", underline: { type: "single" } })],
        }),
      ])
    );
  });
}

// ============================================================
// Create document
// ============================================================
const pageSize = PAGE_SIZES[CONFIG.pageSize] || PAGE_SIZES.A4;

const doc = new Document({
  styles: {
    default: {
      document: {
        run: { font: FONT, size: SIZE },
      },
    },
  },
  sections: [
    {
      properties: {
        page: {
          size: { width: pageSize.width, height: pageSize.height },
          margin: { top: 1440, right: 1800, bottom: 1440, left: 1800 },
        },
      },
      children,
    },
  ],
});

// ============================================================
// Write to file
// ============================================================
Packer.toBuffer(doc).then((buffer) => {
  fs.writeFileSync(CONFIG.outputPath, buffer);
  console.log("Created: " + CONFIG.outputPath);
});

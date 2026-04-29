const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType
} = require("docx");

// ============================================================
// CONFIGURATION - Edit this object or load from config.json
// ============================================================
let CONFIG = {
  // 论文标题
  title: "Example Manuscript Title",
  
  // 作者列表（带单位上标编号）
  authors: [
    { name: "First Author", affiliations: [1] },
    { name: "Second Author", affiliations: [2] },
    { name: "Corresponding Author", affiliations: [2], corresponding: true }
  ],
  
  // 单位列表
  affiliations: [
    { id: 1, text: "Department of X, Example University, City, Country" },
    { id: 2, text: "Institute of Y, Example University, City, Country" }
  ],
  
  // 作者详细信息（邮箱、ORCID）
  author_details: [
    { 
      name: "First Author", 
      email: "author1@example.com", 
      orcid: "0000-0000-0000-0001" 
    },
    { 
      name: "Second Author", 
      email: "author2@example.com", 
      orcid: "0000-0000-0000-0002" 
    },
    { 
      name: "Corresponding Author", 
      email: "corresponding.author@example.com", 
      orcid: "0000-0000-0000-0003" 
    }
  ],
  
  pageSize: "A4",
  outputPath: "author_list.docx"
};

// Try loading config.json if it exists
try {
  const ext = JSON.parse(fs.readFileSync("config.json", "utf8"));
  CONFIG = { ...CONFIG, ...ext };
} catch (_) {
  // use defaults
}

// ============================================================
// CONFIG VALIDATION
// ============================================================
function validateConfig() {
  const required = [
    { field: "title", label: "论文标题 (title)" },
  ];
  
  const missing = required.filter(r => {
    const val = CONFIG[r.field];
    return !val || (typeof val === "string" && val.trim() === "");
  });
  
  // 检查 authors
  if (!CONFIG.authors || !Array.isArray(CONFIG.authors) || CONFIG.authors.length === 0) {
    missing.push({ field: "authors", label: "作者列表 (authors)" });
  }
  
  // 检查 affiliations
  if (!CONFIG.affiliations || !Array.isArray(CONFIG.affiliations) || CONFIG.affiliations.length === 0) {
    missing.push({ field: "affiliations", label: "单位列表 (affiliations)" });
  }
  
  // 检查 author_details
  if (!CONFIG.author_details || !Array.isArray(CONFIG.author_details) || CONFIG.author_details.length === 0) {
    missing.push({ field: "author_details", label: "作者详细信息 (author_details)" });
  }
  
  // 检查通讯作者
  const hasCorresponding = CONFIG.authors && CONFIG.authors.some(a => a.corresponding);
  if (!hasCorresponding) {
    missing.push({ field: "corresponding", label: "通讯作者标记 (在对应作者上设置 corresponding: true)" });
  }
  
  if (missing.length > 0) {
    console.error("\n❌ 配置信息不完整，请补充以下字段：\n");
    missing.forEach(m => console.error(`   - ${m.label}`));
    console.error("\n您可以通过以下方式提供这些信息：");
    console.error("   1. 在当前目录创建 config.json 文件");
    console.error("   2. 或直接修改脚本中的 CONFIG 对象\n");
    console.error("示例 config.json：");
    console.error(JSON.stringify({
      title: "Your Paper Title",
      authors: [
        { name: "Author A", affiliations: [1] },
        { name: "Author B", affiliations: [1, 2], corresponding: true }
      ],
      affiliations: [
        { id: 1, text: "Department of X, University of Y" },
        { id: 2, text: "Lab of Z, University of Y" }
      ],
      author_details: [
        { name: "Author A", email: "author1@example.com", orcid: "0000-0000-0000-0001" },
        { name: "Author B", email: "author2@example.com", orcid: "0000-0000-0000-0002" }
      ]
    }, null, 2));
    process.exit(1);
  }
}

validateConfig();

// ============================================================
// HELPERS
// ============================================================
const FONT = "Times New Roman";
const SIZE = 24; // 12pt in half-points

const PAGE_SIZES = {
  A4: { width: 11906, height: 16838 },
  Letter: { width: 12240, height: 15840 },
};

function txt(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: SIZE, ...opts });
}

function sup(text, opts = {}) {
  return new TextRun({ text, font: FONT, size: SIZE, superScript: true, ...opts });
}

function emptyPara() {
  return new Paragraph({ children: [txt("")] });
}

// ============================================================
// BUILD DOCUMENT
// ============================================================
const children = [];

// --- 1. Title ---
children.push(
  new Paragraph({
    children: [txt("Title: " + CONFIG.title)]
  })
);

children.push(emptyPara());

// --- 2. Authors ---
const authorRuns = [txt("Authors: ")];
CONFIG.authors.forEach((a, i) => {
  if (i > 0) authorRuns.push(txt(", "));
  authorRuns.push(txt(a.name));
  const affStr = a.affiliations.join("");
  const starStr = a.corresponding ? "*" : "";
  authorRuns.push(sup(affStr + starStr));
});
children.push(
  new Paragraph({ children: authorRuns })
);

children.push(emptyPara());

// --- 3. Affiliations ---
children.push(
  new Paragraph({ children: [txt("Affiliations:")] })
);

CONFIG.affiliations.forEach((aff) => {
  children.push(
    new Paragraph({
      children: [
        sup(String(aff.id)),
        txt(" " + aff.text)
      ],
    })
  );
});

children.push(emptyPara());

// --- 4. Author Details (Email & ORCID) ---
CONFIG.author_details.forEach((detail) => {
  const detailText = `${detail.name}  Email: ${detail.email}, ORCID: ${detail.orcid}`;
  children.push(
    new Paragraph({
      children: [txt(detailText)]
    })
  );
});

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

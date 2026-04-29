const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType
} = require("docx");

// ============================================================
// CONFIGURATION — Edit this object or load from config.json
// ============================================================
let CONFIG = {
  title: "Example Manuscript Title",
  authors: [
    { name: "First Author", affiliations: [1] },
    { name: "Second Author", affiliations: [1, 2] },
    { name: "Corresponding Author", affiliations: [2], corresponding: true, orcid: "0000-0000-0000-0003", email: "corresponding.author@example.com" },
  ],
  affiliations: [
    { id: 1, text: "Department of X, Example University, City, Country" },
    { id: 2, text: "Institute of Y, Example University, City, Country" },
  ],
  abstract:
    "This example abstract summarizes the manuscript's research question, methods, findings, and contribution. Replace it with manuscript-specific text in a local config.json file.",
  keywords: ["keyword1", "keyword2", "keyword3"],
  declarations: {
    funding: "This work was supported by [Funding Agency] (grant number: [Grant Number]).",
    conflicts: "The authors have no conflicts of interest to declare that are relevant to the content of this article.",
    data_availability: "The datasets generated during and/or analyzed during the current study are available from the corresponding author on reasonable request.",
    code_availability: "The code employed to perform the current study is available from the corresponding author on reasonable request.",
    ai_declaration: "During the preparation of this work the authors used Claude Sonnet 4 in order to polish language. After using this tool, the authors reviewed and edited the content as needed and take full responsibility for the content of the publication.",
    contributions: "First Author conceived and designed the study. All authors performed the study and analyzed the data. First Author drafted the paper. All authors revised the paper, approved the final version, and agreed to be accountable for all aspects of the work.",
    ethics: "This study was performed in line with applicable ethical standards. Replace this example with the relevant ethics approval statement when required.",
    consent_participate: "All participants gave written informed consent in accordance with the Declaration of Helsinki.",
    consent_publish: "All participants gave written informed consent regarding publishing their data.",
  },
  pageSize: "A4",
  outputPath: "title_page.docx",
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
        { name: "Author B", affiliations: [1, 2], corresponding: true, email: "author@example.com" }
      ],
      affiliations: [
        { id: 1, text: "Department of X, University of Y" },
        { id: 2, text: "Lab of Z, University of Y" }
      ],
      abstract: "Your abstract text...",
      keywords: ["keyword1", "keyword2"]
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

// --- 1. Title (bold, centered) ---
children.push(
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [txt(CONFIG.title, { bold: true })],
  })
);

// --- 2. Authors (centered, with superscript affiliations) ---
const authorRuns = [];
CONFIG.authors.forEach((a, i) => {
  if (i > 0) authorRuns.push(txt(", "));
  authorRuns.push(txt(a.name));
  const affStr = a.affiliations.join(",");
  const starStr = a.corresponding ? "*" : "";
  authorRuns.push(sup(affStr + starStr));
});
children.push(
  new Paragraph({ alignment: AlignmentType.CENTER, children: authorRuns })
);

// --- 3. Affiliations (italic, centered) ---
CONFIG.affiliations.forEach((aff) => {
  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [
        sup(String(aff.id), { italics: true }),
        txt(" " + aff.text, { italics: true }),
      ],
    })
  );
});

children.push(emptyPara());

// --- 4. Corresponding author info ---
const corrAuthor = CONFIG.authors.find((a) => a.corresponding);
if (corrAuthor) {
  children.push(
    new Paragraph({ children: [txt("*Corresponding Author: " + corrAuthor.name)] })
  );
  if (corrAuthor.orcid) {
    children.push(
      new Paragraph({ children: [txt("ORCID: " + corrAuthor.orcid)] })
    );
  }
  if (corrAuthor.email) {
    children.push(
      new Paragraph({ children: [txt("E-mail: " + corrAuthor.email)] })
    );
  }
}

children.push(emptyPara());
children.push(emptyPara());

// --- 5. Abstract ---
children.push(
  new Paragraph({ children: [txt("Abstract", { bold: true })] })
);
children.push(
  new Paragraph({
    spacing: { line: 360 },
    indent: { firstLine: 480 },
    children: [txt(CONFIG.abstract)],
  })
);

children.push(emptyPara());

// --- 6. Keywords ---
children.push(
  new Paragraph({
    spacing: { line: 360 },
    children: [
      txt("Keywords", { bold: true }),
      txt(": " + CONFIG.keywords.join(", ")),
    ],
  })
);

children.push(emptyPara());
children.push(emptyPara());

// --- 7. Declarations ---
children.push(
  new Paragraph({ children: [txt("Declarations", { bold: true })] })
);

const declSections = [
  { label: "Funding.", key: "funding" },
  { label: "Conflicts of interest/Competing interests.", key: "conflicts" },
  { label: "Availability of data and material.", key: "data_availability" },
  { label: "Code availability.", key: "code_availability" },
  { label: "Declaration of generative AI in scientific writing", key: "ai_declaration", labelOnly: true },
  { label: "Authors\u2019 contributions.", key: "contributions" },
  { label: "Ethics approval.", key: "ethics" },
  { label: "Consent to participate.", key: "consent_participate" },
  { label: "Consent to publish.", key: "consent_publish" },
];

declSections.forEach((ds) => {
  const val = CONFIG.declarations[ds.key];
  if (!val) return;
  if (ds.labelOnly) {
    // Label as its own paragraph, content below
    children.push(
      new Paragraph({ children: [txt(ds.label, { bold: true })] })
    );
    children.push(new Paragraph({ children: [txt(val)] }));
  } else {
    children.push(
      new Paragraph({
        children: [txt(ds.label + " ", { bold: true }), txt(val)],
      })
    );
  }
});



// ============================================================
// Create document with numbering for bullet list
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

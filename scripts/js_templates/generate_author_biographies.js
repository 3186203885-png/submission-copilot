const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, AlignmentType
} = require("docx");

// ============================================================
// CONFIGURATION - Edit this object or load from config.json
// ============================================================
let CONFIG = {
  // 标题
  title: "Author Biographies",
  
  // 作者传记列表
  biographies: [
    {
      name: "First Author",
      bio: "First Author is a researcher at the Department of X, Example University, City, Country. Their research interests include area A, area B, and the application of computational methods to research problems."
    },
    {
      name: "Second Author",
      bio: "Second Author is a researcher at the Institute of Y, Example University, City, Country. Their research interests center on statistical analysis and machine learning."
    },
    {
      name: "Third Author",
      bio: "Third Author is a researcher at the School of Z, Example University, City, Country. Their research interests include socio-technical systems and technology management."
    },
    {
      name: "Fourth Author",
      bio: "Fourth Author is a researcher at the Department of X, Example University, City, Country. Their research interests include cognitive psychology and human behavior modeling."
    },
    {
      name: "Fifth Author",
      bio: "Fifth Author is a researcher at the Institute of Y, Example University, City, Country. Their research interests focus on measurement, individual differences, and psychometric methods."
    },
    {
      name: "Corresponding Author",
      bio: "Corresponding Author is a professor at the Example Research Center, Example University, City, Country. Their research interests include social cognition and computational modeling.",
      corresponding: true,
      email: "corresponding.author@example.com"
    }
  ],
  
  pageSize: "A4",
  outputPath: "author_biographies.docx"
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
  const missing = [];
  
  // 检查 biographies
  if (!CONFIG.biographies || !Array.isArray(CONFIG.biographies) || CONFIG.biographies.length === 0) {
    missing.push({ field: "biographies", label: "作者传记列表 (biographies)" });
  } else {
    // 检查每个传记是否包含必需字段
    CONFIG.biographies.forEach((bio, index) => {
      if (!bio.name || bio.name.trim() === "") {
        missing.push({ field: `biographies[${index}].name`, label: `第 ${index + 1} 位作者的姓名` });
      }
      if (!bio.bio || bio.bio.trim() === "") {
        missing.push({ field: `biographies[${index}].bio`, label: `第 ${index + 1} 位作者的传记内容` });
      }
    });
  }
  
  // 检查通讯作者
  const hasCorresponding = CONFIG.biographies && CONFIG.biographies.some(a => a.corresponding);
  if (!hasCorresponding) {
    console.warn("\n⚠️  警告: 未标记通讯作者 (corresponding: true)，建议添加\n");
  }
  
  if (missing.length > 0) {
    console.error("\n❌ 配置信息不完整，请补充以下字段：\n");
    missing.forEach(m => console.error(`   - ${m.label}`));
    console.error("\n您可以通过以下方式提供这些信息：");
    console.error("   1. 在当前目录创建 config.json 文件");
    console.error("   2. 或直接修改脚本中的 CONFIG 对象\n");
    console.error("示例 config.json：");
    console.error(JSON.stringify({
      biographies: [
        {
          name: "Author A",
          bio: "Author A is a professor at the Department of X, University of Y. His/Her research interests include area A and area B.",
          corresponding: true,
          email: "author@example.com"
        },
        {
          name: "Author B",
          bio: "Author B is a researcher at the Lab of Z. His/Her research focuses on field C."
        }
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

function emptyPara() {
  return new Paragraph({ children: [txt("")] });
}

// ============================================================
// BUILD DOCUMENT
// ============================================================
const children = [];

// --- 1. Title (Bold, Centered) ---
children.push(
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [txt(CONFIG.title, { bold: true })]
  })
);

children.push(emptyPara());

// --- 2. Author Biographies ---
CONFIG.biographies.forEach((author, index) => {
  // Author name (Bold)
  children.push(
    new Paragraph({
      children: [txt(author.name, { bold: true })]
    })
  );
  
  // Bio text
  let bioText = author.bio;
  
  // Add corresponding author info if applicable
  if (author.corresponding && author.email) {
    bioText += ` He/She is the corresponding author of this work (Email: ${author.email}).`;
  }
  
  children.push(
    new Paragraph({
      spacing: { line: 360 },
      indent: { firstLine: 480 },
      children: [txt(bioText)]
    })
  );
  
  // Add empty line between authors (except after the last one)
  if (index < CONFIG.biographies.length - 1) {
    children.push(emptyPara());
  }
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

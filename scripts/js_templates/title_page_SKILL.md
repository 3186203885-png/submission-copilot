---
name: academic-title-page
description: "Generate an academic journal-style title page as a .docx file. Use this skill whenever the user asks to create a title page, cover page, or front matter for an academic paper, manuscript, or journal submission. Also trigger when the user mentions 'title page template', 'manuscript cover page', 'author affiliations page', or wants to format author names with superscript affiliation numbers, corresponding author info, abstract, keywords, and declaration sections. Works for any academic discipline."
---

# Academic Title Page Generator

Creates a professional academic title page (.docx) matching common journal submission formats (e.g., Springer, Elsevier, APA-style manuscripts).

## When to Use

- User wants a title page for a journal paper or manuscript
- User needs to format authors with numbered affiliations
- User asks for a manuscript cover page with declarations

## Output Structure

The generated title page includes these sections in order:

1. **Title** — bold, centered
2. **Author list** — centered, with superscript affiliation numbers; corresponding author marked with `*`
3. **Affiliations** — italic, centered, each prefixed with superscript number
4. **Corresponding author info** — name, ORCID, email
5. **Abstract** — bold heading, then paragraph with first-line indent, 1.5 line spacing
6. **Keywords** — bold label followed by comma-separated terms
7. **Declarations section** — bold heading, then subsections:
   - Funding
   - Conflicts of interest / Competing interests
   - Availability of data and material
   - Code availability
   - Declaration of generative AI in scientific writing
   - Authors' contributions
   - Ethics approval
   - Consent to participate
   - Consent to publish
8. **What is already known on this subject?** — bold heading + text
9. **What does this study add?** — bold heading + bullet list

## How to Use

Run the template script at `scripts/generate_title_page.js`. It accepts a JSON config object. Install dependency first: `npm install -g docx`

```bash
node scripts/generate_title_page.js
```

The script reads configuration from a `config.json` file in the working directory, or you can modify the script's `CONFIG` object directly.

### Config Schema

```json
{
  "title": "Your Paper Title Here",
  "authors": [
    { "name": "First Author", "affiliations": [1, 2], "corresponding": true, "orcid": "0000-0000-0000-0000", "email": "author@example.com" },
    { "name": "Second Author", "affiliations": [1] }
  ],
  "affiliations": [
    { "id": 1, "text": "Department of X, University of Y, City, Country" },
    { "id": 2, "text": "Lab of Z, University of Y, City, Country" }
  ],
  "abstract": "Your abstract text here...",
  "keywords": ["keyword1", "keyword2", "keyword3"],
  "declarations": {
    "funding": "This work was supported by ...",
    "conflicts": "The authors have no conflicts of interest.",
    "data_availability": "Available from the corresponding author on reasonable request.",
    "code_availability": "Available from the corresponding author on reasonable request.",
    "ai_declaration": "During the preparation of this work the authors used ... in order to ...",
    "contributions": "Author A conceived the study. Author B drafted the paper. ...",
    "ethics": "This study was approved by ...",
    "consent_participate": "All participants gave written informed consent.",
    "consent_publish": "All participants gave written informed consent regarding publishing their data."
  },
  "known_on_subject": "Text describing what is already known...",
  "study_adds": [
    "First new finding or contribution",
    "Second new finding or contribution",
    "Third new finding or contribution"
  ],
  "pageSize": "A4",
  "outputPath": "title_page.docx"
}
```

### Customization Notes

- Set `pageSize` to `"A4"` (default) or `"Letter"`
- Any declaration field can be omitted if not needed
- `known_on_subject` and `study_adds` are optional
- The corresponding author is marked with `*` superscript after their affiliation numbers
- Font: Times New Roman 12pt (standard for academic manuscripts). Change in script if needed.

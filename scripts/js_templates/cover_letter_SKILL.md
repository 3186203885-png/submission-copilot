---
name: academic-cover-letter
description: "Generate an academic journal submission cover letter as a .docx file. Use this skill when the user asks to create a cover letter for a journal paper, manuscript submission letter, or editor letter. Trigger on phrases like 'cover letter', 'submission letter', 'letter to editor', 'journal submission', or when the user wants to draft a formal letter accompanying a manuscript submission. The output follows standard academic cover letter conventions: date, salutation, manuscript intro, research summary, closing, and signature block with contact details."
---

# Academic Cover Letter Generator

Creates a professional cover letter (.docx) for academic journal manuscript submissions.

## Output Structure

1. **Date** — left-aligned
2. **Salutation** — e.g. "Dear Editor,"
3. **Body paragraphs** (typically 3–4):
   - Paragraph 1: Manuscript title, target journal (italic), coauthors, originality confirmation
   - Paragraph 2: Background and motivation
   - Paragraph 3: Key findings and significance
   - Paragraph 4: Summary and fit with journal scope
4. **Approval & conflict statement**
5. **Closing** — "Thank you for your consideration..."
6. **Signature block** — name/title, affiliation address, phone, email (hyperlinked), academic profile links

## Formatting

- Font: Arial 11pt
- Paragraph spacing: before/after 120 twips, line spacing 1.2×
- Left-aligned
- A4 page, margins: top/bottom 1 inch, left/right 1.25 inch
- Journal name rendered in italics throughout
- Emails rendered as blue underlined hyperlinks

## How to Use

Install dependency: `npm install -g docx`

Edit the `CONFIG` object in `scripts/generate_cover_letter.js` or place a `config.json` in the working directory, then run:

```bash
node scripts/generate_cover_letter.js
```

### Template Variables in Body Text

Use these placeholders in `body_paragraphs` and `approval_statement`:
- `{{TITLE}}` — replaced with `manuscript_title` (rendered in quotes)
- `{{JOURNAL}}` — replaced with `journal_name` (rendered in italics)
- `{{AUTHORS}}` — replaced with `authors` string

### Config Schema

```json
{
  "date": "Sept 17th, 2025",
  "salutation": "Dear Editor,",
  "manuscript_title": "Your Paper Title",
  "journal_name": "Target Journal Name",
  "authors": "Author A, Author B, Author C",
  "body_paragraphs": [
    "We are submitting our manuscript entitled \"{{TITLE}}\" for consideration for publication in {{JOURNAL}}. The paper was coauthored by {{AUTHORS}}. We confirm that this manuscript has not been published elsewhere and is not under consideration by another journal.",
    "Background paragraph...",
    "Findings paragraph...",
    "Summary paragraph... We believe our research will be of interest to readers of {{JOURNAL}}."
  ],
  "approval_statement": "All authors have approved the manuscript and agree with its submission to {{JOURNAL}}. We have no conflicts of interest to disclose.",
  "closing": "Thank you for your consideration. I look forward to hearing from you.",
  "signer_name": "Author Name, Title",
  "signer_address": "Department, University, Address",
  "signer_tel": "+1-xxx-xxx-xxxx",
  "signer_emails": [
    { "text": "email@example.com", "url": "mailto:email@example.com" }
  ],
  "signer_links": [
    { "label": "Researchgate", "url": "https://www.researchgate.net/profile/xxx" }
  ],
  "pageSize": "A4",
  "outputPath": "cover_letter.docx"
}
```

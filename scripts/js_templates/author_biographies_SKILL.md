---
name: academic-author-biographies
description: "Generate an academic author biographies document as a .docx file. Use this skill when the user needs to create a brief biography document for all authors, commonly required by journals during manuscript submission. Each biography typically includes author's position, affiliation, research interests, and corresponding author designation."
---

# Academic Author Biographies Generator

Creates a professional author biographies document (.docx) suitable for journal submissions.

## When to Use

- Journal requires a separate author biographies file
- Need to provide brief professional background for each author
- Need to indicate the corresponding author with contact information
- Preparing supplementary author information for manuscript submission

## Output Structure

The generated author biographies document includes:

1. **Title** - "Author Biographies" (bold, centered)
2. **Author Entries** - For each author:
   - **Name** - Bold, left-aligned
   - **Biography** - First-line indented paragraph containing:
     - Current position and affiliation(s)
     - Research interests and expertise areas
     - Corresponding author designation and email (if applicable)

## Formatting

- Font: Times New Roman 12pt
- Title: Bold, centered
- Author names: Bold, left-aligned
- Biography text: First-line indent (0.5 inch), 1.5 line spacing
- Spacing: Empty line between each author's entry
- A4 page, standard margins (1 inch all sides)

## How to Use

Install dependency first: `npm install -g docx`

```bash
node scripts/js_templates/generate_author_biographies.js
```

The script reads configuration from a `config.json` file in the working directory, or you can modify the script's `CONFIG` object directly.

### Config Schema

```json
{
  "title": "Author Biographies",
  "biographies": [
    {
      "name": "First Author",
      "bio": "First Author is a professor at the Department of X, University of Y, City, Country. His/Her research interests include area A, area B, and area C, with a focus on specific topic.",
      "corresponding": true,
      "email": "author1@example.com"
    },
    {
      "name": "Second Author",
      "bio": "Second Author is a researcher at the Lab of Z, University of W, City, Country. His/Her research focuses on field D and field E, particularly in the application of methods to problems."
    },
    {
      "name": "Third Author",
      "bio": "Third Author is a doctoral student at the Department of X, University of Y, City, Country. His/Her research interests involve topic F and topic G."
    }
  ],
  "pageSize": "A4",
  "outputPath": "author_biographies.docx"
}
```

### Field Descriptions

| Field | Required | Description |
|-------|----------|-------------|
| `title` | No | Document title (default: "Author Biographies") |
| `biographies` | Yes | Array of author biography objects |
| `biographies[].name` | Yes | Author's full name |
| `biographies[].bio` | Yes | Author's professional biography text |
| `biographies[].corresponding` | No | Set to `true` if this is the corresponding author |
| `biographies[].email` | No | Email address (required if `corresponding` is true) |
| `pageSize` | No | `"A4"` (default) or `"Letter"` |
| `outputPath` | No | Output filename (default: `"author_biographies.docx"`) |

### Biography Text Guidelines

A good author biography typically includes:

1. **Current Position** - Academic rank (e.g., Professor, Researcher, PhD Student)
2. **Affiliation(s)** - Department, Institution, City, Country
3. **Research Interests** - Main research areas and specific focus
4. **Optional Information** - Notable publications, awards, or professional memberships

### Example Output

```
                      Author Biographies

First Author
    First Author is a researcher at the Department of X, Example
University, City, Country. Their research interests include area A,
area B, and the application of computational methods to research
problems.

Corresponding Author
    Corresponding Author is a professor at the Institute of Y,
Example University, City, Country. Their research interests include
field C and field D. They are the corresponding author of this work
(Email: corresponding.author@example.com).
```

### Notes

- The corresponding author's email is automatically appended to their biography text
- Use "He" or "She" in the biography text as appropriate for each author
- Keep each biography concise, typically 2-4 sentences
- Ensure consistency in style across all author entries

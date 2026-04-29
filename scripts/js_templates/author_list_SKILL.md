---
name: academic-author-list
description: "Generate an academic author list document as a .docx file. Use this skill when the user needs to create an author list with affiliations, emails, and ORCID information for journal submission. This is commonly required by journals as a separate file showing all author details clearly."
---

# Academic Author List Generator

Creates a professional author list document (.docx) suitable for journal submissions.

## When to Use

- Journal requires a separate author list file
- Need to clearly display author names with affiliation numbers
- Need to list author emails and ORCID information
- Preparing supplementary author information for manuscript submission

## Output Structure

The generated author list includes:

1. **Title** - Full paper title prefixed with "Title:"
2. **Authors** - List of authors with superscript affiliation numbers; corresponding author marked with `*`
3. **Affiliations** - Numbered list of all author affiliations with superscript numbers
4. **Author Details** - Each author's name, email, and ORCID (one per line)

## Formatting

- Font: Times New Roman 12pt
- Left-aligned
- A4 page, standard margins (1 inch all sides)
- Affiliation numbers as superscripts
- Corresponding author marked with asterisk (*)

## How to Use

Install dependency first: `npm install -g docx`

```bash
node scripts/js_templates/generate_author_list.js
```

The script reads configuration from a `config.json` file in the working directory, or you can modify the script's `CONFIG` object directly.

### Config Schema

```json
{
  "title": "Your Paper Title Here",
  "authors": [
    { "name": "First Author", "affiliations": [1] },
    { "name": "Second Author", "affiliations": [2, 3] },
    { "name": "Third Author", "affiliations": [2, 3], "corresponding": true }
  ],
  "affiliations": [
    { "id": 1, "text": "Department of X, University of Y, City, Country" },
    { "id": 2, "text": "Lab of Z, University of Y, City, Country" },
    { "id": 3, "text": "Research Center of W, City, Country" }
  ],
  "author_details": [
    { 
      "name": "First Author", 
      "email": "author1@example.com", 
      "orcid": "0000-0000-0000-0001" 
    },
    { 
      "name": "Second Author", 
      "email": "author2@example.com", 
      "orcid": "0000-0000-0000-0002" 
    },
    { 
      "name": "Third Author", 
      "email": "author3@example.com", 
      "orcid": "0000-0000-0000-0003" 
    }
  ],
  "pageSize": "A4",
  "outputPath": "author_list.docx"
}
```

### Field Descriptions

| Field | Required | Description |
|-------|----------|-------------|
| `title` | Yes | Full paper title |
| `authors` | Yes | Array of author objects with `name`, `affiliations` array, and optional `corresponding` boolean |
| `affiliations` | Yes | Array of affiliation objects with `id` and `text` |
| `author_details` | Yes | Array of author contact info with `name`, `email`, and `orcid` |
| `pageSize` | No | `"A4"` (default) or `"Letter"` |
| `outputPath` | No | Output filename (default: `"author_list.docx"`) |

### Example Output

```
Title: Example Manuscript Title

Authors: First Author¹, Second Author², Corresponding Author*²

Affiliations:
¹ Department of X, Example University, City, Country
² Institute of Y, Example University, City, Country

First Author  Email: author1@example.com, ORCID: 0000-0000-0000-0001
Second Author  Email: author2@example.com, ORCID: 0000-0000-0000-0002
Corresponding Author  Email: corresponding.author@example.com, ORCID: 0000-0000-0000-0003
```

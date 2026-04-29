# Submission Checklist Template

## Paper Information

| Item | Content |
|------|---------|
| Journal | Target Journal |
| Article Type | Research Article |
| Title | Example Manuscript Title |

## Author Information

Keep real author names, emails, ORCID IDs, affiliations, and addresses outside the public repository. Generate author-specific checklists locally and do not commit them.

| Item | Status |
|------|--------|
| Author order confirmed | [ ] |
| Corresponding author confirmed | [ ] |
| Corresponding author email present | [ ] |
| ORCID information checked | [ ] |

## Generated Files

| File | Status | Notes |
|------|--------|-------|
| Title_Page.docx | [ ] | Generated locally |
| Cover_Letter.docx | [ ] | Generated locally |
| Author_List.docx | [ ] | Generated locally; do not commit if it contains real author data |
| Manuscript.docx | [ ] | Anonymous version if journal uses double-blind review |
| Figures/Tables | [ ] | Named according to journal rules |
| Supplementary material | [ ] | Optional |

## Pre-Submission Checks

- [ ] Remove author names and affiliations from anonymous manuscript files.
- [ ] Remove acknowledgements or funding details from anonymous review files when required.
- [ ] Check headers, footers, comments, tracked changes, and document metadata.
- [ ] Confirm word count, page count, abstract length, keywords, figures, and tables.
- [ ] Add conflict of interest, funding, ethics, data availability, code availability, and AI-use statements when required.
- [ ] Verify every citation appears in the reference list and every reference is cited.
- [ ] Keep generated reports and local manifests out of Git.

## Output Directory

```text
Submission_Ready/
├── Title_Page.docx
├── Cover_Letter.docx
├── Author_List.docx
├── Manuscript.docx
└── validation_report.json
```

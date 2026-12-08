---
name: excel-records-workbook-house-style
description: The Owner's house style (set by the previous owner) for any checklist/tracker workbook; apply via native Excel when checkboxes exist
roles: excel_records
type: preference
updated: 2026-11-24
---

Format every new or restyled checklist workbook in the Owner's house style. Use a navy (24445C) merged title band. Add a pale summary row with label/value formulas (total amount, item count, and ticked counts such as "0 / 5"), then a grey italic how-to line. The table gets one light banded style with a navy bold header. Fit columns to their content and keep rows compact (about 30–35 pt, with notes at 9 pt wrapped). Bold the key name and amount, right-align amounts, and centre dates and checkboxes. Freeze the header and key columns, turn gridlines off, and set landscape fit-to-width printing with a repeating header.
**Why:** The previous owner found the plain Codex-built finance checklist dull and hard to follow, then approved this layout (2026-11-24) for future workbooks.
**How to apply:** This is an owner preference inherited from the previous owner; follow it until the Owner changes it. Adapt the columns to each workbook. Keep project rules: checkboxes stay colour-free unless the Owner says otherwise. Back up first and compare data before and after. When a workbook has native cell checkboxes, restyle through Excel itself (pywin32), never openpyxl, which drops them.

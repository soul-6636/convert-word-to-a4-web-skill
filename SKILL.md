---
name: convert-word-to-a4-web
description: Convert Word/DOCX documents into maintainable, data-driven A4 HTML/CSS or Vue document-pack templates with faithful page geometry, mixed orientations, tables, placeholders, images, signatures/seals, print/PDF parity, and visual regression checks. Use when a user asks to 网页化、HTML 化或资源包化 Word 文档, recreate an A4 form from DOCX/PDF/page screenshots, build 报检资料、施工资料或一机一档网页模板, or fix preview-versus-print, pagination, blank-page, font, table, or overflow drift in web documents.
---

# Convert Word to A4 Web

Build an editable web document, not a screenshot replica. Extract the source geometry first, generate a reusable page skeleton, then implement data binding and verify both preview and printed PDF.

## Route the task

Choose the output before editing:

- For a standalone prototype, scaffold `static` mode.
- For an existing Vue application, scaffold `vue` mode and adapt it to the local component conventions.
- For `sqlite-docs`, read the repo's `docs/document-pack-standard.md`, copy `document-packs/_template/`, and keep fields, rendering, styles, print boundaries, state, and assets inside the resource pack.
- For an existing template, preserve its DOM and naming conventions unless the source document requires a structural correction.

Do not use a rendered Word page as the final page background unless the user explicitly requests a non-editable facsimile. Screenshots and PDFs are reference evidence only.

## Conversion workflow

### 1. Inventory the source

Collect the DOCX and a trusted render of every page. Record page count, section breaks, portrait/landscape pages, paper size, margins, header/footer distances, tables, floating images, placeholders, signatures, seals, and dynamic sections.

Use the document-rendering skill available in the environment to render DOCX to PDF/PNG. If it is unavailable, use Word or LibreOffice. Never infer final geometry from a screenshot alone when the DOCX is available.

Read `references/workflow.md` for the complete artifact checklist.

### 2. Extract a layout specification

Run:

```powershell
python "$HOME/.codex/skills/convert-word-to-a4-web/scripts/inspect_docx.py" `
  "C:\path\source.docx" `
  --output "C:\path\layout-spec.json"
```

Use the result to create a page matrix before writing template markup. The matrix must identify each page's orientation, margins, header/footer, fixed versus flowing content, table geometry, image boxes, and placeholder fields.

Read `references/ooxml-to-css.md` when translating Word units, styles, table widths, merges, borders, paragraph spacing, or anchored drawings.

### 3. Scaffold the page shell

Run one of:

```powershell
python "$HOME/.codex/skills/convert-word-to-a4-web/scripts/scaffold_a4_web.py" `
  --mode static --title "文档标题" --pages 3 --output "C:\path\web-doc"

python "$HOME/.codex/skills/convert-word-to-a4-web/scripts/scaffold_a4_web.py" `
  --mode vue --title "文档标题" --pages 3 --output "C:\path\document-template"
```

Use `--force` only when the generated destination is known to be disposable. Adapt the copied files; do not regenerate over user edits.

### 4. Rebuild structure before decoration

Implement in this order:

1. Page size, orientation, padding/margins, header, and footer.
2. Major blocks and table grid geometry.
3. Row heights, cell merges, borders, and alignment.
4. Typography, paragraph spacing, indentation, and emphasis.
5. Placeholders and data mapping.
6. Images, drawings, signatures, seals, and page numbers.
7. Exceptional per-page adjustments.

Use `mm` for page geometry and image/mark placement, `pt` for typography and paragraph spacing, and percentages or fixed `mm` widths for table columns. Avoid viewport units and responsive font scaling inside printable pages.

Keep database/API access outside the template. Feed the template a stable document object or `placeholderMap`; keep computed business rules in a field-mapping module.

Use the same DOM for screen preview and print. Print CSS may remove the gray canvas, toolbar, shadow, and gaps, but must not rebuild or replace the document content.

### 5. Handle content by layout type

- Use fixed page composition for forms, covers, certificates, and tightly controlled tables.
- Use explicit flow blocks and measured pagination for long narrative content.
- Split long table bodies by rows and repeat headers deliberately.
- Keep headings with their next block; avoid orphaned section titles.
- Use `object-fit: contain` inside a fixed image box. Images must never resize the table or page.
- Give signatures and seals fixed print boxes and preserve aspect ratio. Use `mix-blend-mode: multiply` for seals where appropriate.
- Hide optional signatures/seals with `visibility: hidden`, not `display: none`, when their space must remain stable.
- Use text-measurement libraries such as Pretext only for wrap/overflow preflight. Browser/PDF rendering remains the final authority for tables, fonts, images, and pagination.

### 6. Keep preview and print coupled

The page node owns the physical dimensions and internal margins. Use a zero-margin `@page` rule and map the existing page node directly onto paper.

Mark non-document UI with `data-print="ignore"` and pages with `data-print="page"`. In a `sqlite-docs` resource pack, declare `contentSelector`, `pageSelector`, and `excludeSelectors` in `document-pack.json`; do not add pack-specific print branches to the host shell.

Treat mixed portrait/landscape documents cautiously. Chromium can ignore named page orientation in mixed jobs. Verify the actual PDF and, when required, export orientation groups separately and merge them.

### 7. Validate before handoff

Run the target repo's tests and production build. Then run:

```powershell
node "$HOME/.codex/skills/convert-word-to-a4-web/scripts/check_a4_pages.mjs" `
  --url "http://127.0.0.1:5173/path" `
  --selector "[data-print='page']" `
  --expected-pages 3 `
  --output "output/a4-check"
```

Compare the Word render, browser page screenshots, and printed PDF page by page. Page count, orientation, margins, text wrapping, borders, images, and blank pages are blocking checks. Do not declare completion from a passing build alone.

Read `references/validation.md` before final verification. For work in `sqlite-docs`, also read `references/sqlite-docs-history.md` to avoid repeating the failures already encountered in 报检、施工 and 一机一档 templates.

## Completion gate

Finish only when all applicable checks pass:

- Every source page appears exactly once and in the correct orientation.
- The browser preview and print PDF use the same content DOM.
- No page content exceeds its fixed page box.
- No placeholder delimiters or replacement whitespace remain after a value is filled.
- Tables preserve source column proportions, merged cells, borders, and row intent.
- Images and marks stay inside declared boxes without distortion.
- Missing data is visible during editing but does not leak debugging decoration into print.
- PDF page count matches the intended DOM page count, with no extra first, second, or trailing blank page.
- Resource-pack code remains isolated from the host shell when that architecture applies.


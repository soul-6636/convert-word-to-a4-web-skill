# Word to A4 Web Workflow

## Contents

1. Required inputs
2. Output routing
3. Source inventory
4. Layout specification
5. Template architecture
6. Implementation order
7. Data and assets
8. Iteration strategy
9. Handoff artifacts

## 1. Required inputs

Collect as many of these as exist:

- Original `.docx` file.
- PDF rendered by Word or LibreOffice.
- One PNG screenshot per source page at a consistent scale.
- Font files or confirmed installed font names.
- Placeholder list and sample populated values.
- Signature, seal, drawing, certificate, and photo assets.
- Expected page count and orientation sequence.
- Existing app/pack code that will host the document.

When only screenshots exist, state that font metrics, exact margins, and hidden Word properties are inferred. When the DOCX exists, inspect it before asking the user for measurements already stored in OOXML.

## 2. Output routing

### Standalone static document

Use for fast prototypes, a self-contained editor, or a local generation tool. Start from `assets/static-a4/` through `scaffold_a4_web.py`.

### Vue component

Use when the host already owns data loading, navigation, and printing. Start from `assets/vue-a4/`, then rename the root class to the final domain prefix.

### sqlite-docs resource pack

Use the formal repository standard:

1. Read `docs/document-pack-standard.md`.
2. Copy `document-packs/_template/`.
3. Define the document in `document-pack.json`.
4. Put business field calculation in `shared/fields.js`.
5. Put the document component in `documents/`.
6. Put all pack CSS in `client/styles.css` under a stable pack prefix.
7. Declare print selectors in the manifest.
8. Use fixtures and pack tests.

Do not add document-specific branches to `src/App.vue` or `server/index.js`.

## 3. Source inventory

Create a conversion work folder outside source assets, for example:

```text
work/word-to-a4/<document-id>/
  source.docx
  reference/
    source.pdf
    page-001.png
  analysis/
    layout-spec.json
    page-matrix.md
  qa/
    browser/
    diffs/
    document.pdf
```

Do not commit temporary renders or real signatures/seals unless repository policy explicitly allows it.

Render the Word document before implementation. Confirm:

- Total pages.
- Portrait/landscape order.
- Blank pages intentionally present in the source.
- Header/footer variants.
- Section breaks.
- Images that occupy a full attachment page.

Run `inspect_docx.py` and retain `layout-spec.json` as implementation evidence.

## 4. Layout specification

Build a page matrix with one row per rendered page:

| Page | Section | Orientation | Margins T/R/B/L | Header/Footer | Layout type | Main structures | Dynamic risk |
|---|---|---|---|---|---|---|---|
| 1 | 1 | Portrait | 20/20/20/20 mm | Header 15 mm | Fixed | Cover + fields | Long customer name |
| 2 | 1 | Portrait | 20/20/20/20 mm | Footer 12.5 mm | Table | 4-column table | Row wrapping |
| 3 | 2 | Landscape | 15/15/15/15 mm | None | Table | Wide checklist | Mixed print orientation |

Also record:

- Exact table grid widths and merged cells.
- Required versus minimum row heights.
- Paragraph style, size, spacing, indentation, alignment, and emphasis.
- Image and mark boxes in millimetres.
- Placeholders and maximum realistic value length.
- Which blocks may flow to another page.
- Which headings must stay with the following block.

Do not begin page-specific CSS until this matrix exists.

## 5. Template architecture

### Fixed pages

Use for forms, certificates, covers, signature pages, and dense tables whose page boundaries are part of the business document.

- Set exact page width and height.
- Put physical margins on the page node as padding.
- Use a stable table grid or CSS grid.
- Keep images inside fixed boxes.
- Treat overflow as a validation failure.

### Flow pages

Use for long narrative sections or a variable number of rows.

- Represent content as explicit blocks.
- Measure blocks after fonts load.
- Split tables by rows, not arbitrary text fragments.
- Repeat headers on continuation pages.
- Track `keepWithNext` and non-splittable blocks.
- Re-run pagination when fields affecting wrap change.

### Mixed documents

Use fixed pages for stable forms and measured flow only where content is genuinely variable. Do not force a whole 29-page document into one layout strategy.

## 6. Implementation order

Implement document-wide rules before individual pages:

1. Physical page and orientation classes.
2. Shared header/footer and page number.
3. Shared typography tokens.
4. Shared table tokens.
5. Document sections and page structure.
6. Field values and missing-value state.
7. Images and marks.
8. Page-specific exceptions.

Keep document tokens in CSS custom properties when useful:

```css
.inspection-form-root {
  --page-width: 210mm;
  --page-height: 297mm;
  --margin-top: 20mm;
  --body-font: 12pt;
  --table-border: 0.35mm;
}
```

Use table semantics for actual tables. Use CSS grid for visual form layouts that do not need row/column accessibility semantics. Avoid deeply nested arbitrary grids when the source is a normal Word table.

## 7. Data and assets

Build a stable document envelope:

```js
{
  source: { customer, order, device, certificate },
  placeholderMap: { 使用单位名称: '...', 设备编号: '...' },
  validation: { ok: false, missing: ['回执号'] },
  assets: { signatures: {}, seals: {}, drawings: {}, certificates: {} },
  state: { selectedDocuments: [], markPlacements: [] }
}
```

Rules:

- Compute business dates/numbers outside Vue markup.
- Show `【字段名】` only when missing; remove the entire delimiter and replacement whitespace when populated.
- Test values at realistic maximum lengths.
- Store private assets in runtime data, not source assets or Git.
- Use stable asset keys; tolerate legacy filename fallbacks only in the mapping layer.
- Use `object-fit: contain`; never stretch signatures, seals, or certificates.
- Keep original image files and normalized derivatives separate.

## 8. Iteration strategy

Avoid blind screenshot-by-screenshot tweaking:

1. Compare the whole page at 100% scale.
2. Correct page geometry first.
3. Correct the main grid second.
4. Correct typography families and spacing third.
5. Correct assets and isolated exceptions last.

Change shared rules when multiple pages drift in the same direction. Add a page-specific override only when the Word source itself differs.

Lock an accepted page as a baseline. Later work must not change it unless the user explicitly reopens that page. Keep screenshots or visual tests for the locked page.

Use a dedicated document test route with:

- Device/data selection.
- Document selection.
- Current page and total page count.
- 100% zoom and optional fit-to-width.
- Print/PDF action that uses the production print path.
- Optional margin/debug outlines hidden from print.

## 9. Handoff artifacts

Deliver or retain:

- Editable template source.
- Field-mapping module and required-field list.
- Scoped print CSS.
- `layout-spec.json` or equivalent page matrix.
- Browser screenshots and generated PDF.
- Automated report from `check_a4_pages.mjs`.
- Test/build results.
- Known limitations, especially font availability or mixed-orientation export.


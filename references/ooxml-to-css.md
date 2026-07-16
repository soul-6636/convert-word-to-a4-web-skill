# OOXML to CSS Mapping

Use this reference with `layout-spec.json`. Word's rendered pagination is not fully encoded in OOXML; always verify against a real render.

## Units

| Word value | Meaning | CSS translation |
|---|---|---|
| 1 twip | 1/1440 inch | `mm = twips × 25.4 / 1440` |
| 1 half-point | 0.5 pt | `pt = value / 2` |
| 1 EMU | 1/914400 inch | `mm = EMU / 36000` |
| Border `w:sz` | eighth-points | `pt = value / 8` |
| Percentage width | fiftieths of a percent | `% = value / 50` |

Prefer source units: `mm` for paper geometry and placement; `pt` for font size, paragraph spacing, and border weight.

## Sections and pages

| OOXML | Meaning | Web implementation |
|---|---|---|
| `w:pgSz` | Paper width/height/orientation | Page class width/height in `mm` |
| `w:pgMar` | Top/right/bottom/left plus header/footer distances | Page padding plus absolutely positioned header/footer |
| `w:type` inside `sectPr` | Section break | New page/orientation group |
| `w:titlePg` | Different first-page header/footer | First-page class or header variant |
| Header/footer relationships | Header/footer parts | Shared component with section variant |

Do not apply both browser print margins and page padding. Use `@page { margin: 0 }`; let the page node own the Word margins.

## Paragraphs

| OOXML | CSS |
|---|---|
| `w:jc` | `text-align` |
| `w:spacing before/after` | `margin-block-start/end` in `pt` |
| `w:spacing lineRule=auto` | `line-height = line / 240` |
| `w:spacing lineRule=exact` | exact line-height in `pt` |
| `w:ind firstLine` | `text-indent` in `mm` |
| `w:ind left/right` | paragraph inline margins/padding |
| `w:keepNext` | keep heading with next block in pagination model |
| `w:keepLines` | mark block non-splittable |
| `w:pageBreakBefore` | force new web page before block |
| `w:tabs` | explicit grid/inline slots; avoid repeated spaces |

Word character-based indentation such as `firstLineChars` should become `em` only after confirming the active font. Physical indents stored in twips should remain `mm`.

## Runs and fonts

| OOXML | CSS |
|---|---|
| `w:rFonts eastAsia` | First CJK font-family candidate |
| `w:rFonts ascii/hAnsi` | Latin font-family candidates |
| `w:sz` | `font-size` in `pt` |
| `w:b`, `w:i`, `w:u` | weight/style/text decoration |
| `w:spacing` | `letter-spacing` in `pt` |
| `w:position` | relative vertical offset; use sparingly |
| `w:color`, `w:highlight`, `w:shd` | text/background color |

Browser font substitution changes line breaks. Confirm the actual font is available before tuning widths. Chinese font names often need fallbacks, for example:

```css
font-family: "FangSong_GB2312", FangSong, "仿宋", serif;
```

Do not fake a missing typeface by adjusting every row. Resolve the font first. Where a legacy Chinese font does not render `font-weight` visibly, use a narrowly scoped stroke only after confirming it matches print:

```css
font-synthesis: none;
-webkit-text-stroke: 0.5px currentColor;
```

## Tables

| OOXML | CSS/HTML |
|---|---|
| `w:tblGrid/w:gridCol` | `<colgroup>` widths |
| `w:tblW` | table width |
| `w:tblLayout fixed` | `table-layout: fixed` |
| `w:trHeight hRule=exact` | fixed row height |
| `w:trHeight hRule=atLeast` | `min-height` intent; table rows may need cell wrappers |
| `w:gridSpan` | `colspan` |
| `w:vMerge restart/continue` | `rowspan` computed across rows |
| `w:tcMar` / `w:tblCellMar` | cell padding |
| `w:tcBorders` / `w:tblBorders` | scoped border rules |
| `w:vAlign` | `vertical-align` |
| `w:noWrap` | `white-space: nowrap` only when source requires it |
| `w:tblHeader` | repeated header row during manual pagination |
| `w:cantSplit` | do not split row across pages |

Normalize grid widths to percentages when the page content width changes proportionally. Keep millimetres when columns represent fixed form geometry. Prefer `<colgroup>` over per-cell width declarations.

Do not use `min-height` on the A4 page when exact pagination matters; a page that grows beyond 297 mm can create an extra PDF page. Use exact height and detect overflow.

## Drawings and images

| OOXML | Web implementation |
|---|---|
| `wp:inline` | In-flow image box |
| `wp:anchor` | Positioned element relative to page/paragraph/cell |
| `wp:extent` | Fixed width/height in `mm` |
| `wp:positionH/V` | `left/top` placement based on the declared reference |
| `wp:wrap*` | Decide whether text flows or the image is isolated |
| `a:blip r:embed` | Relationship to `word/media/*` |

Use a fixed box plus `object-fit: contain`. For full-page certificates, reserve one explicit page and size the image within its printable box. Do not let an inserted image alter table dimensions.

## Placeholders

Word placeholders are often split across runs. Extract and replace at the logical paragraph/cell text level, not by matching one run. Preserve surrounding punctuation intentionally.

Correct behavior:

- Missing: `设备编号：【设备编号】`
- Populated: `设备编号：LH260525-052`

Incorrect behavior:

- Populated: `设备编号：LH260525-052【】`
- Populated: `设备编号：LH260525-052   ` where placeholder spaces remain

## Unsupported assumptions

- OOXML section count is not page count.
- Automatic Word line/page breaks cannot be reproduced without font and renderer parity.
- Floating shapes, text boxes, SmartArt, equations, and charts may require special extraction or raster assets.
- Named CSS `@page` rules do not guarantee correct mixed orientation in Chromium.


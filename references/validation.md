# A4 Web Validation

## Validation layers

### 1. Static checks

- Parse generated data and manifests.
- Run syntax/type checks.
- Run field-mapping and required-field tests.
- Run the repository's full test command and production build.
- Confirm resource-pack selectors and stable class prefixes.

### 2. DOM checks

Run `check_a4_pages.mjs` against the production document route. It checks:

- Page selector count.
- A4 physical width/height at 96 CSS px per inch.
- Horizontal/vertical scroll overflow.
- Browser console errors.
- Per-page screenshots.
- Generated PDF and PDF page count when `pdfjs-dist` is available.

Check the report rather than trusting the command exit code alone. A fixed page with `overflow: hidden` can visually clip content; inspect screenshots too.

### 3. Visual comparison

Compare each reference Word page with the corresponding browser screenshot at the same aspect ratio.

Check in this order:

1. Page size and orientation.
2. Printable margin rectangle.
3. Header/footer and page number.
4. Main table/grid lines.
5. Typography and wrapping.
6. Images, signatures, and seals.
7. Fine spacing.

Use overlays or image diffs when available. A pixel-perfect diff is not always possible across Word and Chromium because glyph rasterization differs; geometry, wrapping, borders, and asset placement must still align.

### 4. Print/PDF checks

- Print through the same route and DOM used in production.
- Use `printBackground: true` and `preferCSSPageSize: true` for automated PDF.
- Compare DOM page count to PDF page count with PDF.js.
- Inspect the first, second, orientation transition, and last page even when counts match.
- Verify there is no browser-added header/footer or nonzero print margin.

## Regression matrix

Test at least:

| Data case | Why |
|---|---|
| Normal populated record | Baseline fidelity |
| Missing required fields | Placeholder/validation behavior |
| Long company and address values | Wrapping and row growth |
| Maximum table rows/personnel | Pagination |
| All signatures/seals visible | Mark placement and overlap |
| Marks hidden | Layout stability via `visibility: hidden` |
| Single document print | Extra blank pages and boundary selection |
| All documents print | Page-break composition |
| Production build | Asset paths and scoped CSS |

## Failure diagnosis

| Symptom | Likely cause | First check |
|---|---|---|
| Preview correct, print old/different | Separate print DOM or stale print selector/style | Confirm print boundary points to current page DOM |
| Extra second and trailing pages | Preview padding, page gap, min-height, or forced break survives print | Clear print root padding/gap and inspect container before page CSS |
| One extra page per A4 node | Page is slightly taller than paper | Exact `height: 297mm`, `box-sizing: border-box`, zero `@page` margin |
| Content disappears in print | Print rule hides ancestor or clips scaled content | Inspect print computed styles and exclude selectors |
| Image pushes table off page | Intrinsic image size participates in layout | Fixed image box with hidden overflow and `object-fit: contain` |
| Signature/seal hiding changes pagination | `display: none` removed occupied space | Use `visibility: hidden` |
| Chinese bold has no visual change | Font lacks/ignores requested weight | Confirm font; then scoped stroke if validated |
| Filled placeholder leaves brackets/gap | Replacement happened per run or preserved placeholder spacing | Replace logical field token as one unit |
| Text wraps differently from Word | Missing font, wrong content width, or letter spacing | Verify font load and page/table geometry before shrinking text |
| Landscape page prints portrait | Chromium mixed-orientation limitation | Export orientation groups separately and merge PDFs |

## Acceptance evidence

Record:

- Source page count and orientation sequence.
- DOM page count.
- PDF page count.
- Screenshot directory.
- PDF path.
- Test/build command results.
- Any pages that intentionally differ from Word and why.

Do not close a conversion with only “build passed.” Visual and PDF evidence are required.


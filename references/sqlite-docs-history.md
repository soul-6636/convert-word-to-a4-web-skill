# sqlite-docs A4 Conversion Lessons

## Search scope

The skill was distilled on 2026-07-16 from all locally discoverable Codex history sources on this machine:

- `C:\Users\Administrator\.codex\sessions`
- `C:\Users\Administrator\.codex\archived_sessions`
- `C:\Users\Administrator\.codex\session_index.jsonl`
- `sqlite-docs\output\conversation-restore\raw-jsonl`
- `sqlite-docs\output\conversation-restore\threads`

The inventory contained 103 raw JSONL files, 78 unique tasks after ID deduplication, and 46 keyword-matching tasks. The table below contains the core evidence chain rather than every incidental match.

## Core sessions

| Date | Thread | Main lesson |
|---|---|---|
| 2026-05-16 | `019e2e20-50e4-77c2-8e5e-3d12b1310736` IQC/OMOF groundwork | The first welding-card HTML was built through dozens of manual row/column percentages. It proved the need to extract table geometry first. Images must stay inside fixed cells; signatures and full-page certificate attachments need explicit boxes/pages. Preview and print must share one DOM. |
| 2026-05-28 | `019e6c07-2de4-7f13-9db1-6c171595f658` 报检资料 01-04 | Established the data envelope and fixed-template strategy. Doc01 became a locked baseline; doc02 exposed placeholder bracket/space bugs; doc03 exposed preview/print divergence; doc04 exposed CJK font-weight and large multi-page maintenance problems. |
| 2026-05-27/29 | `019e681a-3efc-7041-9797-5d6530b3feec` doc04 layout | Debug margin outlines were useful. All 27 pages needed explicit portrait rules, and wide tables sometimes intentionally exceeded the nominal text rectangle while page margins remained fixed. |
| 2026-06-04 | `019e900a-ceaf-7b13-94cb-52794e469043` doc05 29-page refinement | The clearest example of the slow path: page-by-page letter spacing, line spacing, row height, orientation, and table tweaks across many days. The user rejected using screenshots as page backgrounds and requested a dedicated full-size test route. This motivated automated extraction, page matrices, and baseline locking. |
| 2026-06-11 | `019eb425-b322-70c2-a3fa-45de1dfbc06a` / `019eb467-2adf-7940-872b-93295f511092` marks | Signatures and seals are runtime assets with fixed print placement. Seals use multiply blending rather than lowered opacity. Positioning is measured, not allowed to change document flow. |
| 2026-06-15 | `019eca41-e2b7-7951-8918-7d71a969e837` one-machine-one-file integration | OMOF data includes subjective/manual values and device-specific drawings; templates must accept resource state and assets instead of assuming every value comes from the main business tables. |
| 2026-06-18 | `019ed8b6-1e3e-74c1-bc55-74fd3d7a991e` blank-page fix | Single-document print gained second/trailing blank pages because screen preview padding and sizing survived at the embedded root. Clearing root print spacing fixed it; DOM page count versus PDF page count was the decisive regression check. |
| 2026-06-23 | `019ef363-169b-7943-ba22-964bb9edc159` / `019ef380-d27b-7e43-9fde-f2c7fcf49807` 施工资料 | Reused the report-document test route, but again began from page screenshots and manual font/spacing declarations. Construction safety content later required measured block/row pagination rather than fixed screenshots. |
| 2026-06-24 | `019ef848-cd94-7292-b73d-be0cf7e5a771` report fixes | Preview updates did not initially reach print. It reinforced that printing must target current production DOM/style paths. The same thread also showed that data rules such as dates must be traced to upstream fields rather than inferred from labels. |
| 2026-06-25/28 | `019efd6a-54b1-7103-9cf5-fba17ca0eb74` / `019f0d52-85e7-79f2-a8d6-322690b5147d` resource-pack standard | Final architecture: host shell provides generic runtime capabilities; each pack owns fields, documents, styles, state, assets, validation, and print boundaries. |
| 2026-07-08 | `019f3f62-5e3d-7fd1-9152-2412ab728f1f` stable names | Template CSS must use final semantic prefixes, not temporary `next`, `test`, or `temp` class names. |
| 2026-07-16 | `019f6897-b209-7c83-ac4b-e89af5bc5782` shared documents | Shared 01/02 templates can be reused without coupling the running pack to another pack's enabled state. Shared code/assets need explicit, resilient ownership. |

## Proven rules

1. Treat the DOCX plus its Word render as source truth; screenshots alone are insufficient.
2. Never use page screenshots as final backgrounds when editable HTML is required.
3. Extract page and table geometry before CSS refinement.
4. Put page dimensions and margins on the page node; use zero print margin.
5. Use the same DOM for preview and print.
6. Use a dedicated full-size test route with page count, 100% view, print, and temporary margin outlines.
7. Separate field mapping and validation from document markup.
8. Keep inserted images inside fixed boxes so intrinsic size cannot change pagination.
9. Preserve mark space with `visibility: hidden`; use multiply blending for seals.
10. Compare DOM and PDF page counts for single-document and all-document print flows.
11. Lock accepted pages and protect them with screenshots/tests before working on later pages.
12. In `sqlite-docs`, implement new work as `document-pack/v1` rather than growing host-shell branches.

## Current reference implementation

When the checkout is `D:\Users\Administrator\Documents\Project\sqlite-docs`, inspect these current files before implementing:

- `docs/document-pack-standard.md`
- `document-packs/_template/`
- `document-packs/inspection-docs-next/`
- `document-packs/construction-docs-next/`
- `document-packs/construction-docs-next/documents/03-safety.vue` for measured block/row pagination
- `document-packs/machine-file-next/client/styles.css` for mixed orientation caveats
- `src/components/DocumentPackageWorkspace.vue` for the host contract

Use current code as the final authority when it differs from an older session.


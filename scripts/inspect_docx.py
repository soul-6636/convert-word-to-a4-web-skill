#!/usr/bin/env python3
"""Extract WordprocessingML geometry and formatting into a reusable JSON spec.

The script intentionally uses only the Python standard library. It does not try to
render DOCX or calculate Word's final pagination; it exposes the measurements and
structure needed before rebuilding a document as HTML/CSS.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def qn(prefix: str, name: str) -> str:
    return f"{{{NS[prefix]}}}{name}"


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def attr(element: ET.Element | None, prefix: str, name: str) -> str | None:
    if element is None:
        return None
    return element.get(qn(prefix, name))


def first(element: ET.Element | None, path: str) -> ET.Element | None:
    if element is None:
        return None
    return element.find(path, NS)


def round_number(value: float | None, digits: int = 3) -> float | None:
    return None if value is None else round(value, digits)


def number(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def twips_to_mm(value: str | None) -> float | None:
    parsed = number(value)
    return round_number(parsed * 25.4 / 1440.0) if parsed is not None else None


def half_points_to_pt(value: str | None) -> float | None:
    parsed = number(value)
    return round_number(parsed / 2.0) if parsed is not None else None


def emu_to_mm(value: str | None) -> float | None:
    parsed = number(value)
    return round_number(parsed / 36000.0) if parsed is not None else None


def on_off(element: ET.Element | None) -> bool | None:
    if element is None:
        return None
    value = attr(element, "w", "val")
    if value is None:
        return True
    return value.lower() not in {"0", "false", "off", "no"}


def compact(data: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value not in (None, {}, [], "")}


def read_dimension(element: ET.Element | None) -> dict[str, Any]:
    if element is None:
        return {}
    value = attr(element, "w", "w")
    kind = attr(element, "w", "type") or "dxa"
    result: dict[str, Any] = {"type": kind, "raw": value}
    if kind == "dxa":
        result["mm"] = twips_to_mm(value)
    elif kind == "pct" and number(value) is not None:
        result["percent"] = round_number(number(value) / 50.0)
    return compact(result)


def read_spacing(element: ET.Element | None) -> dict[str, Any]:
    if element is None:
        return {}
    line = attr(element, "w", "line")
    line_rule = attr(element, "w", "lineRule") or "auto"
    parsed_line = number(line)
    result = {
        "before_pt": round_number((number(attr(element, "w", "before")) or 0) / 20.0),
        "after_pt": round_number((number(attr(element, "w", "after")) or 0) / 20.0),
        "before_lines": attr(element, "w", "beforeLines"),
        "after_lines": attr(element, "w", "afterLines"),
        "line_rule": line_rule,
        "line_raw": line,
        "line_pt": round_number(parsed_line / 20.0)
        if parsed_line is not None and line_rule in {"exact", "atLeast"}
        else None,
        "line_multiple": round_number(parsed_line / 240.0)
        if parsed_line is not None and line_rule == "auto"
        else None,
        "contextual_spacing": on_off(first(element, "w:contextualSpacing")),
    }
    return compact(result)


def read_indentation(element: ET.Element | None) -> dict[str, Any]:
    if element is None:
        return {}
    result = {}
    for key in ("left", "right", "start", "end", "firstLine", "hanging"):
        value = attr(element, "w", key)
        if value is not None:
            result[f"{key}_mm"] = twips_to_mm(value)
    for key in ("leftChars", "rightChars", "firstLineChars", "hangingChars"):
        value = attr(element, "w", key)
        if value is not None:
            result[key] = number(value)
    return compact(result)


def read_run_properties(rpr: ET.Element | None) -> dict[str, Any]:
    if rpr is None:
        return {}
    fonts = first(rpr, "w:rFonts")
    color = first(rpr, "w:color")
    shading = first(rpr, "w:shd")
    position = first(rpr, "w:position")
    result = {
        "fonts": compact(
            {
                "ascii": attr(fonts, "w", "ascii"),
                "hansi": attr(fonts, "w", "hAnsi"),
                "east_asia": attr(fonts, "w", "eastAsia"),
                "complex_script": attr(fonts, "w", "cs"),
                "ascii_theme": attr(fonts, "w", "asciiTheme"),
                "east_asia_theme": attr(fonts, "w", "eastAsiaTheme"),
            }
        ),
        "size_pt": half_points_to_pt(attr(first(rpr, "w:sz"), "w", "val")),
        "complex_size_pt": half_points_to_pt(attr(first(rpr, "w:szCs"), "w", "val")),
        "bold": on_off(first(rpr, "w:b")),
        "italic": on_off(first(rpr, "w:i")),
        "caps": on_off(first(rpr, "w:caps")),
        "small_caps": on_off(first(rpr, "w:smallCaps")),
        "strike": on_off(first(rpr, "w:strike")),
        "underline": attr(first(rpr, "w:u"), "w", "val"),
        "color": attr(color, "w", "val"),
        "highlight": attr(first(rpr, "w:highlight"), "w", "val"),
        "shading": compact(
            {
                "fill": attr(shading, "w", "fill"),
                "color": attr(shading, "w", "color"),
                "pattern": attr(shading, "w", "val"),
            }
        ),
        "character_spacing_pt": round_number(
            (number(attr(first(rpr, "w:spacing"), "w", "val")) or 0) / 20.0
        )
        if first(rpr, "w:spacing") is not None
        else None,
        "position_pt": round_number((number(attr(position, "w", "val")) or 0) / 2.0)
        if position is not None
        else None,
        "vertical_align": attr(first(rpr, "w:vertAlign"), "w", "val"),
        "language": attr(first(rpr, "w:lang"), "w", "eastAsia")
        or attr(first(rpr, "w:lang"), "w", "val"),
    }
    return compact(result)


def read_paragraph_properties(ppr: ET.Element | None) -> dict[str, Any]:
    if ppr is None:
        return {}
    tabs = []
    tabs_node = first(ppr, "w:tabs")
    if tabs_node is not None:
        for tab in tabs_node.findall("w:tab", NS):
            tabs.append(
                compact(
                    {
                        "alignment": attr(tab, "w", "val"),
                        "leader": attr(tab, "w", "leader"),
                        "position_mm": twips_to_mm(attr(tab, "w", "pos")),
                    }
                )
            )
    result = {
        "style_id": attr(first(ppr, "w:pStyle"), "w", "val"),
        "alignment": attr(first(ppr, "w:jc"), "w", "val"),
        "spacing": read_spacing(first(ppr, "w:spacing")),
        "indentation": read_indentation(first(ppr, "w:ind")),
        "keep_next": on_off(first(ppr, "w:keepNext")),
        "keep_lines": on_off(first(ppr, "w:keepLines")),
        "page_break_before": on_off(first(ppr, "w:pageBreakBefore")),
        "widow_control": on_off(first(ppr, "w:widowControl")),
        "outline_level": attr(first(ppr, "w:outlineLvl"), "w", "val"),
        "tabs": tabs,
        "run_defaults": read_run_properties(first(ppr, "w:rPr")),
    }
    return compact(result)


def paragraph_text(paragraph: ET.Element) -> str:
    chunks: list[str] = []
    for node in paragraph.iter():
        name = local_name(node.tag)
        if name == "t":
            chunks.append(node.text or "")
        elif name == "tab":
            chunks.append("\t")
        elif name in {"br", "cr"}:
            chunks.append("\n")
        elif name == "noBreakHyphen":
            chunks.append("‑")
    return "".join(chunks)


def read_borders(parent: ET.Element | None, path: str) -> dict[str, Any]:
    borders = first(parent, path)
    if borders is None:
        return {}
    result = {}
    for border in list(borders):
        result[local_name(border.tag)] = compact(
            {
                "style": attr(border, "w", "val"),
                "size_eighth_pt": number(attr(border, "w", "sz")),
                "color": attr(border, "w", "color"),
                "space_pt": number(attr(border, "w", "space")),
            }
        )
    return result


def read_cell_margins(parent: ET.Element | None, path: str) -> dict[str, Any]:
    margins = first(parent, path)
    if margins is None:
        return {}
    result = {}
    for side in list(margins):
        result[local_name(side.tag)] = read_dimension(side)
    return result


def read_relationships(archive: zipfile.ZipFile, name: str) -> dict[str, dict[str, str]]:
    if name not in archive.namelist():
        return {}
    root = ET.fromstring(archive.read(name))
    relationships = {}
    for relation in root.findall("pr:Relationship", NS):
        relationships[relation.get("Id", "")] = compact(
            {
                "target": relation.get("Target"),
                "type": relation.get("Type"),
                "mode": relation.get("TargetMode"),
            }
        )
    return relationships


def read_drawings(paragraph: ET.Element, relationships: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    drawings = []
    for mode in ("inline", "anchor"):
        for drawing in paragraph.findall(f".//wp:{mode}", NS):
            extent = first(drawing, "wp:extent")
            doc_pr = first(drawing, "wp:docPr")
            blip = first(drawing, ".//a:blip")
            relation_id = attr(blip, "r", "embed") or attr(blip, "r", "link")
            position: dict[str, Any] = {}
            for axis in ("H", "V"):
                node = first(drawing, f"wp:position{axis}")
                if node is None:
                    continue
                position[axis.lower()] = compact(
                    {
                        "relative_from": node.get("relativeFrom"),
                        "offset_mm": emu_to_mm(
                            first(node, "wp:posOffset").text if first(node, "wp:posOffset") is not None else None
                        ),
                        "align": first(node, "wp:align").text if first(node, "wp:align") is not None else None,
                    }
                )
            wrap = None
            for child in list(drawing):
                if local_name(child.tag).startswith("wrap"):
                    wrap = local_name(child.tag)
                    break
            drawings.append(
                compact(
                    {
                        "mode": mode,
                        "name": doc_pr.get("name") if doc_pr is not None else None,
                        "description": doc_pr.get("descr") if doc_pr is not None else None,
                        "relation_id": relation_id,
                        "target": relationships.get(relation_id or "", {}).get("target"),
                        "width_mm": emu_to_mm(extent.get("cx") if extent is not None else None),
                        "height_mm": emu_to_mm(extent.get("cy") if extent is not None else None),
                        "position": position,
                        "wrap": wrap,
                        "behind_doc": drawing.get("behindDoc"),
                        "allow_overlap": drawing.get("allowOverlap"),
                        "layout_in_cell": drawing.get("layoutInCell"),
                    }
                )
            )
    return drawings


def read_paragraph(paragraph: ET.Element, relationships: dict[str, dict[str, str]]) -> dict[str, Any]:
    runs = []
    for run in paragraph.findall(".//w:r", NS):
        text = paragraph_text(run)
        properties = read_run_properties(first(run, "w:rPr"))
        if text or properties:
            runs.append(compact({"text": text, "properties": properties}))
    return compact(
        {
            "text": paragraph_text(paragraph),
            "properties": read_paragraph_properties(first(paragraph, "w:pPr")),
            "runs": runs,
            "drawings": read_drawings(paragraph, relationships),
        }
    )


def read_table(table: ET.Element, relationships: dict[str, dict[str, str]]) -> dict[str, Any]:
    tbl_pr = first(table, "w:tblPr")
    grid = first(table, "w:tblGrid")
    rows = []
    for row_index, row in enumerate(table.findall("w:tr", NS), 1):
        tr_pr = first(row, "w:trPr")
        height = first(tr_pr, "w:trHeight")
        cells = []
        for cell_index, cell in enumerate(row.findall("w:tc", NS), 1):
            tc_pr = first(cell, "w:tcPr")
            merge = first(tc_pr, "w:vMerge")
            shading = first(tc_pr, "w:shd")
            paragraphs = [read_paragraph(p, relationships) for p in cell.findall("w:p", NS)]
            cells.append(
                compact(
                    {
                        "index": cell_index,
                        "text": "\n".join(p.get("text", "") for p in paragraphs),
                        "width": read_dimension(first(tc_pr, "w:tcW")),
                        "grid_span": number(attr(first(tc_pr, "w:gridSpan"), "w", "val")),
                        "vertical_merge": attr(merge, "w", "val") or ("continue" if merge is not None else None),
                        "vertical_align": attr(first(tc_pr, "w:vAlign"), "w", "val"),
                        "text_direction": attr(first(tc_pr, "w:textDirection"), "w", "val"),
                        "no_wrap": on_off(first(tc_pr, "w:noWrap")),
                        "fit_text": on_off(first(tc_pr, "w:tcFitText")),
                        "margins": read_cell_margins(tc_pr, "w:tcMar"),
                        "borders": read_borders(tc_pr, "w:tcBorders"),
                        "shading": compact(
                            {
                                "fill": attr(shading, "w", "fill"),
                                "color": attr(shading, "w", "color"),
                                "pattern": attr(shading, "w", "val"),
                            }
                        ),
                        "paragraphs": paragraphs,
                    }
                )
            )
        rows.append(
            compact(
                {
                    "index": row_index,
                    "height_mm": twips_to_mm(attr(height, "w", "val")),
                    "height_rule": attr(height, "w", "hRule"),
                    "cant_split": on_off(first(tr_pr, "w:cantSplit")),
                    "repeat_header": on_off(first(tr_pr, "w:tblHeader")),
                    "cells": cells,
                }
            )
        )
    grid_columns = []
    if grid is not None:
        for column in grid.findall("w:gridCol", NS):
            grid_columns.append(twips_to_mm(attr(column, "w", "w")))
    return compact(
        {
            "style_id": attr(first(tbl_pr, "w:tblStyle"), "w", "val"),
            "width": read_dimension(first(tbl_pr, "w:tblW")),
            "alignment": attr(first(tbl_pr, "w:jc"), "w", "val"),
            "indent_mm": twips_to_mm(attr(first(tbl_pr, "w:tblInd"), "w", "w")),
            "layout": attr(first(tbl_pr, "w:tblLayout"), "w", "type"),
            "cell_spacing": read_dimension(first(tbl_pr, "w:tblCellSpacing")),
            "cell_margins": read_cell_margins(tbl_pr, "w:tblCellMar"),
            "borders": read_borders(tbl_pr, "w:tblBorders"),
            "grid_columns_mm": grid_columns,
            "row_count": len(rows),
            "rows": rows,
        }
    )


def read_section(section: ET.Element, index: int) -> dict[str, Any]:
    page_size = first(section, "w:pgSz")
    margins = first(section, "w:pgMar")
    columns = first(section, "w:cols")
    page_width = twips_to_mm(attr(page_size, "w", "w"))
    page_height = twips_to_mm(attr(page_size, "w", "h"))
    orientation = attr(page_size, "w", "orient")
    if not orientation and page_width and page_height:
        orientation = "landscape" if page_width > page_height else "portrait"
    headers = []
    footers = []
    for reference in section.findall("w:headerReference", NS):
        headers.append({"type": attr(reference, "w", "type"), "relation_id": attr(reference, "r", "id")})
    for reference in section.findall("w:footerReference", NS):
        footers.append({"type": attr(reference, "w", "type"), "relation_id": attr(reference, "r", "id")})
    return compact(
        {
            "index": index,
            "break_type": attr(first(section, "w:type"), "w", "val") or "nextPage",
            "orientation": orientation,
            "page_width_mm": page_width,
            "page_height_mm": page_height,
            "margins_mm": compact(
                {
                    "top": twips_to_mm(attr(margins, "w", "top")),
                    "right": twips_to_mm(attr(margins, "w", "right")),
                    "bottom": twips_to_mm(attr(margins, "w", "bottom")),
                    "left": twips_to_mm(attr(margins, "w", "left")),
                    "header": twips_to_mm(attr(margins, "w", "header")),
                    "footer": twips_to_mm(attr(margins, "w", "footer")),
                    "gutter": twips_to_mm(attr(margins, "w", "gutter")),
                }
            ),
            "columns": compact(
                {
                    "count": number(attr(columns, "w", "num")) or 1,
                    "spacing_mm": twips_to_mm(attr(columns, "w", "space")),
                    "equal_width": attr(columns, "w", "equalWidth"),
                }
            ),
            "headers": headers,
            "footers": footers,
            "title_page": on_off(first(section, "w:titlePg")),
            "different_odd_even": on_off(first(section, "w:evenAndOddHeaders")),
        }
    )


def read_styles(archive: zipfile.ZipFile) -> dict[str, Any]:
    name = "word/styles.xml"
    if name not in archive.namelist():
        return {}
    root = ET.fromstring(archive.read(name))
    styles = []
    for style in root.findall("w:style", NS):
        styles.append(
            compact(
                {
                    "id": attr(style, "w", "styleId"),
                    "type": attr(style, "w", "type"),
                    "name": attr(first(style, "w:name"), "w", "val"),
                    "based_on": attr(first(style, "w:basedOn"), "w", "val"),
                    "next": attr(first(style, "w:next"), "w", "val"),
                    "linked": attr(first(style, "w:link"), "w", "val"),
                    "is_default": attr(style, "w", "default"),
                    "paragraph": read_paragraph_properties(first(style, "w:pPr")),
                    "run": read_run_properties(first(style, "w:rPr")),
                }
            )
        )
    defaults = first(root, "w:docDefaults")
    return {
        "defaults": compact(
            {
                "paragraph": read_paragraph_properties(first(defaults, "w:pPrDefault/w:pPr")),
                "run": read_run_properties(first(defaults, "w:rPrDefault/w:rPr")),
            }
        ),
        "items": styles,
    }


def summarize_part(archive: zipfile.ZipFile, name: str) -> dict[str, Any]:
    root = ET.fromstring(archive.read(name))
    paragraphs = [paragraph_text(p) for p in root.findall(".//w:p", NS)]
    return compact(
        {
            "part": name,
            "paragraphs": paragraphs,
            "table_count": len(root.findall(".//w:tbl", NS)),
        }
    )


def inspect_docx(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        required = "word/document.xml"
        if required not in archive.namelist():
            raise ValueError("DOCX does not contain word/document.xml")
        document = ET.fromstring(archive.read(required))
        body = first(document, "w:body")
        if body is None:
            raise ValueError("DOCX document body is missing")
        relationships = read_relationships(archive, "word/_rels/document.xml.rels")
        blocks = []
        paragraph_count = 0
        table_count = 0
        drawing_count = 0
        document_text: list[str] = []
        for child in list(body):
            name = local_name(child.tag)
            if name == "p":
                paragraph_count += 1
                value = read_paragraph(child, relationships)
                drawing_count += len(value.get("drawings", []))
                document_text.append(value.get("text", ""))
                blocks.append({"type": "paragraph", "index": paragraph_count, "value": value})
            elif name == "tbl":
                table_count += 1
                value = read_table(child, relationships)
                for row in value.get("rows", []):
                    for cell in row.get("cells", []):
                        document_text.append(cell.get("text", ""))
                        for paragraph in cell.get("paragraphs", []):
                            drawing_count += len(paragraph.get("drawings", []))
                blocks.append({"type": "table", "index": table_count, "value": value})
        sections = [read_section(node, index) for index, node in enumerate(document.findall(".//w:sectPr", NS), 1)]
        header_footer_parts = []
        for name in archive.namelist():
            if re.fullmatch(r"word/(header|footer)\d+\.xml", name):
                part = summarize_part(archive, name)
                header_footer_parts.append(part)
                document_text.extend(part.get("paragraphs", []))
        joined_text = "\n".join(document_text)
        placeholders = sorted(
            set(
                re.findall(r"【[^】\r\n]+】|\{\{[^{}\r\n]+\}\}|\$\{[^{}\r\n]+\}", joined_text)
            )
        )
        media = []
        for name in archive.namelist():
            if name.startswith("word/media/") and not name.endswith("/"):
                info = archive.getinfo(name)
                media.append({"part": name, "bytes": info.file_size})
        return {
            "source": str(path.resolve()),
            "note": "OOXML does not store final rendered page breaks. Render the DOCX and verify page-by-page.",
            "summary": {
                "paragraph_count": paragraph_count,
                "table_count": table_count,
                "section_count": len(sections),
                "drawing_count": drawing_count,
                "media_count": len(media),
                "placeholder_count": len(placeholders),
            },
            "sections": sections,
            "placeholders": placeholders,
            "header_footer_parts": header_footer_parts,
            "styles": read_styles(archive),
            "relationships": relationships,
            "media": media,
            "blocks": blocks,
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Source .docx file")
    parser.add_argument("--output", type=Path, help="Write JSON to this path; stdout when omitted")
    parser.add_argument("--compact", action="store_true", help="Write compact JSON")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.input.is_file():
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 2
    if args.input.suffix.lower() != ".docx":
        print("Input must be a .docx file", file=sys.stderr)
        return 2
    try:
        result = inspect_docx(args.input)
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError) as exc:
        print(f"Unable to inspect DOCX: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(
        result,
        ensure_ascii=False,
        indent=None if args.compact else 2,
        separators=(",", ":") if args.compact else None,
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        summary = result["summary"]
        print(
            f"Wrote {args.output} "
            f"({summary['paragraph_count']} paragraphs, {summary['table_count']} tables, "
            f"{summary['section_count']} sections, {summary['placeholder_count']} placeholders)"
        )
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


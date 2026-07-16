#!/usr/bin/env python3
"""Copy the bundled static or Vue A4 document skeleton into a target directory."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


TEXT_SUFFIXES = {".html", ".css", ".js", ".mjs", ".vue", ".json", ".md"}


def static_pages(count: int) -> str:
    pages = []
    for index in range(1, count + 1):
        pages.append(
            f'''    <article class="a4-page" data-print="page" data-page="{index}">
      <header class="a4-page__header">__TITLE__</header>
      <div class="a4-page__content">
        <h1>__TITLE__</h1>
        <p class="a4-placeholder">第 {index} 页：根据 layout-spec.json 重建内容。</p>
      </div>
      <footer class="a4-page__footer">第 {index} 页 / 共 __PAGE_COUNT__ 页</footer>
    </article>'''
        )
    return "\n".join(pages)


def copy_template(mode: str, destination: Path, title: str, pages: int, force: bool) -> None:
    skill_root = Path(__file__).resolve().parent.parent
    source = skill_root / "assets" / ("static-a4" if mode == "static" else "vue-a4")
    if not source.is_dir():
        raise FileNotFoundError(f"Bundled template is missing: {source}")
    if destination.exists():
        if not force:
            raise FileExistsError(f"Destination already exists: {destination}. Use --force only for disposable output.")
        if destination.is_file():
            destination.unlink()
        else:
            shutil.rmtree(destination)
    shutil.copytree(source, destination)
    replacements = {
        # Expand the repeated page block before replacing the tokens contained
        # inside it. Python preserves insertion order for dictionaries.
        "<!-- __PAGE_ARTICLES__ -->": static_pages(pages),
        "__TITLE__": title,
        "__PAGE_COUNT__": str(pages),
    }
    for path in destination.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8")
        for token, value in replacements.items():
            text = text.replace(token, value)
        path.write_text(text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("static", "vue"), required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--pages", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.pages < 1:
        print("--pages must be at least 1", file=sys.stderr)
        return 2
    try:
        copy_template(args.mode, args.output.resolve(), args.title, args.pages, args.force)
    except (FileNotFoundError, FileExistsError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f"Created {args.mode} A4 template at {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

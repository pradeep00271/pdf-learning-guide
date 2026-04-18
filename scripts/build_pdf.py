#!/usr/bin/env python3
"""build_pdf.py — CLI + library entry point for the pdf-learning-guide skill.

Usage:
    python scripts/build_pdf.py --input guide.md --output guide.pdf
    python scripts/build_pdf.py --input guide.json --format json --output guide.pdf
    python scripts/build_pdf.py --self-test
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Make sibling modules importable when running this file directly
sys.path.insert(0, str(Path(__file__).resolve().parent))

from parsers import parse_markdown, parse_json  # noqa: E402
from renderer import render_document, write_pdf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def build_from_markdown(
    text: str,
    output_path: str | Path,
    title: str | None = None,
) -> Path:
    doc = parse_markdown(text)
    if title:
        doc["meta"]["title"] = title
    html = render_document(doc)
    out = Path(output_path)
    write_pdf(html, out)
    return out


def build_from_dict(
    data: dict[str, Any],
    output_path: str | Path,
) -> Path:
    doc = parse_json(data)
    html = render_document(doc)
    out = Path(output_path)
    write_pdf(html, out)
    return out


def _self_test(output_path: str | Path = "self_test.pdf") -> Path:
    sample = """---
title: Self-Test Guide
subtitle: Verifying pdf-learning-guide is installed correctly
cover_accent: green
---

# Self-test

This is a minimal guide the skill renders to verify installation.

```callout
type: tip
title: If you see this as a callout
body: |
  The CSS theme, parser, and WeasyPrint all work.
```

```sequence
title: A tiny flow
actors:
  - id: a
    name: Alice
    avatar: person-1
  - id: b
    name: Bob
    avatar: person-2
messages:
  - from: a
    to: b
    label: Hello
    step: 1
    style: success
  - from: b
    to: a
    label: Hi there
    step: 2
    style: neutral
```

```flowchart
title: Two nodes
direction: LR
nodes:
  - id: n1
    label: Start
    shape: pill
    color: gray
  - id: n2
    label: End
    shape: pill
    color: green
edges:
  - from: n1
    to: n2
    label: go
```

```python
def hello():
    print("It works!")
```
"""
    return build_from_markdown(sample, output_path)


def _auto_format(path: Path) -> str:
    if path.suffix.lower() == ".json":
        return "json"
    return "markdown"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="build_pdf.py",
        description="Generate a ByteByteGo-style learning guide PDF.",
    )
    p.add_argument("--input", "-i", help="Input file (.md or .json)")
    p.add_argument("--output", "-o", default="out.pdf", help="Output PDF path")
    p.add_argument("--format", "-f", choices=["markdown", "json"],
                   help="Force input format (default: auto-detect by extension)")
    p.add_argument("--title", help="Override document title")
    p.add_argument("--theme", default="bytebytego", help="Theme name (only bytebytego for now)")
    p.add_argument("--self-test", action="store_true", help="Run built-in self-test")
    p.add_argument("--verbose", "-v", action="store_true")
    args = p.parse_args(argv)

    if args.self_test:
        out = _self_test(args.output if args.output != "out.pdf" else "self_test.pdf")
        print(f"Self-test OK → {out}")
        return 0

    if not args.input:
        p.error("--input is required unless --self-test is used")

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}", file=sys.stderr)
        return 2

    fmt = args.format or _auto_format(input_path)
    text = input_path.read_text(encoding="utf-8")

    if fmt == "json":
        data = json.loads(text)
        out = build_from_dict(data, args.output)
    else:
        out = build_from_markdown(text, args.output, title=args.title)

    if args.verbose:
        print(f"Wrote: {out}")
    else:
        print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

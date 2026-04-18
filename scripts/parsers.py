"""Parse input into a normalized block stream.

Two input modes:
1. Markdown with YAML frontmatter and custom fenced code blocks
2. Structured JSON/dict with a sections[] array

Both produce the same internal representation:
    {
        "meta": {title, subtitle, author, date, cover_accent, ...},
        "blocks": [ {type, ...}, ... ]
    }
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt


# Fences that produce non-code blocks
STRUCTURED_FENCES = {"sequence", "flowchart", "comparison", "callout", "sidebyside", "list"}

# Languages recognised as code (subset, pygments handles many more)
CODE_LANGS = {
    "python", "py", "javascript", "js", "typescript", "ts", "bash", "sh",
    "shell", "json", "yaml", "yml", "toml", "sql", "html", "css", "go",
    "rust", "rs", "java", "kotlin", "swift", "c", "cpp", "c++", "csharp",
    "cs", "ruby", "rb", "php", "dockerfile", "makefile", "graphql", "xml",
    "text", "none",
}


def _extract_frontmatter(text: str) -> tuple[dict, str]:
    """Extract YAML frontmatter if present."""
    if not text.lstrip().startswith("---"):
        return {}, text
    m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n?", text, re.DOTALL)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        meta = {}
    return meta, text[m.end():]


def parse_markdown(text: str) -> dict[str, Any]:
    """Parse a markdown document into {meta, blocks}."""
    meta, body = _extract_frontmatter(text)

    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    tokens = md.parse(body)

    blocks: list[dict] = []
    i = 0
    n = len(tokens)
    prose_buffer: list[str] = []

    def flush_prose():
        nonlocal prose_buffer
        if prose_buffer:
            joined = "".join(prose_buffer).strip()
            if joined:
                blocks.append({"type": "prose", "html": joined})
            prose_buffer = []

    while i < n:
        tok = tokens[i]

        # Fenced code block
        if tok.type == "fence":
            info = (tok.info or "").strip().split()[0].lower() if tok.info else ""
            content = tok.content or ""

            if info in STRUCTURED_FENCES:
                flush_prose()
                # Parse as YAML
                try:
                    payload = yaml.safe_load(content) or {}
                except yaml.YAMLError as e:
                    payload = {"__parse_error__": str(e), "__raw__": content}
                if not isinstance(payload, dict):
                    payload = {"__raw__": content}
                # If the user's YAML already defines `type` (e.g. `type: analogy`
                # inside a ```callout fence), preserve it as `style` so we
                # don't stomp it with the fence's language name.
                if "type" in payload and "style" not in payload:
                    payload["style"] = payload["type"]
                payload["type"] = info
                blocks.append(payload)
            else:
                # Code block
                flush_prose()
                lang = info if info in CODE_LANGS else (info or "text")

                # Extract caption from leading "# file: ..." or "// file: ..."
                caption = None
                lines = content.split("\n")
                if lines:
                    first = lines[0].strip()
                    m = re.match(r"^(?:#|//|--)\s*file:\s*(.+?)\s*$", first)
                    if m:
                        caption = m.group(1).strip()
                        lines = lines[1:]
                        content = "\n".join(lines).lstrip("\n")
                blocks.append({
                    "type": "code",
                    "language": lang,
                    "code": content.rstrip("\n"),
                    "caption": caption,
                })
            i += 1
            continue

        # Heading
        if tok.type == "heading_open":
            flush_prose()
            level = int(tok.tag[1])  # h1 -> 1
            # Next token is inline with the text
            inline = tokens[i + 1]
            text_val = inline.content
            # Advance past heading_open, inline, heading_close
            i += 3
            blocks.append({
                "type": "heading",
                "level": level,
                "text": text_val,
            })
            continue

        # Collect anything else as prose via markdown render-per-token
        # We use a simpler approach: render contiguous non-fence / non-heading tokens
        # by capturing their source span and re-rendering with md.
        start = i
        while i < n and tokens[i].type not in ("fence", "heading_open"):
            i += 1
        # Render tokens [start:i]
        sub_tokens = tokens[start:i]
        if sub_tokens:
            rendered = md.renderer.render(sub_tokens, md.options, {})
            if rendered.strip():
                prose_buffer.append(rendered)

    flush_prose()

    return {"meta": meta, "blocks": blocks}


def parse_json(data: Any) -> dict[str, Any]:
    """Accept either a dict or a JSON string. Return {meta, blocks}."""
    if isinstance(data, str):
        data = json.loads(data)
    if not isinstance(data, dict):
        raise ValueError("JSON input must be an object at the root")

    meta = {
        "title": data.get("title"),
        "subtitle": data.get("subtitle"),
        "author": data.get("author"),
        "date": data.get("date"),
        "cover_accent": data.get("cover_accent", "green"),
    }
    sections = data.get("sections", [])
    if not isinstance(sections, list):
        raise ValueError("'sections' must be a list")

    blocks: list[dict] = []
    for s in sections:
        if not isinstance(s, dict):
            continue
        t = s.get("type")
        if t == "paragraph":
            # Wrap as prose with minimal HTML
            text = s.get("text", "")
            blocks.append({"type": "prose", "html": f"<p>{_html_escape(text)}</p>"})
        else:
            blocks.append(dict(s))
    return {"meta": meta, "blocks": blocks}


def _html_escape(s: str) -> str:
    import html as _h
    return _h.escape(s, quote=False)


def parse(path_or_text: str | Path, fmt: str | None = None) -> dict[str, Any]:
    """Convenience entry: path or text, optional explicit format."""
    p = Path(path_or_text) if isinstance(path_or_text, (str, Path)) else None
    if p is not None and p.exists():
        text = p.read_text(encoding="utf-8")
        if fmt is None:
            fmt = "json" if p.suffix.lower() == ".json" else "markdown"
    else:
        text = str(path_or_text)
        fmt = fmt or "markdown"

    if fmt == "json":
        return parse_json(text)
    return parse_markdown(text)

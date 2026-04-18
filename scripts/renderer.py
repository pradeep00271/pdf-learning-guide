"""HTML assembly and PDF generation.

Takes the normalized {meta, blocks} structure from parsers.py and
produces an HTML document, then converts it to PDF via WeasyPrint.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.util import ClassNotFound

from diagrams import render_sequence, render_flowchart, COLORS, _load_svg_inline

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "templates"
ASSETS_DIR = ROOT / "assets"

env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(enabled_extensions=("html",)),
    trim_blocks=True,
    lstrip_blocks=True,
)


# ---------------------------------------------------------------------------
# Block → HTML
# ---------------------------------------------------------------------------
def render_block(block: dict[str, Any]) -> str:
    t = block.get("type")
    if t == "heading":
        return render_heading(block)
    if t == "prose":
        # Already rendered HTML (from markdown-it)
        return f'<div class="prose">{block.get("html", "")}</div>'
    if t == "callout":
        return render_callout(block)
    if t == "sequence":
        return render_sequence_block(block)
    if t == "flowchart":
        return render_flowchart_block(block)
    if t == "comparison":
        return render_comparison(block)
    if t == "sidebyside":
        return render_sidebyside(block)
    if t == "code":
        return render_code(block)
    if t == "list":
        return render_list(block)
    # Unknown block type — render a visible warning
    return (
        f'<div class="warn-block">Unknown block type: '
        f'<code>{html.escape(str(t))}</code></div>'
    )


def render_heading(b: dict) -> str:
    level = min(max(int(b.get("level", 2)), 1), 4)
    text = html.escape(b.get("text", ""))
    if level == 1:
        return f'<h1 class="h1">{text}</h1>'
    if level == 2:
        return f'<h2 class="h2"><span class="h2-bar"></span>{text}</h2>'
    if level == 3:
        return f'<h3 class="h3">{text}</h3>'
    return f'<h4 class="h4">{text}</h4>'


_CALLOUT_META = {
    "book":    {"icon": "📖", "label": "From the book",   "color": "blue"},
    "analogy": {"icon": "💡", "label": "Analogy",         "color": "amber"},
    "tip":     {"icon": "✨", "label": "Tip",             "color": "green"},
    "warning": {"icon": "⚠️",  "label": "Warning",         "color": "amber"},
    "danger":  {"icon": "🛑", "label": "Danger",          "color": "red"},
    "info":    {"icon": "ℹ️",  "label": "Note",            "color": "blue"},
    "quote":   {"icon": "❝",  "label": "",                "color": "purple"},
}


def render_callout(b: dict) -> str:
    kind = b.get("type_style") or b.get("style") or b.get("kind") or b.get("callout_type")
    # Support {type: callout, style: book} (block.type is "callout"); also allow {type: book}
    # if user used "type: book" inside a ```callout fence, we keep that too
    if not kind and b.get("type") != "callout":
        kind = b.get("type")
    kind = (kind or "info").lower()
    meta = _CALLOUT_META.get(kind, _CALLOUT_META["info"])
    color = meta["color"]
    c = COLORS.get(color, COLORS["blue"])

    title = b.get("title") or meta["label"]
    body_raw = b.get("body") or b.get("text") or ""
    # Body is raw markdown-ish; keep line breaks as <br>
    body_html = _inline_markdown(body_raw)

    icon = meta["icon"]
    title_html = (
        f'<div class="callout-title" style="color:{c["text"]}">'
        f'<span class="callout-icon">{icon}</span>'
        f'<span>{html.escape(title)}</span>'
        f'</div>'
        if title else ""
    )
    details_raw = b.get("details") or b.get("detail") or ""
    details_html = ""
    if details_raw:
        details_body = _inline_markdown(details_raw)
        details_html = (
            f'<div class="callout-details" style="border-color:{c["border"]}">'
            f'{details_body}</div>'
        )

    return (
        f'<div class="callout callout-{color}" '
        f'style="background:{c["bg"]}; border-color:{c["border"]}">'
        f'{title_html}'
        f'<div class="callout-body">{body_html}</div>'
        f'</div>'
        f'{details_html}'
    )


def render_sequence_block(b: dict) -> str:
    svg = render_sequence(b)
    return f'<figure class="diagram seq-diagram">{svg}</figure>'


def render_flowchart_block(b: dict) -> str:
    svg = render_flowchart(b)
    return f'<figure class="diagram flow-diagram">{svg}</figure>'


def render_comparison(b: dict) -> str:
    title = b.get("title")
    subtitle = b.get("subtitle")
    cols = b.get("columns", [])
    header_html = ""
    if title:
        header_html = f'<div class="cmp-header"><h3>{html.escape(title)}</h3>'
        if subtitle:
            header_html += f'<p class="cmp-sub">{html.escape(subtitle)}</p>'
        header_html += '</div>'

    col_html_parts = []
    for col in cols:
        color_key = col.get("color", "green")
        c = COLORS.get(color_key, COLORS["green"])
        icon_name = col.get("icon")
        icon_svg = _load_svg_inline("icons", icon_name) if icon_name else None
        icon_html = (
            f'<span class="cmp-icon"><svg viewBox="0 0 200 200" width="28" height="28">{icon_svg}</svg></span>'
            if icon_svg else ""
        )
        rows = col.get("rows", [])
        rows_html = "".join(
            f'<li>{_inline_markdown(str(r))}</li>' for r in rows
        )
        col_html_parts.append(
            f'<div class="cmp-col" style="background:{c["bg"]};border-color:{c["border"]}">'
            f'<div class="cmp-col-header" style="background:{c["border"]}">'
            f'{icon_html}'
            f'<span>{html.escape(col.get("header", ""))}</span>'
            f'</div>'
            f'<ul class="cmp-col-rows" style="color:{c["text"]}">{rows_html}</ul>'
            f'</div>'
        )
    return (
        f'<div class="comparison">'
        f'{header_html}'
        f'<div class="cmp-grid cmp-cols-{len(cols)}">{"".join(col_html_parts)}</div>'
        f'</div>'
    )


def render_sidebyside(b: dict) -> str:
    left = b.get("left", {})
    right = b.get("right", {})
    title = b.get("title")

    def _side(data: dict) -> str:
        color_key = data.get("color", "green")
        c = COLORS.get(color_key, COLORS["green"])
        items = data.get("items", [])
        items_html = "".join(f"<li>{_inline_markdown(str(i))}</li>" for i in items)
        head = html.escape(data.get("title", ""))
        return (
            f'<div class="sbs-card" style="background:{c["bg"]};border-color:{c["border"]}">'
            f'<div class="sbs-head" style="color:{c["text"]};border-color:{c["border"]}">'
            f'{head}</div>'
            f'<ul class="sbs-list" style="color:{c["text"]}">{items_html}</ul>'
            f'</div>'
        )

    title_html = f'<h3 class="sbs-title">{html.escape(title)}</h3>' if title else ""
    details_raw = b.get("details") or b.get("detail") or ""
    details_html = ""
    if details_raw:
        details_body = _inline_markdown(details_raw)
        details_html = f'<div class="sbs-details">{details_body}</div>'
    return (
        f'<div class="sidebyside">'
        f'{title_html}'
        f'<div class="sbs-grid">{_side(left)}{_side(right)}</div>'
        f'{details_html}'
        f'</div>'
    )


def render_code(b: dict) -> str:
    code = b.get("code", "")
    lang = b.get("language", "text")
    caption = b.get("caption")
    try:
        lexer = get_lexer_by_name(lang, stripall=False)
    except ClassNotFound:
        try:
            lexer = guess_lexer(code)
        except ClassNotFound:
            lexer = get_lexer_by_name("text")
    formatter = HtmlFormatter(nowrap=False, cssclass="highlight", style="monokai")
    code_html = highlight(code, lexer, formatter)
    caption_html = ""
    if caption:
        caption_html = (
            f'<div class="code-caption">'
            f'<span class="code-caption-lang">{html.escape(lang)}</span>'
            f'<span class="code-caption-file">{html.escape(caption)}</span>'
            f'</div>'
        )
    else:
        caption_html = (
            f'<div class="code-caption">'
            f'<span class="code-caption-lang">{html.escape(lang)}</span>'
            f'</div>'
        )
    return f'<div class="codeblock">{caption_html}{code_html}</div>'


def render_list(b: dict) -> str:
    items = b.get("items", [])
    style = b.get("style", "bullet")
    tag = "ol" if style in ("ordered", "number", "numbered") else "ul"
    items_html = "".join(f"<li>{_inline_markdown(str(i))}</li>" for i in items)
    return f'<{tag} class="list-block">{items_html}</{tag}>'


# ---------------------------------------------------------------------------
# Tiny inline markdown (bold, italic, inline code) for callout bodies
# ---------------------------------------------------------------------------
import re

_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
_ITALIC_RE = re.compile(r"(?<!\*)\*([^*]+)\*(?!\*)")


def _inline_markdown(text: str) -> str:
    """Render bold/italic/inline-code plus convert newlines to <br>.
    Escapes HTML first to keep everything safe.
    """
    escaped = html.escape(text)
    escaped = _INLINE_CODE_RE.sub(r"<code>\1</code>", escaped)
    escaped = _BOLD_RE.sub(r"<strong>\1</strong>", escaped)
    escaped = _ITALIC_RE.sub(r"<em>\1</em>", escaped)
    escaped = escaped.replace("\n\n", "</p><p>")
    escaped = escaped.replace("\n", "<br/>")
    return f"<p>{escaped}</p>"


# ---------------------------------------------------------------------------
# Full document render + PDF
# ---------------------------------------------------------------------------
def render_document(doc: dict[str, Any]) -> str:
    meta = doc.get("meta", {})
    blocks = doc.get("blocks", [])
    body_html = "\n".join(render_block(b) for b in blocks)

    # Pull pygments CSS for embedded code
    pygments_css = HtmlFormatter(style="monokai", cssclass="highlight").get_style_defs(
        ".highlight"
    )

    theme_css = (TEMPLATES_DIR / "theme_bytebytego.css").read_text(encoding="utf-8")

    tmpl = env.get_template("base.html")
    return tmpl.render(
        title=meta.get("title") or "Learning Guide",
        subtitle=meta.get("subtitle") or "",
        author=meta.get("author") or "",
        date=meta.get("date") or "",
        cover_accent=meta.get("cover_accent", "green"),
        accent_hex=COLORS.get(meta.get("cover_accent", "green"), COLORS["green"])["border"],
        accent_tint=COLORS.get(meta.get("cover_accent", "green"), COLORS["green"])["bg"],
        body_html=body_html,
        theme_css=theme_css,
        pygments_css=pygments_css,
    )


def write_pdf(html_str: str, out_path: str | Path) -> None:
    """Write PDF using WeasyPrint. base_url points to assets so any <img src>
    can resolve relative paths."""
    # Deferred import — lets --self-test fail with a clearer error if WeasyPrint is missing
    from weasyprint import HTML

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=html_str, base_url=str(ROOT)).write_pdf(str(out))

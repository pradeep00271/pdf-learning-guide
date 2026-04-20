"""SVG diagram generators for sequence diagrams and flowcharts.

All functions return raw SVG strings with no external CSS dependency
(inline styles only) so they can be embedded anywhere the HTML is rendered.
"""
from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Palette (matched to theme_bytebytego.css)
# ---------------------------------------------------------------------------
COLORS = {
    "green":   {"bg": "#ecfdf5", "fg": "#059669", "border": "#10b981", "text": "#064e3b"},
    "blue":    {"bg": "#eff6ff", "fg": "#2563eb", "border": "#3b82f6", "text": "#1e3a8a"},
    "pink":    {"bg": "#fdf2f8", "fg": "#db2777", "border": "#ec4899", "text": "#831843"},
    "amber":   {"bg": "#fffbeb", "fg": "#d97706", "border": "#f59e0b", "text": "#78350f"},
    "gray":    {"bg": "#f3f4f6", "fg": "#4b5563", "border": "#9ca3af", "text": "#1f2937"},
    "purple":  {"bg": "#f5f3ff", "fg": "#7c3aed", "border": "#8b5cf6", "text": "#4c1d95"},
    "red":     {"bg": "#fef2f2", "fg": "#dc2626", "border": "#ef4444", "text": "#7f1d1d"},
    "neutral": {"bg": "#f9fafb", "fg": "#374151", "border": "#d1d5db", "text": "#111827"},
}

STYLE_TO_COLOR = {
    "neutral": "green",
    "success": "green",
    "error":   "red",
    "info":    "blue",
    "warning": "amber",
}

ASSET_ROOT = Path(__file__).resolve().parent.parent / "assets"


def _load_svg_inline(kind: str, name: str) -> str | None:
    """Read an avatar or icon SVG file and return its inner contents (without <?xml> and outer <svg>)."""
    p = ASSET_ROOT / kind / f"{name}.svg"
    if not p.exists():
        return None
    raw = p.read_text(encoding="utf-8")
    # Strip XML declaration if present
    if raw.lstrip().startswith("<?xml"):
        raw = raw.split("?>", 1)[1]
    return raw.strip()


def _escape(s: str) -> str:
    return html.escape(s, quote=True)


def _wrap_text(text: str, max_chars: int = 28) -> list[str]:
    """Simple word wrap for SVG labels. Also honors explicit \\n."""
    lines: list[str] = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= max_chars:
                cur = (cur + " " + w).strip()
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines or [""]


# ---------------------------------------------------------------------------
# Sequence diagram
# ---------------------------------------------------------------------------
def render_sequence(block: dict[str, Any]) -> str:
    """Render a sequence diagram block to an SVG string.

    Expected block shape:
        {
          "title": str | None,
          "note": str | None,
          "actors": [ {id, name, avatar?, icon?} ],
          "messages": [ {from, to, label, step?, style?} ],
          "accent": "green" | "blue" | ...   # lane banner color
        }
    """
    actors = block.get("actors", [])
    messages = block.get("messages", [])
    if not actors:
        return "<!-- sequence: no actors -->"

    accent = block.get("accent", "green")
    accent_c = COLORS.get(accent, COLORS["green"])

    # Layout constants — sized to fit A4 (595pts) with margins (~490pts usable)
    COL_W = 150
    MARGIN_X = 20
    AVATAR_H = 70
    NAME_H = 22
    # Actor card: header area above lifelines
    HEADER_H = 210
    ROW_H = 60
    MSG_PAD_BOTTOM = 25
    LIFELINE_TOP = 195  # where dashed lines start (just below actor cards)

    n_actors = len(actors)
    width = MARGIN_X * 2 + COL_W * n_actors
    n_msgs = max(len(messages), 1)
    height = HEADER_H + ROW_H * n_msgs + MSG_PAD_BOTTOM

    # x-position for each actor
    x_of: dict[str, float] = {}
    for i, a in enumerate(actors):
        x_of[a["id"]] = MARGIN_X + COL_W * i + COL_W / 2

    parts: list[str] = []

    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" preserveAspectRatio="xMidYMid meet" style="font-family: Inter, -apple-system, Segoe UI, Roboto, sans-serif;">'
    )

    # Background with rounded corners in the accent tint
    parts.append(
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="16" ry="16" '
        f'fill="{accent_c["bg"]}" />'
    )

    # Title pill
    title = block.get("title")
    if title:
        pill_w = max(240, len(title) * 11 + 40)
        parts.append(
            f'<g transform="translate({width/2 - pill_w/2}, 20)">'
            f'<rect width="{pill_w}" height="36" rx="18" ry="18" fill="{accent_c["border"]}" />'
            f'<text x="{pill_w/2}" y="23" text-anchor="middle" fill="white" '
            f'font-size="16" font-weight="700">{_escape(title)}</text>'
            f'</g>'
        )

    # Note band
    note = block.get("note")
    if note:
        parts.append(
            f'<rect x="{MARGIN_X}" y="68" width="{width - MARGIN_X*2}" height="28" '
            f'rx="14" ry="14" fill="white" stroke="{accent_c["border"]}" stroke-width="1.5" />'
            f'<text x="{width/2}" y="86" text-anchor="middle" '
            f'fill="{accent_c["text"]}" font-size="12" font-weight="600">{_escape(note)}</text>'
        )

    # Actor headers (avatar + name)
    actor_y = 105
    for a in actors:
        x = x_of[a["id"]]
        parts.append(f'<g transform="translate({x - 50}, {actor_y})">')
        # Rounded white card behind avatar
        parts.append(
            f'<rect x="0" y="0" width="100" height="{AVATAR_H + NAME_H}" '
            f'rx="14" ry="14" fill="white" stroke="{accent_c["border"]}" stroke-width="1.5" />'
        )
        # Avatar / icon
        avatar_name = a.get("avatar")
        icon_name = a.get("icon")
        inner = None
        if avatar_name:
            inner = _load_svg_inline("avatars", avatar_name)
        elif icon_name:
            inner = _load_svg_inline("icons", icon_name)
        if inner:
            # Nested viewBox: assume original is 0 0 200 200
            parts.append(
                f'<svg x="18" y="8" width="64" height="64" viewBox="0 0 200 200">{inner}</svg>'
            )
        else:
            # Fallback circle with initial
            initial = a.get("name", "?")[:1].upper()
            parts.append(
                f'<circle cx="50" cy="40" r="28" fill="{accent_c["border"]}" />'
                f'<text x="50" y="48" text-anchor="middle" fill="white" '
                f'font-size="22" font-weight="700">{_escape(initial)}</text>'
            )
        # Name
        parts.append(
            f'<text x="50" y="{AVATAR_H + 20}" text-anchor="middle" '
            f'fill="{accent_c["text"]}" font-size="13" font-weight="700">'
            f'{_escape(a.get("name", a["id"]))}</text>'
        )
        parts.append("</g>")

    # Lifelines (dashed)
    lifeline_bottom = height - 20
    for a in actors:
        x = x_of[a["id"]]
        parts.append(
            f'<line x1="{x}" y1="{LIFELINE_TOP + 40}" x2="{x}" y2="{lifeline_bottom}" '
            f'stroke="{COLORS["gray"]["border"]}" stroke-width="1.5" '
            f'stroke-dasharray="6 6" />'
        )

    # Arrowhead markers (per color)
    parts.append("<defs>")
    for cname, cdef in COLORS.items():
        parts.append(
            f'<marker id="arrow-{cname}" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{cdef["border"]}" />'
            f'</marker>'
        )
    parts.append("</defs>")

    # Messages
    for i, m in enumerate(messages):
        y = HEADER_H + ROW_H * i + ROW_H / 2
        src = m.get("from")
        dst = m.get("to")
        if src not in x_of or dst not in x_of:
            continue  # skip invalid
        x1, x2 = x_of[src], x_of[dst]

        style = m.get("style", "neutral")
        color_key = STYLE_TO_COLOR.get(style, "green")
        c = COLORS[color_key]

        # Arrow
        direction = 1 if x2 > x1 else -1
        arrow_x1 = x1 + direction * 6
        arrow_x2 = x2 - direction * 6
        parts.append(
            f'<line x1="{arrow_x1}" y1="{y}" x2="{arrow_x2}" y2="{y}" '
            f'stroke="{c["border"]}" stroke-width="2" stroke-dasharray="8 4" '
            f'marker-end="url(#arrow-{color_key})" />'
        )

        # Label box (centered above line)
        label = m.get("label", "")
        lines = _wrap_text(label, max_chars=24)
        text_w = max(7 * len(l) for l in lines) + 32
        text_h = 18 + 14 * (len(lines) - 1) + 8
        cx = (x1 + x2) / 2
        lx = cx - text_w / 2
        ly = y - text_h - 6
        parts.append(
            f'<rect x="{lx}" y="{ly}" width="{text_w}" height="{text_h}" rx="10" ry="10" '
            f'fill="white" stroke="{c["border"]}" stroke-width="1.5" />'
        )
        for j, line in enumerate(lines):
            ty = ly + 14 + j * 14
            weight = "700" if j == 0 else "500"
            size = "10" if j == 0 else "9"
            fcolor = c["text"] if j == 0 else COLORS["gray"]["text"]
            parts.append(
                f'<text x="{cx}" y="{ty}" text-anchor="middle" '
                f'font-size="{size}" font-weight="{weight}" fill="{fcolor}">'
                f'{_escape(line)}</text>'
            )

        # Optional success checkmark (right side of label, inside the pill)
        if style == "success":
            parts.append(
                f'<g transform="translate({lx + text_w + 4}, {ly + text_h/2 - 10})">'
                f'<circle cx="10" cy="10" r="10" fill="{COLORS["green"]["border"]}" />'
                f'<path d="M 5 10 L 9 14 L 15 7" stroke="white" stroke-width="2" '
                f'fill="none" stroke-linecap="round" stroke-linejoin="round" />'
                f'</g>'
            )

        # Step number bubble — attached to the label box, not the lifeline,
        # so it never collides with actor headers.
        step = m.get("step")
        if step is not None:
            bx = lx - 22
            by = ly + text_h / 2 - 12
            parts.append(
                f'<g transform="translate({bx}, {by})">'
                f'<circle cx="12" cy="12" r="13" fill="{COLORS["green"]["border"]}" stroke="white" stroke-width="2" />'
                f'<text x="12" y="17" text-anchor="middle" fill="white" '
                f'font-size="12" font-weight="700">{_escape(str(step))}</text>'
                f'</g>'
            )

    parts.append("</svg>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Flowchart
# ---------------------------------------------------------------------------
def _topological_layers(nodes: list[dict], edges: list[dict]) -> list[list[str]]:
    """Assign each node to a layer. Back-edges (target defined before source
    in the input `nodes` list) are treated as loops and ignored for layer
    assignment. This makes the layout respect the author's intended flow
    direction.
    """
    ids = [n["id"] for n in nodes]
    id_set = set(ids)
    order = {i: idx for idx, i in enumerate(ids)}
    incoming: dict[str, list[str]] = {i: [] for i in ids}
    for e in edges:
        s, t = e.get("from"), e.get("to")
        if s in id_set and t in id_set and order[s] < order[t]:
            incoming[t].append(s)

    layer: dict[str, int] = {}
    remaining = list(ids)
    current_layer = 0
    while remaining:
        roots = [i for i in remaining if all(src not in remaining for src in incoming[i])]
        if not roots:
            # Fall back to first remaining (shouldn't happen after back-edge filter)
            roots = [remaining[0]]
        roots.sort(key=lambda i: order[i])
        for r in roots:
            layer[r] = current_layer
            remaining.remove(r)
        current_layer += 1

    layers: list[list[str]] = [[] for _ in range(current_layer)]
    for nid in ids:
        layers[layer[nid]].append(nid)
    return layers


_SHAPE_SIZES = {
    "rect":     (150, 50),
    "pill":     (120, 44),
    "diamond":  (140, 75),
    "circle":   (80, 80),
    "cylinder": (140, 60),
}


def _draw_shape(shape: str, cx: float, cy: float, w: float, h: float, color: dict) -> str:
    if shape == "rect":
        return (
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="10" ry="10" fill="{color["bg"]}" '
            f'stroke="{color["border"]}" stroke-width="2" />'
        )
    if shape == "pill":
        return (
            f'<rect x="{cx - w/2}" y="{cy - h/2}" width="{w}" height="{h}" '
            f'rx="{h/2}" ry="{h/2}" fill="{color["bg"]}" '
            f'stroke="{color["border"]}" stroke-width="2" />'
        )
    if shape == "diamond":
        pts = f"{cx},{cy-h/2} {cx+w/2},{cy} {cx},{cy+h/2} {cx-w/2},{cy}"
        return (
            f'<polygon points="{pts}" fill="{color["bg"]}" '
            f'stroke="{color["border"]}" stroke-width="2" />'
        )
    if shape == "circle":
        return (
            f'<circle cx="{cx}" cy="{cy}" r="{min(w, h)/2}" '
            f'fill="{color["bg"]}" stroke="{color["border"]}" stroke-width="2" />'
        )
    if shape == "cylinder":
        top = cy - h / 2
        bot = cy + h / 2
        return (
            f'<path d="M {cx-w/2} {top+10} '
            f'A {w/2} 10 0 0 1 {cx+w/2} {top+10} '
            f'L {cx+w/2} {bot-10} '
            f'A {w/2} 10 0 0 1 {cx-w/2} {bot-10} Z" '
            f'fill="{color["bg"]}" stroke="{color["border"]}" stroke-width="2" />'
            f'<path d="M {cx-w/2} {top+10} A {w/2} 10 0 0 0 {cx+w/2} {top+10}" '
            f'fill="none" stroke="{color["border"]}" stroke-width="2" />'
        )
    # Fallback
    return _draw_shape("rect", cx, cy, w, h, color)


def render_flowchart(block: dict[str, Any]) -> str:
    """Render a flowchart block to an SVG string.

    Expected block shape:
        {
          "title": str | None,
          "direction": "TB" | "LR",
          "nodes": [ {id, label, shape?, color?} ],
          "edges": [ {from, to, label?} ],
          "accent": "blue" | ...
        }
    """
    nodes = block.get("nodes", [])
    edges = block.get("edges", [])
    if not nodes:
        return "<!-- flowchart: no nodes -->"

    direction = block.get("direction", "TB").upper()
    accent = block.get("accent", "blue")
    accent_c = COLORS.get(accent, COLORS["blue"])

    layers = _topological_layers(nodes, edges)
    nodes_by_id = {n["id"]: n for n in nodes}

    # Spacing — sized to fit A4 (595pts width, 841pts height) with margins
    if direction == "LR":
        layer_gap = 200
        within_gap = 100
    else:  # TB
        layer_gap = 80
        within_gap = 180

    # Compute positions
    positions: dict[str, tuple[float, float]] = {}
    max_in_layer = max(len(layer) for layer in layers)
    for li, layer in enumerate(layers):
        for ni, nid in enumerate(layer):
            # Center each layer
            offset = (ni - (len(layer) - 1) / 2) * within_gap
            if direction == "LR":
                x = 120 + li * layer_gap
                y = 120 + offset + max_in_layer * within_gap / 2
            else:
                x = 120 + offset + max_in_layer * within_gap / 2
                y = 120 + li * layer_gap
            positions[nid] = (x, y)

    # Canvas size — margins are 100 each side
    if direction == "LR":
        width = 200 + len(layers) * layer_gap
        height = 200 + max_in_layer * within_gap
    else:
        width = 200 + max_in_layer * within_gap
        height = 200 + len(layers) * layer_gap

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" preserveAspectRatio="xMidYMid meet" style="font-family: Inter, -apple-system, Segoe UI, Roboto, sans-serif;">'
    )
    parts.append(
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="16" ry="16" '
        f'fill="{accent_c["bg"]}" />'
    )

    # Title
    title = block.get("title")
    if title:
        pill_w = max(280, len(title) * 11 + 40)
        parts.append(
            f'<g transform="translate({width/2 - pill_w/2}, 16)">'
            f'<rect width="{pill_w}" height="36" rx="18" ry="18" fill="{accent_c["border"]}" />'
            f'<text x="{pill_w/2}" y="23" text-anchor="middle" fill="white" '
            f'font-size="16" font-weight="700">{_escape(title)}</text>'
            f'</g>'
        )

    # Arrowhead marker
    parts.append("<defs>")
    for cname, cdef in COLORS.items():
        parts.append(
            f'<marker id="fc-arrow-{cname}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerWidth="7" markerHeight="7" orient="auto">'
            f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{cdef["border"]}" />'
            f'</marker>'
        )
    parts.append("</defs>")

    # Edges first (so nodes overlay them)
    for e in edges:
        s, t = e.get("from"), e.get("to")
        if s not in positions or t not in positions:
            continue
        x1, y1 = positions[s]
        x2, y2 = positions[t]
        src_shape = nodes_by_id[s].get("shape", "rect")
        dst_shape = nodes_by_id[t].get("shape", "rect")
        sw, sh = _SHAPE_SIZES.get(src_shape, _SHAPE_SIZES["rect"])
        dw, dh = _SHAPE_SIZES.get(dst_shape, _SHAPE_SIZES["rect"])

        # Attach points on node edges
        if direction == "TB":
            y1_a = y1 + sh / 2
            y2_a = y2 - dh / 2
            x1_a = x1
            x2_a = x2
        else:  # LR
            x1_a = x1 + sw / 2
            x2_a = x2 - dw / 2
            y1_a = y1
            y2_a = y2

        color_key = e.get("color", "gray")
        c = COLORS.get(color_key, COLORS["gray"])

        # If same layer or back-edge, draw a curved route
        back_edge = (direction == "TB" and y2 <= y1) or (direction == "LR" and x2 <= x1)
        if back_edge:
            # Route along the side
            if direction == "TB":
                mid_x = max(x1, x2) + 120
                path = (
                    f"M {x1} {y1} "
                    f"C {mid_x} {y1}, {mid_x} {y2}, {x2_a} {y2_a}"
                )
            else:
                mid_y = max(y1, y2) + 100
                path = (
                    f"M {x1} {y1} "
                    f"C {x1} {mid_y}, {x2} {mid_y}, {x2_a} {y2_a}"
                )
        else:
            # Gentle curve
            if direction == "TB":
                my = (y1_a + y2_a) / 2
                path = (
                    f"M {x1_a} {y1_a} "
                    f"C {x1_a} {my}, {x2_a} {my}, {x2_a} {y2_a}"
                )
            else:
                mx = (x1_a + x2_a) / 2
                path = (
                    f"M {x1_a} {y1_a} "
                    f"C {mx} {y1_a}, {mx} {y2_a}, {x2_a} {y2_a}"
                )

        parts.append(
            f'<path d="{path}" fill="none" stroke="{c["border"]}" '
            f'stroke-width="2" marker-end="url(#fc-arrow-{color_key})" />'
        )

        # Edge label
        label = e.get("label")
        # YAML parses unquoted yes/no/true/false as booleans — convert back
        # to the human label the author almost certainly meant.
        if label is True:
            label = "yes"
        elif label is False:
            label = "no"
        if label is not None and label != "":
            label = str(label)
            # Midpoint
            mx = (x1_a + x2_a) / 2
            my = (y1_a + y2_a) / 2
            lw = max(8 * len(label) + 20, 40)
            parts.append(
                f'<rect x="{mx - lw/2}" y="{my - 12}" width="{lw}" height="22" '
                f'rx="11" ry="11" fill="white" stroke="{c["border"]}" stroke-width="1" />'
                f'<text x="{mx}" y="{my + 3}" text-anchor="middle" '
                f'font-size="9" font-weight="600" fill="{c["text"]}">'
                f'{_escape(label)}</text>'
            )

    # Nodes
    for n in nodes:
        nid = n["id"]
        if nid not in positions:
            continue
        cx, cy = positions[nid]
        shape = n.get("shape", "rect")
        color_key = n.get("color", "blue")
        color = COLORS.get(color_key, COLORS["blue"])
        w, h = _SHAPE_SIZES.get(shape, _SHAPE_SIZES["rect"])

        parts.append(_draw_shape(shape, cx, cy, w, h, color))

        # Label (wrap)
        label = n.get("label", nid)
        lines = _wrap_text(label, max_chars=18)
        line_h = 12
        total_h = line_h * len(lines)
        start_y = cy - total_h / 2 + line_h - 2
        for j, line in enumerate(lines):
            ty = start_y + j * line_h
            parts.append(
                f'<text x="{cx}" y="{ty}" text-anchor="middle" '
                f'font-size="10" font-weight="700" fill="{color["text"]}">'
                f'{_escape(line)}</text>'
            )

    parts.append("</svg>")
    return "".join(parts)

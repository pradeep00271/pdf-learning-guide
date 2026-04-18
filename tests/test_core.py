"""Deterministic tests for pdf-learning-guide.

No pytest, no PDF generation. Just asserts on parser + diagram logic.
Run: `python tests/test_core.py`. Exits non-zero on any failure.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import parsers
import diagrams


_failures: list[str] = []


def ok(name: str) -> None:
    print(f"  ✓ {name}")


def fail(name: str, msg: str) -> None:
    print(f"  ✗ {name}: {msg}")
    _failures.append(f"{name}: {msg}")


def check(cond: bool, name: str, msg: str = "assertion failed") -> None:
    (ok if cond else lambda n: fail(n, msg))(name)


# ---------------------------------------------------------------------------
# Parser tests
# ---------------------------------------------------------------------------
print("\n[parser] frontmatter extraction")
meta, body = parsers._extract_frontmatter(
    "---\ntitle: Hello\nauthor: Me\n---\n\n# Body\n"
)
check(meta.get("title") == "Hello", "extracts title", f"got {meta}")
check(meta.get("author") == "Me", "extracts author", f"got {meta}")
check(body.lstrip().startswith("# Body"), "strips frontmatter from body")

print("\n[parser] frontmatter absent")
meta, body = parsers._extract_frontmatter("# No frontmatter here\n")
check(meta == {}, "empty meta when no frontmatter")
check(body.startswith("# No frontmatter"), "body unchanged")

print("\n[parser] callout fence preserves user's type as style")
doc = parsers.parse_markdown(
    "```callout\ntype: analogy\ntitle: t\nbody: x\n```\n"
)
blocks = doc["blocks"]
check(len(blocks) == 1, "one block")
b = blocks[0]
check(b["type"] == "callout", "block type is the fence name")
check(b.get("style") == "analogy", "user's type: analogy preserved as style",
      f"got style={b.get('style')}")

print("\n[parser] list fence is structured, not a code block")
doc = parsers.parse_markdown(
    "```list\nstyle: ordered\nitems:\n  - one\n  - two\n```\n"
)
b = doc["blocks"][0]
check(b["type"] == "list", "list block type",
      f"got type={b.get('type')} (if this is 'code' the list fence is not registered)")
check(b.get("style") == "ordered", "style passes through")
check(b.get("items") == ["one", "two"], "items parsed as list")

print("\n[parser] unknown fence treated as code")
doc = parsers.parse_markdown("```python\nprint('x')\n```\n")
b = doc["blocks"][0]
check(b["type"] == "code", "code block")
check(b["language"] == "python", "language set")
check("print" in b["code"], "code preserved")

print("\n[parser] code file: caption extraction")
doc = parsers.parse_markdown(
    "```python\n# file: hello.py\nprint('hi')\n```\n"
)
b = doc["blocks"][0]
check(b["caption"] == "hello.py", "caption extracted from '# file:' line")
check("# file:" not in b["code"], "caption line stripped from code")

print("\n[parser] heading level")
doc = parsers.parse_markdown("## Second level\n")
b = doc["blocks"][0]
check(b["type"] == "heading", "heading block")
check(b["level"] == 2, "level 2")
check(b["text"] == "Second level", "text extracted")

print("\n[parser] JSON input")
doc = parsers.parse_json({
    "title": "T",
    "cover_accent": "blue",
    "sections": [
        {"type": "heading", "level": 1, "text": "H"},
        {"type": "paragraph", "text": "p"},
        {"type": "callout", "style": "tip", "body": "b"},
    ],
})
check(doc["meta"]["title"] == "T", "meta.title")
check(doc["meta"]["cover_accent"] == "blue", "meta.cover_accent")
check(len(doc["blocks"]) == 3, "three blocks",
      f"got {len(doc['blocks'])}")
check(doc["blocks"][1]["type"] == "prose", "paragraph wrapped as prose")

print("\n[parser] rejects non-dict JSON")
try:
    parsers.parse_json([1, 2, 3])
    fail("rejects non-dict JSON", "did not raise")
except ValueError:
    ok("rejects non-dict JSON")


# ---------------------------------------------------------------------------
# Diagram tests
# ---------------------------------------------------------------------------
print("\n[diagrams] sequence: empty actors returns placeholder")
svg = diagrams.render_sequence({"actors": [], "messages": []})
check("<!--" in svg, "returns a comment, not broken SVG")

print("\n[diagrams] sequence: produces valid svg envelope")
svg = diagrams.render_sequence({
    "title": "T",
    "actors": [
        {"id": "a", "name": "A"},
        {"id": "b", "name": "B"},
    ],
    "messages": [{"from": "a", "to": "b", "label": "hi"}],
})
check(svg.startswith("<svg"), "starts with <svg")
check("</svg>" in svg, "ends with </svg>")
check("hi" in svg, "label embedded")
check("<marker" in svg, "arrow markers defined")

print("\n[diagrams] sequence: success style emits checkmark path")
svg = diagrams.render_sequence({
    "actors": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}],
    "messages": [{"from": "a", "to": "b", "label": "ok", "style": "success"}],
})
check("M 5 10 L 9 14 L 15 7" in svg, "checkmark path present")

print("\n[diagrams] sequence: step number bubble rendered")
svg = diagrams.render_sequence({
    "actors": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}],
    "messages": [{"from": "a", "to": "b", "label": "ok", "step": 3}],
})
check(">3<" in svg, "step number 3 embedded")

print("\n[diagrams] sequence: ignores messages with unknown actor id")
# Should not crash
svg = diagrams.render_sequence({
    "actors": [{"id": "a", "name": "A"}],
    "messages": [{"from": "a", "to": "ghost", "label": "x"}],
})
check(svg.startswith("<svg"), "still renders envelope")

print("\n[diagrams] flowchart: layering respects definition order")
nodes = [
    {"id": "start", "label": "s"},
    {"id": "mid", "label": "m"},
    {"id": "end", "label": "e"},
]
edges = [{"from": "start", "to": "mid"}, {"from": "mid", "to": "end"}]
layers = diagrams._topological_layers(nodes, edges)
check(len(layers) == 3, "three layers for linear chain",
      f"got {len(layers)}")
check(layers[0] == ["start"], "start in layer 0")
check(layers[-1] == ["end"], "end in last layer")

print("\n[diagrams] flowchart: back-edges ignored for layering")
nodes = [
    {"id": "start", "label": "s"},
    {"id": "agent", "label": "a"},
    {"id": "tools", "label": "t"},
    {"id": "end", "label": "e"},
]
edges = [
    {"from": "start", "to": "agent"},
    {"from": "agent", "to": "tools"},
    {"from": "tools", "to": "agent"},  # back-edge
    {"from": "agent", "to": "end"},
]
layers = diagrams._topological_layers(nodes, edges)
flat = [nid for layer in layers for nid in layer]
check(flat.index("start") < flat.index("agent"),
      "start before agent despite back-edge cycle")
check(flat.index("agent") < flat.index("tools"),
      "agent before tools despite back-edge cycle")

print("\n[diagrams] flowchart: yaml-bool label rendered as yes/no")
svg = diagrams.render_flowchart({
    "nodes": [
        {"id": "a", "label": "A"},
        {"id": "b", "label": "B"},
    ],
    "edges": [
        {"from": "a", "to": "b", "label": True},   # YAML 'yes'
    ],
})
check(">yes<" in svg, "True coerced to 'yes'",
      f"svg did not contain 'yes': ...{svg[-500:]}")

svg = diagrams.render_flowchart({
    "nodes": [
        {"id": "a", "label": "A"},
        {"id": "b", "label": "B"},
    ],
    "edges": [
        {"from": "a", "to": "b", "label": False},  # YAML 'no'
    ],
})
check(">no<" in svg, "False coerced to 'no'")

print("\n[diagrams] flowchart: numeric label coerced to string")
svg = diagrams.render_flowchart({
    "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
    "edges": [{"from": "a", "to": "b", "label": 42}],
})
check(">42<" in svg, "numeric label rendered")

print("\n[diagrams] shapes: all known shapes render without error")
for shape in ("rect", "pill", "diamond", "circle", "cylinder"):
    out = diagrams._draw_shape(shape, 100, 100, 100, 50, diagrams.COLORS["green"])
    check(len(out) > 10, f"shape {shape} produces output")


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print()
if _failures:
    print(f"FAILED: {len(_failures)} test(s)")
    for f in _failures:
        print(f"  - {f}")
    sys.exit(1)
else:
    print("All tests passed.")
    sys.exit(0)

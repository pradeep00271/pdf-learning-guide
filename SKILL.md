---
name: pdf-learning-guide
description: Generate polished, ByteByteGo-style PDF learning guides that combine prose, sequence diagrams (with actor avatars), flowcharts, comparison tables, callout boxes, and syntax-highlighted code blocks. Use this skill whenever the user asks for a learning guide, tutorial, study guide, cheat sheet, concept explainer, or any educational PDF where visual elements would help understanding. Accepts either Markdown with custom fenced blocks (natural for LLMs to write) or a structured JSON payload (more reliable for programmatic callers). Do NOT use for simple text reports (use docx), raw PDF manipulation (use pdf skill), or spreadsheets.
---

# PDF Learning Guide Skill

This skill turns structured learning content into a visually-rich PDF guide. It is the right tool when the content is pedagogical (teaching a concept), and when diagrams, comparisons, and callouts would make the explanation clearer than prose alone.

## When to use

Use this skill when any of the following is true:
- User asks for a "learning guide", "study guide", "tutorial", "cheat sheet", "explainer", "concept guide", or "PDF to learn X"
- User has written content that includes comparisons, flows, or architectures that would benefit from diagrams
- User wants a PDF that looks like ByteByteGo, System Design Interview, or similar illustrated technical content
- User explicitly asks for visual elements inside a PDF

Do NOT use when:
- User just wants a plain text/report PDF (use the `pdf` or `docx` skill)
- User wants to manipulate an existing PDF (merge, split, extract) — use the `pdf` skill
- The content is tabular data — use the `xlsx` skill
- Output target is not PDF (HTML, markdown, slides) — use `frontend-design` or `pptx`

## How it works (one-minute overview)

1. Agent prepares content in one of two formats (Markdown with custom fences, or structured JSON)
2. Skill parses the content into a block stream
3. Each block is rendered to HTML — diagram blocks are turned into inline SVG with the ByteByteGo theme applied
4. WeasyPrint converts the final HTML document into a PDF

The PDF has a cover, table of contents, styled headings, and visual blocks interleaved with prose.

## Setup

### System dependencies (required for WeasyPrint)

WeasyPrint uses Pango and Cairo under the hood. On Debian/Ubuntu (both Claude's container and most Hermes deploys):

```bash
apt-get update && apt-get install -y \
  libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b \
  libcairo2 libfontconfig1 libgdk-pixbuf-2.0-0
```

On Alpine:
```bash
apk add pango cairo fontconfig ttf-dejavu
```

On macOS (for local Hermes dev):
```bash
brew install pango cairo fontconfig
```

### Python dependencies

```bash
pip install -r requirements.txt
```

The skill pins: `weasyprint`, `jinja2`, `pyyaml`, `markdown-it-py`, `pygments`.

### Verify install

```bash
python scripts/build_pdf.py --self-test
```

This generates `self_test.pdf` from a minimal example and exits 0 on success.

## Usage

### From Markdown (recommended for LLM-authored content)

```bash
python scripts/build_pdf.py --input guide.md --output guide.pdf
```

### From structured JSON

```bash
python scripts/build_pdf.py --input guide.json --format json --output guide.pdf
```

### As a Python library

```python
from scripts.build_pdf import build_from_markdown, build_from_dict

build_from_markdown(markdown_text, output_path="guide.pdf", title="My Guide")
# or
build_from_dict(doc_dict, output_path="guide.pdf")
```

### ⚠️ Python version & path gotchas (discovered Apr 19, 2026)

- **Always use `python3.12`** — weasyprint is installed there, NOT on default `python`
- **Paths with spaces** (e.g. `~/Documents/Pradeep Projects/`) break when using `subprocess.run(cmd_string, shell=True)`. Use **list-style** subprocess instead:
  ```python
  # ❌ Broken: space in path
  subprocess.run(f"python build.py --output {path}", shell=True)
  # ✅ Fixed: list-style, no shell interpretation
  subprocess.run(["python3.12", "build.py", "--output", path])
  ```
- **chmod +x** may be needed on `build_pdf.py` if running it directly as a script

### CLI flags

| Flag | Purpose | Default |
|------|---------|---------|
| `--input` | Path to input file (.md or .json) | required |
| `--output` | Output PDF path | `out.pdf` |
| `--format` | `markdown` or `json` (auto-detected by extension) | auto |
| `--theme` | `bytebytego` (only one for now; more planned) | `bytebytego` |
| `--title` | Override document title | from content |
| `--self-test` | Run built-in self test | off |
| `--verbose` | Print parse + render trace | off |

## Input format: Markdown mode

Write normal Markdown. Prose, headings, lists, inline code all work. For visual blocks, use **custom fenced code blocks** with the block type as the language:

### Sequence diagram

````markdown
```sequence
title: Optimistic Locking
note: Transactions happen concurrently. Conflicts detected at commit time.
actors:
  - id: sarah
    name: Sarah
    avatar: person-1
  - id: db
    name: Database
    icon: database
  - id: alex
    name: Alex
    avatar: person-2
messages:
  - from: sarah
    to: db
    label: Read account (no lock)
    step: 1
  - from: db
    to: alex
    label: Read account (no lock)
    step: 2
    style: neutral
  - from: alex
    to: db
    label: "Update balance to $20\nOnly if Version = 1"
    step: 3
    style: success
  - from: db
    to: alex
    label: Saved successfully
    style: success
  - from: sarah
    to: db
    label: "Update balance to $30\nOnly if Version = 1"
    step: 4
  - from: db
    to: sarah
    label: "Update failed: version mismatch"
    style: error
```
````

Supported `style` values on messages: `neutral` (default, green), `success` (green with checkmark), `error` (red), `info` (blue), `warning` (amber). Labels support `\n` for line breaks.

### Flowchart

````markdown
```flowchart
title: Agentic RAG Flow
direction: TB   # TB (top-bottom) or LR (left-right)
nodes:
  - id: start
    label: START
    shape: pill
    color: gray
  - id: decide
    label: generate_query_or_respond
    shape: rect
    color: blue
  - id: retrieve
    label: retrieve
    shape: rect
    color: green
  - id: grade
    label: grade_documents
    shape: diamond
    color: amber
  - id: answer
    label: generate_answer
    shape: rect
    color: green
  - id: rewrite
    label: rewrite_question
    shape: rect
    color: pink
  - id: end
    label: END
    shape: pill
    color: gray
edges:
  - from: start
    to: decide
  - from: decide
    to: retrieve
    label: tool_call
  - from: decide
    to: end
    label: answered directly
  - from: retrieve
    to: grade
  - from: grade
    to: answer
    label: relevant
  - from: grade
    to: rewrite
    label: not relevant
  - from: rewrite
    to: decide
  - from: answer
    to: end
```
````

Supported `shape`: `rect`, `pill`, `diamond`, `circle`, `cylinder`.
Supported `color`: `green`, `blue`, `pink`, `amber`, `gray`, `purple`.

### Comparison table

````markdown
```comparison
title: Optimistic vs Pessimistic Locking
subtitle: Two approaches to concurrent writes
columns:
  - header: Optimistic
    color: green
    icon: unlock
    rows:
      - No lock during read
      - Conflicts detected at commit
      - Better throughput, high contention cost
      - Good for low-conflict workloads
  - header: Pessimistic
    color: blue
    icon: lock
    rows:
      - Lock acquired before read
      - Conflicts prevented upfront
      - Lower throughput, no retry cost
      - Good for high-conflict workloads
```
````

### Callout boxes

````markdown
```callout
type: book
title: From the book
body: |
  To act intelligently, an AI must transition from a probabilistic token-predictor
  to a deterministic state machine. LLMs natively lack memory and loops.
```

```callout
type: analogy
title: NestJS analogy
body: |
  Think of LangGraph nodes like NestJS services — each one does one job well.
  Edges are your routing decorators. State is the request context.
```

```callout
type: warning
body: Never hardcode prompts in application logic — treat them as configuration.
```
````

Supported `type`: `book`, `analogy`, `tip`, `warning`, `info`, `quote`, `danger`.

### Detailed explanations (simplified → detailed mapping)

Every callout and sidebyside block can include an optional `details` field. When present, a styled detail section renders below the visual box. This creates a two-layer learning experience:

1. **Simplified** — the callout/box (what to remember)
2. **Detailed** — the details section (deep explanation, NestJS mapping, production implications)

````markdown
```callout
type: book
title: From the book
body: |
  LangGraph models agentic workflows as directed graphs with nodes, edges, and state.
details: |
  **How this maps to NestJS:** Think of nodes as service methods — each one receives
  the current request context (state), does work, and returns a partial update. Edges
  are like your routing guards: they inspect the state and decide which service to call
  next. The key difference is that LangGraph edges can LOOP BACK — after a tool executes,
  control returns to the agent node. In NestJS, middleware flows strictly forward.
  
  **Production implication:** Because state is a TypedDict with reducers, parallel nodes
  can safely write to different keys simultaneously. Without reducers, you'd lose data
  when multiple nodes write to the same key. Always set `recursion_limit` to prevent
  infinite loops from LLM hallucinations.
```
````

````markdown
```sidebyside
title: NestJS module vs LangGraph graph
left:
  title: NestJS module
  color: green
  items:
    - "**Controllers** — receive requests"
    - "**Guards** — decide routing"
    - "**Services** — do the work"
right:
  title: LangGraph graph
  color: blue
  items:
    - "**START node** — receives input"
    - "**Edges** — decide routing"
    - "**Nodes** — do the work"
details: |
  The mapping is nearly one-to-one, but with one critical difference: LangGraph
  edges can be **conditional** (routing function returns a string key) and they
  can **loop back** to earlier nodes. NestJS middleware flows strictly forward.
  This loop-back capability is what makes LangGraph a graph framework, not a
  pipeline framework.
```
````

The `details` field supports the same inline markdown as `body` (**bold**, *italic*, `code`, paragraphs via blank lines).

### Code block (syntax highlighted)

Regular fenced code with a language works as-is — Pygments colorizes it, and the theme applies a rounded dark card:

````markdown
```python
from langgraph.graph import StateGraph, START, END

graph = StateGraph(AgentState)
graph.add_node("research", research_node)
graph.add_edge(START, "research")
```
````

Optional caption via a leading comment `# file: research_graph.py` on the first line — the skill extracts it as the filename chip.

### Two-column side-by-side (for NestJS-style analogy cards)

````markdown
```sidebyside
left:
  title: NestJS Module
  color: green
  items:
    - "**Controllers** - receive requests"
    - "**Guards** - decide routing"
    - "**Services** - do the work"
right:
  title: LangGraph Graph
  color: blue
  items:
    - "**START node** - receives input"
    - "**Edges** - decide routing"
    - "**Nodes** - do the work"
```
````

### Frontmatter (optional)

Markdown files can start with YAML frontmatter:

```yaml
---
title: LangGraph Learning Guide
subtitle: For backend developers transitioning to AI agent engineering
author: Hermes Agent
date: 2026-04-18
cover_accent: green   # green | blue | pink | amber | purple
---
```

## Input format: Structured JSON mode

For programmatic callers that don't want to write Markdown, pass a JSON document:

```json
{
  "title": "LangGraph Learning Guide",
  "subtitle": "For backend developers",
  "cover_accent": "green",
  "sections": [
    { "type": "heading", "level": 1, "text": "What is LangGraph?" },
    { "type": "paragraph", "text": "LangGraph is a low-level orchestration framework..." },
    { "type": "callout", "style": "book", "title": "From the book", "body": "..." },
    { "type": "sidebyside", "left": { "title": "...", "items": [...] }, "right": {...} },
    { "type": "sequence", "title": "...", "actors": [...], "messages": [...] },
    { "type": "flowchart", "title": "...", "nodes": [...], "edges": [...] },
    { "type": "comparison", "title": "...", "columns": [...] },
    { "type": "code", "language": "python", "caption": "research_graph.py", "code": "..." },
    { "type": "list", "style": "bullet", "items": [...] }
  ]
}
```

The JSON schema is identical in meaning to the Markdown fenced form — pick whichever is easier to generate.

## Design principles — how to create GOOD learning PDFs

When generating content for this skill, follow these rules. They are why ByteByteGo guides feel clear and the attached sample LangGraph PDF (which lacked visuals) felt dense:

1. **Lead with an analogy, then define.** Every new concept starts with "think of it like X" before the technical definition. Use a `callout` of type `analogy` or a `sidebyside` block.

2. **Every abstract concept gets a visual.** If the concept involves multiple actors, order of events, or state changes — use a `sequence` block. If it involves routing, branching, or state transitions — use a `flowchart`. If it compares two things — use a `comparison` or `sidebyside`.

3. **Comparisons are never prose.** Never write "A does X while B does Y and A is faster but B is safer" as a paragraph. Always convert to a `comparison` block.

4. **Flows are always diagrams.** If the content mentions "first the client sends... then the server... then the database..." — that is a sequence diagram. Do not leave it as prose.

5. **Break up text walls with callouts.** Every 2–3 paragraphs, insert a `callout` (book quote, tip, warning, or analogy). A page of pure prose in a learning guide is a failure.

6. **Progressive disclosure.** Start with a one-sentence definition → analogy → simple example → production pattern → anti-patterns. Do not dump everything at once.

7. **Code blocks are illustrations, not dumps.** Keep them short (20–40 lines max). Add a caption. Before any code block longer than 15 lines, include a one-line "what this does" callout or paragraph.

8. **Tables with color coding.** Use the `comparison` block for two-sided contrasts. Use the `color` field to reinforce "good/bad", "old/new", "A/B".

9. **Characters (actors) have names and recur.** Pick 2–3 actor names (Sarah, Alex, Raj, Priya) and reuse them across the guide for consistency — just like ByteByteGo does. Don't use "User 1" / "User 2".

10. **End with a recall section.** The best learning guides end with a "quick recall quiz" — 10–15 questions the reader should be able to answer. Use a `list` block.

## Asset conventions

### Avatars
Bundled avatars live in `assets/avatars/` and are referenced by filename stem (without extension):

| id | Description |
|----|-------------|
| `person-1` | Woman, red hair, teal shirt |
| `person-2` | Man, dark hair, blue shirt |
| `person-3` | Man, brown hair, green shirt |
| `person-4` | Woman, black hair, purple shirt |
| `person-5` | Person, glasses, grey shirt |
| `person-6` | Person, curly hair, orange shirt |

To add a custom avatar: drop a square SVG (ideally 200×200 viewBox) into `assets/avatars/your-name.svg` and reference it as `avatar: your-name`.

### Icons
Bundled icons in `assets/icons/`:

`database`, `server`, `cloud`, `user`, `api`, `mobile`, `laptop`, `lock`, `unlock`, `key`, `gear`, `queue`, `cache`.

Reference as `icon: database` on an actor or comparison column.

## Architecture

```
pdf-learning-guide/
├── SKILL.md                 # this file
├── README.md                # human-facing overview
├── requirements.txt
├── scripts/
│   ├── build_pdf.py         # CLI + library entry point
│   ├── parsers.py           # Markdown + JSON → block stream
│   ├── diagrams.py          # SVG generation for sequence + flowchart
│   └── renderer.py          # HTML assembly via Jinja2, PDF via WeasyPrint
├── templates/
│   ├── base.html            # main document template
│   ├── theme_bytebytego.css # main stylesheet
│   └── partials/            # per-block HTML snippets
├── assets/
│   ├── avatars/             # character SVGs
│   └── icons/               # icon SVGs
└── examples/
    ├── optimistic_vs_pessimistic.md   # recreates the ByteByteGo reference
    └── langgraph_intro.md             # recreates a section of the sample PDF with visuals
```

## Error handling

The skill fails loudly (non-zero exit code + clear error to stderr) on:
- Unknown block type → lists valid types
- Unknown actor id referenced in a message → lists actors defined in the block
- Unknown avatar/icon name → lists available names
- Cyclic or dangling flowchart edges → reports the offending node ids
- WeasyPrint errors (missing system deps) → links to setup section

It warns (stderr only, PDF still produced) on:
- Empty sections, duplicate actor ids, very long code blocks (>100 lines), missing cover accent.

## Self-improvement guidance for agents using this skill

When generating a PDF, before calling the skill, ask yourself:

1. **Have I converted every "A vs B" to a `comparison` block?** If not, do so.
2. **Have I converted every "first... then... then..." to a `sequence` block?** If not, do so.
3. **Have I converted every "decision tree" or "routing logic" to a `flowchart`?** If not, do so.
4. **Is there more than half a page of uninterrupted prose?** If so, insert a `callout`.
5. **Does the guide end with a recall quiz or key-takeaways list?** If not, add one.
6. **Have I named recurring characters?** If not, pick 2–3 and use them consistently.
7. **Are code blocks under 40 lines?** If not, split them or trim.
8. **Does EVERY callout have a `details` field?** If not, add one. The two-layer approach (simplified box + detailed explanation below) is mandatory, not optional.
9. **Does EVERY major concept have an analogy?** Not just Chapter 1. Every concept needs the best-fit analogy carrying the explanation.

Run through this checklist BEFORE invoking the skill, not after. The skill renders what you give it — the intelligence is in the content you author.

## ⚠️ Known YAML field gotchas (discovered Apr 20, 2026)

**Comparison blocks use `rows` NOT `items`.** The SKILL.md examples show `items` in some places but `renderer.py` line 160 reads `col.get("rows", [])`. If you use `items`, the comparison columns render with headers but NO content — empty boxes. Always use `rows:` in comparison YAML.

**Callout `details` field is critical.** Without `details`, callouts render as thin colored boxes with no depth. The `details` field creates a rich explanation section below the callout. This is what makes the two-layer learning approach work — simplified takeaway in the box, deep explanation below.
Run through this checklist BEFORE invoking the skill, not after. The skill renders what you give it — the intelligence is in the content you author.

**After building, verify comparison blocks rendered content:**
```bash
pdftotext output.pdf - | grep -A 5 "Your Table Title"
```

## ⚠️ CSS Rendering Gotchas (discovered Apr 20, 2026)

### Cover page overflow into page 2
**Symptom:** Content from page 2 is hidden behind the cover page elements, or the cover title/text bleeds onto page 2.

**Cause:** The cover CSS uses `height: 100vh` which is viewport-relative. In paged media (WeasyPrint), `100vh` doesn't map cleanly to a single A4 page, causing the cover section to span into page 2.

**Fix:** In `templates/theme_bytebytego.css`, change `.cover` to use a fixed height:
```css
.cover {
  page-break-after: always;
  page-break-inside: avoid;
  height: 260mm;       /* was: height: 100vh */
  overflow: hidden;    /* added */
}
.cover-accent {
  height: 260mm;       /* was: height: 100% */
}
```

### SVG diagrams content hidden/clipped (Apr 20, 2026 — 5 iterations to diagnose)
**Symptom:** Flowchart or sequence diagram content is hidden, cut off, or not visible. The text extraction (`pdftotext`) shows the content exists in the PDF, but it's visually invisible.

**Root Cause:** The SVG viewBox dimensions exceed the A4 page bounds, and WeasyPrint clips content that overflows. Specifically:
- Flowcharts with `layer_gap=140` and `within_gap=220` produce viewBox heights >1000px (>841pts A4 height)
- Sequence diagrams with `COL_W=200` produce viewBox widths >1000px (>595pts A4 width)
- WeasyPrint does NOT auto-scale oversized SVGs the way browsers do — it clips at page boundary
- Adding `overflow: hidden; max-height: 300mm` to CSS makes it WORSE by explicitly clipping

**Fix (in `scripts/diagrams.py`):** Reduce layout constants to fit A4 (595×841pts):
```python
# Sequence diagram — OLD → NEW
COL_W = 200 → 150
MARGIN_X = 40 → 20
AVATAR_H = 100 → 70
NAME_H = 30 → 22
HEADER_H = 270 → 210
ROW_H = 82 → 60
MSG_PAD_BOTTOM = 40 → 25

# Flowchart — OLD → NEW
layer_gap = 140 → 80   # THIS IS THE KEY — vertical spacing
within_gap = 220 → 180

# Shape sizes — OLD → NEW
"rect":     (180, 60) → (150, 50)
"pill":     (140, 52) → (120, 44)
"diamond":  (160, 90) → (140, 75)
"circle":   (100, 100) → (80, 80)
"cylinder": (160, 70) → (140, 60)

# Canvas margins — OLD → NEW
width = 240 + ... → 200 + ...
height = 240 + ... → 200 + ...

# Font sizes — reduce label text from 12pt → 10pt, edge labels from 11pt → 9pt
# Wrap labels at max_chars=18 (was 22) for flowchart, 24 (was 30) for sequence
```

Also add `preserveAspectRatio="xMidYMid meet"` to both SVG generators:
```python
# In render_sequence() and render_flowchart():
f'width="100%" preserveAspectRatio="xMidYMid meet" style="font-family: ..."'
```

**DO NOT** add `overflow: hidden` or `max-height` to the `.diagram` CSS class — this clips the scaled SVG content. Keep the diagram CSS as:
```css
.diagram {
  margin: 16px 0;
  padding: 0;
  text-align: center;
  page-break-inside: avoid;
}
.diagram svg { max-width: 100%; height: auto; }
```

**Verification:** After building, check diagram viewBox fits A4:
```bash
python3 -c "
import sys; sys.path.insert(0, 'scripts'); from diagrams import render_flowchart
svg = render_flowchart(your_block)
import re; vb = re.search(r'viewBox=\"0 0 (\d+) (\d+)\"', svg)
w, h = int(vb.group(1)), int(vb.group(2))
print(f'ViewBox: {w}x{h} — fits A4: {w <= 595 and h <= 841}')
"
```

## Known limitations (v1)

- Only one theme shipped (`bytebytego`). `professional` and `dark` are planned.
- Sequence diagrams: max ~5 actors comfortably at current COL_W=150. 6+ actors overflow horizontally.
- Flowcharts: max ~7 layers vertically at layer_gap=80. Deeper graphs overflow A4 height (841pts).
- Flowcharts: max ~3 nodes per layer at within_gap=180. Wider layers overflow A4 width (595pts).
- For very large diagrams, consider splitting into subgraphs or using LR direction instead of TB.
- No client-side JS — PDF is static.
- Mermaid input is not (yet) supported. Use the native `sequence` / `flowchart` fences.

## Quick troubleshooting

| Symptom | Fix |
|---------|-----|
| `OSError: cannot load library 'libpango-1.0-0'` | Install system deps (see Setup) |
| PDF has black boxes instead of text | System fonts missing — install `fonts-dejavu` or `fonts-inter` |
| Diagram cut off on right side | Too many actors / nodes — split the diagram |
| Code block overflows | Trim lines, or use `language: none` to disable Pygments wrapping |
| Output looks ugly in print | Ensure `@page` margins aren't overridden by user theme |
| **Comparison table renders empty** (headers only, no rows) | ⚠️ **You used `items:` instead of `rows:`.** The `comparison` block expects `rows:` for list content. `sidebyside` uses `items:`, but `comparison` uses `rows:`. This is the #1 YAML gotcha. Always double-check. |
| **Cover page bleeds into page 2 / content hidden behind cover** | Cover uses `height: 100vh` which is viewport-relative and unreliable in paged media. Fix: change to `height: 260mm` (fixed) in `theme_bytebytego.css`. Also add `overflow: hidden` and `page-break-inside: avoid`. See CSS patch from Apr 2026. |
| **Diagrams overflow / cut off or content hidden behind SVG** | ⚠️ **Do NOT add `overflow: hidden` or `max-height` to CSS — this clips content.** The real fix is reducing diagram dimensions in `scripts/diagrams.py` to fit A4. See "SVG diagrams content hidden/clipped" in CSS Gotchas section. Key change: `layer_gap` 140→80, `COL_W` 200→150, plus add `preserveAspectRatio="xMidYMid meet"` to SVG tags. |

## ⚠️ Critical YAML Gotchas

These silent failures produce broken PDFs with no parse errors:

### `comparison` uses `rows:`, NOT `items:`
```yaml
# ❌ WRONG — renders empty columns (no error thrown)
columns:
  - header: Option A
    color: green
    items:          # <-- WRONG KEY
      - Benefit 1

# ✅ CORRECT
columns:
  - header: Option A
    color: green
    rows:           # <-- CORRECT KEY
      - Benefit 1
```

**Why this happens:** `sidebyside` blocks use `items:` for their list content, so it's natural to assume `comparison` does too. It doesn't. The renderer silently reads `col.get("rows", [])` and returns an empty list when `items:` is present. No error, no warning — just empty columns.

**Detection tip:** After building, run `pdftotext output.pdf - | grep -A 10 "Your Table Title"` to verify comparison content rendered. If you see headers but no bullet points, you have this bug.

## Versioning

Skill version: `1.0.0`. Change log lives in `CHANGELOG.md`.

# pdf-learning-guide

A skill for generating **ByteByteGo-style illustrated PDF learning guides** from either Markdown or structured JSON. Built to be used by AI agents — Hermes, Claude, or any other — but the CLI also works fine for humans.

**What it gives you:** a PDF with a colored cover, typographic headings, sequence diagrams with character avatars, flowcharts with shaped nodes, side-by-side comparison tables, callout boxes (book quote, analogy, tip, warning, danger), and syntax-highlighted code blocks. All in a consistent rounded-pastel visual language matched to the ByteByteGo reference aesthetic.

## Install in one shot (for Hermes or any agent)

```bash
# System deps (Debian/Ubuntu) — needed once per machine
apt-get install -y libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b \
                   libcairo2 libfontconfig1 libgdk-pixbuf-2.0-0

# Clone the skill
git clone https://github.com/YOUR_USERNAME/pdf-learning-guide.git
cd pdf-learning-guide

# Python deps
pip install -r requirements.txt

# Verify end-to-end pipeline
python scripts/build_pdf.py --self-test
# → writes self_test.pdf; exit 0 means install is healthy
```

After that, any agent can call `python scripts/build_pdf.py --input guide.md --output guide.pdf` or import `build_from_markdown` / `build_from_dict` from `scripts/build_pdf.py` as a library.

## Why this exists

Most LLM-generated "learning guides" are walls of prose. The ByteByteGo team built a whole business by noticing that the same content, *drawn*, is dramatically easier to learn from. This skill bakes that insight into an agent-usable tool: the agent describes what it wants to teach, the skill turns it into pictures + prose.

## Install

System deps (Debian/Ubuntu — works in most container and VPS environments):

```bash
apt-get install -y libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b \
                   libcairo2 libfontconfig1 libgdk-pixbuf-2.0-0
```

Python deps:

```bash
pip install -r requirements.txt
```

Verify:

```bash
python scripts/build_pdf.py --self-test
```

That writes `self_test.pdf`. Exit 0 means the whole pipeline works.

## Use

```bash
# Markdown with custom fences (natural for LLMs to author)
python scripts/build_pdf.py --input my_guide.md --output my_guide.pdf

# Structured JSON (reliable for programmatic callers)
python scripts/build_pdf.py --input my_guide.json --output my_guide.pdf
```

As a Python library:

```python
from scripts.build_pdf import build_from_markdown, build_from_dict

build_from_markdown(md_text, output_path="guide.pdf")
build_from_dict(doc_dict, output_path="guide.pdf")
```

## Block types

| Fence | Purpose |
|-------|---------|
| ` ```sequence ` | Actors talking over time (like Sarah/Alex database flows) |
| ` ```flowchart ` | Nodes + edges (directed graph, TB or LR layout) |
| ` ```comparison ` | Two-or-more colored columns side by side |
| ` ```sidebyside ` | Two small analogy cards side by side |
| ` ```callout ` | Book quote, analogy, tip, warning, danger, info, quote |
| ` ```list ` | Bullet or numbered list (for recall quizzes, checklists) |
| ` ```python ` etc. | Syntax-highlighted code block (any Pygments-supported language) |

See `SKILL.md` for full schemas of each block type.

## Examples

Two reference guides ship in `examples/`:

- `optimistic_vs_pessimistic.md` → `optimistic_vs_pessimistic.pdf` — recreates the ByteByteGo "Optimistic vs Pessimistic Locking" diagram in full, including two character-based sequence diagrams, a two-column comparison with lock icons, warning + danger callouts, and Python + SQL code blocks.
- `langgraph_intro.md` → `langgraph_intro.pdf` — reworks the first few sections of a conventional LangGraph learning guide with a flowchart of the agent loop, a 4-actor sequence diagram of a checkpointed request, a comparison table, and a production checklist.

Inspect the `.md` files for authoring patterns; open the `.pdf` files for the output.

## Architecture

```
pdf-learning-guide/
├── SKILL.md                 # Agent-facing instructions (read this to use it)
├── README.md                # You are here
├── CHANGELOG.md
├── requirements.txt
├── scripts/
│   ├── build_pdf.py         # CLI + library entry point
│   ├── parsers.py           # Markdown + JSON → block stream
│   ├── diagrams.py          # SVG generators (sequence, flowchart)
│   ├── renderer.py          # HTML assembly + WeasyPrint invocation
│   └── generate_assets.py   # Regenerate avatars/icons deterministically
├── templates/
│   ├── base.html
│   └── theme_bytebytego.css
├── assets/
│   ├── avatars/             # 6 character SVGs
│   └── icons/               # 13 infra icon SVGs
├── tests/                   # pytest-free deterministic tests
│   └── test_core.py
└── examples/
    ├── optimistic_vs_pessimistic.md
    ├── optimistic_vs_pessimistic.pdf
    ├── langgraph_intro.md
    └── langgraph_intro.pdf
```

## Extending

**Add a new avatar:** drop a square SVG (200×200 viewBox) into `assets/avatars/your-name.svg` and reference it as `avatar: your-name`.

**Add a new icon:** same but in `assets/icons/`.

**Add a new block type:** (a) extend `STRUCTURED_FENCES` in `parsers.py`, (b) add a `render_*` function in `renderer.py`, (c) wire it into `render_block()`.

**Add a new theme:** copy `templates/theme_bytebytego.css` to `theme_yourname.css`, tweak colors, then add a `--theme` handler in `build_pdf.py` that picks the file.

## For agents using this skill

The best thing an agent can do is read `SKILL.md` — especially the "Design principles" section. The skill renders whatever you give it; the quality of the output is decided by how well the content is broken into visual blocks. Walls of prose render as walls of prose.

Quick checklist before invoking the skill on any content:
1. Every "A vs B" → `comparison` block
2. Every "first... then... then..." → `sequence` block
3. Every decision tree → `flowchart` block
4. Insert a `callout` every 2–3 paragraphs
5. Use recurring named characters (Sarah, Alex, Raj, Priya)
6. Close with a `list` style:ordered recall quiz

## License

Use freely. No warranty.

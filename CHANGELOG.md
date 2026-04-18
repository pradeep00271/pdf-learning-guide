# Changelog

## 1.0.0 — 2026-04-18

Initial release.

### Features
- Markdown input with custom fenced blocks: `sequence`, `flowchart`, `comparison`, `sidebyside`, `callout`, `list`, plus any Pygments-supported code language.
- Structured JSON input with the same block schema.
- ByteByteGo-style visual theme (rounded pastels, bright greens/blues, character avatars).
- 6 bundled character avatars, 13 bundled infra icons, all as SVG (regeneratable via `scripts/generate_assets.py`).
- Sequence diagram renderer with actor cards, dashed lifelines, colored arrows, step-number bubbles, success checkmarks, and up to 6 actors per diagram.
- Flowchart renderer with pill / rect / diamond / circle / cylinder node shapes, TB and LR directions, back-edge curved routing, and labeled edges.
- Callout types: book, analogy, tip, warning, danger, info, quote — each with its own color and icon.
- Comparison tables with colored columns and optional icons in headers.
- Side-by-side analogy cards.
- Syntax-highlighted code blocks (Pygments, monokai theme) with filename caption chips.
- Ordered / bulleted list block.
- Cover page with colored accent bar matching the chosen accent color.
- Self-test mode (`--self-test`) that generates a minimal end-to-end PDF.
- Two full example guides demonstrating the complete block catalog.

### Known limitations
- Only one theme shipped (`bytebytego`). `professional` and `dark` are on the roadmap.
- Sequence diagrams with more than 6 actors overflow horizontally.
- No JavaScript — PDFs are static.
- Mermaid input not supported (use native block types instead).

### Fixed during development
- Sequence-diagram step bubbles no longer overlap actor headers.
- Callout `type:` inside a ` ```callout ` fence is preserved correctly (previously stomped by the fence language).
- `list` fence renders as a real list, not as a raw-YAML code block.
- Flowchart edge labels like `yes` / `no` (parsed as YAML booleans) render as "yes" / "no" instead of "True" / "False".
- Flowchart layering now respects node definition order when resolving cycles, so back-edges don't reorder forward nodes.
- Diagram title pills are now dynamically sized to fit long titles.

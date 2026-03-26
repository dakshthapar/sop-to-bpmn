# SOP to BPMN

A Python tool that automatically converts Standard Operating Procedure (SOP) documents (`.docx`) into BPMN 2.0 XML files (`.bpmn`) viewable in tools like [bpmn.io](https://bpmn.io).

---

## Approach

The core idea is a clean four-layer pipeline where each layer has exactly one job and one interface — making any layer independently swappable without touching the others.

```
input.docx
    ↓ Ingestion Layer      format → raw lines
    ↓ Parser Layer         raw lines → ProcessModel
    ↓ BPMN Model Builder   ProcessModel → BPMNGraph
    ↓ BPMN XML Generator   BPMNGraph + layout → output.bpmn
output.bpmn
```

**Ingestion** (`ingestion.py`) reads the `.docx` using `python-docx` and extracts paragraphs as `RawLine` objects with text, style, and indent level. No logic here — just content extraction.

**Parser** (`parser.py`) interprets raw lines into a format-agnostic process model of `StepNode` and `DecisionNode` objects. All SOP-specific logic lives here. Decision points are detected via two independent keyword signals — a condition verb signal (`"check if"`, `"determine if"`, etc.) and a branch trigger signal (`"if yes"`, `"if no"`, `"otherwise"`, etc.) — with a three-case resolution strategy.

**Builder** (`builder.py`) walks the process model and constructs a `BPMNGraph` of typed `BPMNElement` and `SequenceFlow` objects. No XML, no coordinates — pure BPMN semantics. Each `DecisionNode` becomes a diverging exclusive gateway, two branch tasks, and a converging exclusive gateway.

**Generator** (`generator.py`) assigns left-to-right layout coordinates and serialises the graph to valid BPMN 2.0 XML using stdlib `xml.etree.ElementTree`. Outputs both the `<process>` section (logical elements) and the `<bpmndi:BPMNDiagram>` section (visual shapes and edges).

---

## How to Run

```bash
# Install uv if not already installed — https://docs.astral.sh/uv/getting-started/installation/
# macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell):
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Homebrew (macOS):
brew install uv

# Install dependencies (creates .venv and installs python-docx)
uv sync

# Run on any SOP docx
uv run main.py --input data/sop_complex.docx --output output/sop_complex.bpmn
```

Open the output `.bpmn` file at [bpmn.io](https://bpmn.io) to visualise the diagram.

---

## Examples

Three example SOPs are included in `data/`, with pre-generated BPMN outputs in `output/`:

| Input (`data/`) | Output (`output/`) | Description | Exercises |
|------|-------------|-----------|-----------|
| `sop_basic.docx` | `sop_basic.bpmn` | Exact example from the assignment brief — customer support email triage | Baseline case |
| `sop_simple.docx` | `sop_simple.bpmn` | Plain `Normal` style paragraphs, no explicit indent | `left_indent = None` handling in ingestion |
| `sop_complex.docx` | `sop_complex.bpmn` | IT helpdesk ticket handling, 10 steps, `List Number` style | Both keyword signals firing together (Case 1) |

---

## Key Assumptions

- The SOP is a `.docx` file with reasonably structured content — numbered steps and basic if/then branching
- Document headings (Heading 1, Heading 2, etc.) are metadata, not process steps — they are skipped
- A decision point is identified by keyword signals, not by semantic understanding of the text
- Only single-level decisions are supported — an if/then branch that itself contains another if/then is out of scope
- Each branch (yes/no) is assumed to contain exactly one step in the current implementation
- Step numbering in task names is preserved as-is from the original SOP text

---

## Parser Decision Logic

The parser uses two independent signals to detect decision points:

**Signal 1 — condition verb:** the line contains a verb like `"check if"`, `"determine if"`, `"verify if"`, `"decide if"`, `"confirm if"`, `"evaluate if"`, `"assess if"` (and `"whether"` variants).

**Signal 2 — branch trigger:** the next line starts with `"if yes"`, `"if no"`, `"otherwise"`, `"if so"`, `"if applicable"`, `"in this case"`, etc.

Two-case resolution:

| Case | Condition | Outcome |
|------|-----------|---------|
| 1 | Both signals agree | `DecisionNode` — high confidence |
| 2 | Only one signal fires | `DecisionNode` — logs assumption warning |

> Note: a true conflict case (Signal 1 and Signal 2 pointing to different conditions) is not detectable with the current implementation since the two signals check different things — Signal 1 checks the current line, Signal 2 checks the next line. A full conflict check would require a more stateful parser.

---

## What I'd Improve With More Time

**Nested decision support** — currently a branch inside a branch is not handled. The `DecisionNode` model already supports nested `ProcessNode` lists, so this is a parser extension only.

**Direct branch reconnection** — after both branches complete, they currently always merge into a converging exclusive gateway. Where the branches reconnect directly to the next main-flow step, the converging gateway is structurally unnecessary. Removing it where unneeded would produce cleaner BPMN.

**Local LLM parser** — the rule-based parser works well for structured SOPs but is brittle against irregular phrasing. Because the parser is isolated behind a clean interface, swapping it for a locally-running LLM (e.g. via `ollama`) that returns the same `ProcessNode` list is a one-class change with zero impact on the builder and generator.

**Proper auto-layout** — the current layout is a simple left-to-right pass with fixed `x_gap=150`. A DAG-based layout engine (e.g. via `graphviz`) would produce better spacing, especially for longer SOPs or multiple decision points.

**Confidence scoring** — the parser currently logs a warning for single-signal decisions but proceeds. A confidence score on each `DecisionNode` would let the caller decide whether to proceed, skip, or flag for human review.

---

## Project Structure

```
sop-to-bpmn/
├── models.py       # all dataclasses — RawLine, StepNode, DecisionNode, BPMNElement, SequenceFlow, BPMNGraph
├── ingestion.py    # DocxIngester: .docx → list[RawLine]
├── parser.py       # SOPParser: list[RawLine] → list[ProcessNode]
├── builder.py      # BPMNBuilder: list[ProcessNode] → BPMNGraph
├── generator.py    # BPMNGenerator: BPMNGraph → .bpmn XML
├── main.py         # CLI entry point
├── pyproject.toml
├── data/
│   ├── sop_basic.docx
│   ├── sop_simple.docx
│   └── sop_complex.docx
└── output/
    ├── sop_basic.bpmn
    ├── sop_simple.bpmn
    └── sop_complex.bpmn
```

## Dependencies

- [`python-docx`](https://python-docx.readthedocs.io/) — reading `.docx` files
- `xml.etree.ElementTree` — stdlib, no extra install needed
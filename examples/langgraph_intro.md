---
title: LangGraph — The Pictures Version
subtitle: What the book explains in prose, shown as diagrams
author: pdf-learning-guide
date: 2026-04-18
cover_accent: blue
---

# What is LangGraph?

LangGraph is a **low-level orchestration framework** for building stateful AI agents. It models an agent's behaviour as a directed graph: **nodes** do the work, **edges** decide what runs next, and **state** flows through the graph at every step.

```callout
type: book
title: From the book
body: |
  To act intelligently, an AI must transition from a probabilistic token-predictor
  to a deterministic state machine. LLMs natively lack memory and loops.
  LangGraph solves this by modelling agentic workflows as directed graphs.
```

## The NestJS analogy

If you already know NestJS, the mapping is nearly one-to-one. A NestJS module structures HTTP requests; a LangGraph graph structures LLM agent execution. Both give you structure over chaos.

```sidebyside
title: NestJS module vs LangGraph graph
left:
  title: NestJS module
  color: green
  items:
    - "**Controllers** — receive requests"
    - "**Guards** — decide routing"
    - "**Services** — do the work"
    - "**Interceptors** — transform data"
    - "**Request context** — flows through"
right:
  title: LangGraph graph
  color: blue
  items:
    - "**START node** — receives input"
    - "**Edges** — decide routing (conditional)"
    - "**Nodes** — do the work (pure functions)"
    - "**Reducers** — merge state updates"
    - "**State (TypedDict)** — flows through"
```

## How an agent actually runs

Here is the core loop of a LangGraph agent that has one LLM "brain" node and one tool-executing node. The LLM decides whether to call a tool; if it does, the tool runs and the result goes back to the LLM. Otherwise, the graph ends.

```flowchart
title: Agent execution loop
direction: TB
nodes:
  - id: start
    label: START
    shape: pill
    color: gray
  - id: agent
    label: agent (LLM)
    shape: rect
    color: blue
  - id: decide
    label: tool_calls?
    shape: diamond
    color: amber
  - id: tools
    label: tools
    shape: rect
    color: green
  - id: end
    label: END
    shape: pill
    color: gray
edges:
  - from: start
    to: agent
  - from: agent
    to: decide
  - from: decide
    to: tools
    label: yes
  - from: decide
    to: end
    label: no
  - from: tools
    to: agent
    label: result
```

```callout
type: analogy
title: Like middleware, but with feedback
body: |
  Think of this as a NestJS middleware chain where, after the controller runs,
  it can decide to route *back* to an earlier middleware. That back-edge from
  `tools` to `agent` is what makes it a graph, not a pipeline.
```

## Old LangChain vs LangGraph

The older LangChain `AgentExecutor` was a single opaque while-loop. LangGraph replaces it with an explicit graph where every state transition is visible and resumable.

```comparison
title: LangChain AgentExecutor vs LangGraph
subtitle: Same goal, very different execution model
columns:
  - header: Old LangChain
    color: pink
    icon: gear
    rows:
      - Single opaque while-loop
      - Implicit state (message list only)
      - LLM decides everything, no guardrails
      - No built-in checkpointing
      - Human-in-the-loop is DIY
      - Parallel execution not supported
      - Hard to unit test
  - header: LangGraph
    color: green
    icon: api
    rows:
      - Explicit directed graph, every step visible
      - Typed state with configurable reducers
      - You define edges, LLM provides inputs
      - Built-in checkpointing to PostgreSQL or SQLite
      - `interrupt()` is first-class
      - Fan-out / fan-in parallel nodes
      - Router functions testable without LLM
```

## The request lifecycle

Here is what happens when a user message hits a checkpointed LangGraph agent. Notice that every node execution is persisted to a durable store — if the process dies, the next run resumes from the last checkpoint.

```sequence
title: Checkpointed agent request
note: Every node execution writes a StateSnapshot to PostgreSQL.
accent: blue
actors:
  - id: user
    name: User
    icon: user
  - id: api
    name: API
    icon: api
  - id: graph
    name: Graph
    icon: gear
  - id: pg
    name: PostgreSQL
    icon: database
messages:
  - from: user
    to: api
    label: POST /chat
    step: 1
    style: info
  - from: api
    to: graph
    label: "invoke(state,\nthread_id=abc)"
    step: 2
    style: info
  - from: graph
    to: pg
    label: load last checkpoint
    step: 3
    style: info
  - from: pg
    to: graph
    label: StateSnapshot
    style: success
  - from: graph
    to: pg
    label: "save checkpoint\n(after each node)"
    step: 4
    style: success
  - from: graph
    to: api
    label: final state + stream
    step: 5
    style: success
  - from: api
    to: user
    label: SSE tokens
    style: success
```

## State + reducers in code

State is a typed dictionary; reducers control how parallel node outputs are merged into it. Without a reducer, later writes overwrite earlier ones. With `Annotated[list, add]`, they're appended.

```python
# file: state.py
from typing import TypedDict, Annotated
from operator import add

class AgentState(TypedDict):
    messages: Annotated[list, add]   # reducer: append instead of overwrite
    step_count: int                  # no reducer: last write wins
    documents: list[str]             # no reducer: last write wins
```

```callout
type: tip
title: When to add a reducer
body: |
  Add one whenever multiple nodes might write to the same key — especially
  parallel fan-out nodes. Without a reducer you lose all but one of their
  outputs. The most common reducer is `operator.add` for lists (concatenate).
```

## Production checklist

Before deploying a LangGraph agent, confirm every item:

```list
style: ordered
items:
  - State is a TypedDict with explicit types on every field
  - Reducers are set on every key that can receive concurrent writes
  - Checkpointer is PostgresSaver (not MemorySaver) in production
  - Every tool call carries an idempotency key (UUID) to prevent duplicates on retry
  - `recursion_limit` is set to cap runaway loops from LLM hallucinations
  - Router (conditional edge) functions are unit-tested with mocked LLM output
  - Tool outputs are validated with Pydantic before use
  - A Dead Letter Queue exists for repeated-failure threads
  - p99 latency is monitored per node, not just end-to-end
```

## Anti-patterns to avoid

```callout
type: warning
title: The Linear Anti-Pattern
body: |
  Do NOT use a graph for strictly linear workflows (`prompt → model → parse`).
  Chains are cheaper and easier to debug. Only reach for a graph when you need
  dynamic branching, loops, or state consolidation across parallel nodes.
```

```callout
type: danger
title: Never skip `recursion_limit`
body: |
  An LLM that hallucinates "call this tool" in a loop will burn through API
  credits until the budget runs out. Always set `recursion_limit=25` (or less)
  on every compiled graph.
```

## Recall quiz

```list
style: ordered
items:
  - What are the three core components of a LangGraph graph?
  - What's the difference between a normal edge and a conditional edge?
  - What does `Annotated[list, add]` do in a TypedDict state schema?
  - How does `interrupt()` differ from a try/except block?
  - What's the difference between a Checkpointer and a Memory Store?
  - Why should you prefer a chain over a graph for linear workflows?
  - What is idempotency, and why is it non-negotiable for LangGraph tool calls?
  - How would you unit-test a conditional edge router without calling an LLM?
```

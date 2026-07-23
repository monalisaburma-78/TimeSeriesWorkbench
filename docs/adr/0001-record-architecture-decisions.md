# ADR 0001 — Record architecture decisions

- Status: Accepted
- Date: 2026-07-22

## Context

We need a lightweight, durable record of significant architectural decisions so
future contributors understand *why* the system is shaped the way it is.

## Decision

We use Architecture Decision Records (ADRs), one Markdown file per decision in
`docs/adr/`, numbered sequentially. Each records context, the decision, and its
consequences.

## Consequences

- Decisions are discoverable and reviewable alongside code.
- Future ADRs will cover: the dbt-as-transformation-engine choice, the plugin
  registry design, the single-unified-pipeline invariant, and the choice of
  Streamlit for the presentation layer.

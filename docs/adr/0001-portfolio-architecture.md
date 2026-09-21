# ADR-0001: Build a shared monorepo with independently demonstrable use cases

**Status:** Accepted

## Context
The portfolio must demonstrate multiple AI-native engineering patterns without duplicating infrastructure or hiding the quality controls that connect them.

## Decision
Use one Python monorepo with a small dependency footprint, shared domain types, ten independently runnable modules, one consolidated CLI, automated tests, a local QA gate, and project-specific documentation.

## Alternatives considered
- Ten unrelated repositories immediately.
- One large agent framework with every capability tightly coupled.
- Notebook-only demonstrations.

## Trade-offs
A monorepo makes cross-cutting quality practices visible and keeps QA reproducible. Separate repositories can be created later if individual projects mature enough to justify independent lifecycle and release management. The current design intentionally favors transparent reference implementations over framework complexity.

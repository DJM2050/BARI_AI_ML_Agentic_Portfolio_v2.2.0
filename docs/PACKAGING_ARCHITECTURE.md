# Portfolio Packaging Architecture

## Why two code surfaces exist

The repository is intentionally packaged in two complementary forms:

1. **Integrated monorepo package — `src/ai_native_portfolio/`**
   - single integration authority
   - shared models/utilities
   - complete root QA and coverage measurement
   - production integration composition

2. **Standalone portfolio projects — `projects/01-*` through `projects/34-*`**
   - actual implementation code included under each project's `src/`
   - only the transitive internal modules required by that project
   - executable project-level tests
   - architecture/evidence documentation and machine-readable metadata
   - independent run/test surface

This structure avoids the earlier weakness where the `projects/*` paths were primarily README cards pointing back to central code. A technical reviewer can now open a project folder and inspect or execute the implementation directly.

## Source of truth

The root integrated package is the canonical implementation for cross-project integration and release QA. Project-local copies are release-packaged review slices and are regenerated from the canonical package.

## Public/NDA boundary

Enterprise examples use BARI Technologies naming and synthetic/reference evidence. External infrastructure, financial-system behavior, customer data and production SLOs are not represented as real deployment evidence unless independently validated.

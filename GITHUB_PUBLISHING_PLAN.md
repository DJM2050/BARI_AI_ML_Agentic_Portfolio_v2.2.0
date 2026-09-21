# GitHub Publication Plan — Confirmation Required

## Current state
The code is built and locally QA-gated. No remote repository has been created or modified as part of this phase.

## Recommended publication model
Publish the current portfolio first as one curated monorepo:

`DJM2050/ai-native-engineering-portfolio`

This makes the shared engineering philosophy, QA gate and cross-project architecture obvious to reviewers. After the portfolio gains history, split the strongest projects into dedicated repositories if they develop independent release cycles.

## Recommended pinned repositories / future splits
1. `ai-native-quality-harness`
2. `agentic-code-review-sentinel`
3. `agent-eval-regression-lab`
4. `human-agent-engineering-control-plane`
5. `secure-agent-tool-gateway`
6. `ai-finops-model-router`

The remaining use cases can remain in the monorepo initially.

## Publication gates
- [x] Source compiles.
- [x] Automated tests pass.
- [x] All ten demos execute.
- [x] Unsafe tool-policy behavior is tested.
- [x] Agent test/critic/verifier rejection paths are tested.
- [x] Quest intent/directive/ADR/handoff evidence exists.
- [ ] Owner reviews naming and public claims.
- [ ] Owner confirms no employer/confidential code or data is present.
- [ ] Owner authorizes GitHub upload.

## First public release
Recommended release tag after approval: `v0.1.0-portfolio`.

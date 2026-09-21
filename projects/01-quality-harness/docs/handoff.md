# Engineer Handoff

## Start here
1. Read `docs/quality-yardstick.md`.
2. Run `make qa`.
3. Inspect `src/ai_native_portfolio/quality_harness.py` and `tests/test_quality_harness.py`.
4. Run `PYTHONPATH=src python -m ai_native_portfolio.cli quality-harness`.

## Handoff exercise
Change the profile output to include a role field while preserving the single datastore lookup. Add the role to the sample data, update the expected output, and demonstrate that the query-count assertion still passes.

## Review checklist
- Is intent explicit before implementation?
- Is the change limited to the agreed flow?
- Are acceptance criteria executable where possible?
- Did generated code introduce unnecessary abstraction or dependencies?
- Are failure/retry paths bounded?
- Are high-risk tool actions human-gated?
- Are before/after values measured and clearly distinguished from estimates?
- Can another engineer understand why the decision was made?

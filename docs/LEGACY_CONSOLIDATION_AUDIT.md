# Legacy Repository Consolidation Audit

## Subsequent repository status update — 19 December 2026

After this file-level consolidation audit, the repository owner resumed active development of the AI-Native Engineering repository as a specialist portfolio for AI-native software delivery. Projects 35–37 (SDLC control, repository intelligence and bounded workspace staging) are new differentiated work in that specialist repository.

The earlier 34 AI/ML packages remain overlapping historical reference material; they are not counted as additional unique AI/ML capabilities. BARI remains canonical for broad AI/ML, RAG, MLOps and enterprise agentic engineering. The AI-Native repository is no longer described as an inactive legacy companion.


**Audit date:** 2026-12-19  
**Canonical repository:** [BARI Technologies AI/ML & Agentic Engineering Portfolio](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0)  
**Legacy companion:** [ai-native-engineering-portfoliov1.0](https://github.com/DJM2050/ai-native-engineering-portfoliov1.0)

## Executive result

BARI remains the single canonical portfolio. The comparison found that the legacy companion is largely a historical copy of the same project tree, not a separate body of 34 additional projects.

At the comparison snapshot, each repository contained 1,274 tracked files:

- 1,222 files had the same path and identical Git blob content.
- 50 files had the same path but different content.
- Two files existed only in the legacy companion.

The path-level comparison is not a claim that all 50 differing files are defects. Most differences are version/configuration or generated evidence and were reviewed selectively rather than copied wholesale.

## Unique legacy material

Eleven useful repository-governance, validation and test files were integrated into BARI:

- GitHub CODEOWNERS, bug-report template, Dependabot configuration and pull-request template.
- Root contribution and security policies.
- Project-layout and release-consistency validation scripts.
- Root package-version test.
- Project 33 and Project 34 service-version contract tests.

The two legacy-only files were deliberately not copied:

1. `reports/baseline-coverage.json` — generated on 2026-09-21 and records 0% executed-line coverage across the reported files. It is stale and is not credible current QA evidence.
2. `docs/REPOSITORY_STATUS.md` — legacy-specific status material; the canonical BARI repository already documents the companion relationship in `docs/PORTFOLIO_GOVERNANCE.md`.

## Differing shared files

The 50 differing paths included:

- 35 project/root `pyproject.toml` files, primarily configuration differences.
- Four package/service source files.
- Three generated QA/report artifacts.
- Three QA scripts.
- README, dashboard, contribution, pull-request and test files.

The BARI dashboard and generated reports were not replaced by older companion artifacts. Project package metadata was not wholesale overwritten.

The source comparison identified stale hard-coded API version metadata. BARI's root package and the Project 33/34 service factories now derive their API and health-endpoint version from the package `__version__`, avoiding a second hard-coded release value.

## Verification

GitHub Actions run [#50500152264](https://github.com/DJM2050/BARI_AI_ML_Agentic_Portfolio_v2.2.0/actions/runs/50500152264) completed successfully for the consolidation and version-contract changes:

- Full QA gate: passed.
- Project layout: `PROJECT_LAYOUT=PASS projects=34`.
- Release consistency: `RELEASE_CONSISTENCY=PASS version=2.2.0 projects=34`.
- Package installation and production-artifact readiness checks: passed.
- Wheel build: passed.

These results validate the repository's automated checks in GitHub Actions. They do not establish external infrastructure deployment, production load validation or operational use.

## Continuing repository policy

- New AI/ML engineering, RAG, agentic and enterprise AI work belongs in BARI.
- The legacy companion remains publicly accessible as a historical reference until the repository owner explicitly chooses otherwise.
- Preserve the legacy repository's Git history.
- Do not copy generated reports or duplicate project code merely to increase project counts.
- Review licensing, provenance, tests and actual capability before importing any future legacy-only material.

# intent.md — AI-Native Quality Quest

## Problem comparison

| Problem | User impact (1-5) | Maintenance effort (1-5) | Operating cost (1-5) | Weighted priority |
|---|---:|---:|---:|---:|
| Repeated datastore query in profile flow | 5 | 3 | 5 | 26 |
| Missing validation consistency | 4 | 3 | 2 | 20 |
| Unclear helper naming | 2 | 4 | 1 | 15 |

Priority formula: `user impact × 3 + maintenance effort × 2 + operating cost`.

## Selected problem
Repeated datastore lookup in one user-facing profile flow. The defect is deliberately small enough to review completely and produces a directly measurable operating-cost signal: queries per operation.

## Baseline
The defective implementation queries the same user record twice in a single request: once for the name and once for the email.

## Why this problem
It affects operating cost, introduces avoidable dependency load, and is easy for another engineer to verify locally. It also keeps the exercise focused enough that the code and reasoning remain understandable.

## Out of scope
- Cross-request caching.
- Database schema changes.
- Replacing the data-access layer.
- Changes to unrelated flows.
- Claims about production/team-wide impact.

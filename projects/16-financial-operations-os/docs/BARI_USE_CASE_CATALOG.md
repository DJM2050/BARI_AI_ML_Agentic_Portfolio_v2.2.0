# BARI Technologies — AI-Native & Agentic Use-Case Catalog

These are public-safe reference use cases designed to demonstrate architecture and engineering patterns. They do not represent production telemetry or undisclosed customer systems.

| Use case | Default autonomy | Primary projects | Core quality/control signal |
|---|---:|---|---|
| Financial reconciliation recommendation | A2 | 11, 12, 16 | exception rate, reconciliation accuracy, human override |
| Payment/settlement exception triage | A2 | 11, 16 | time-to-triage, false escalation, material-action gate |
| Fraud/investigation evidence copilot | A1–A2 | 09, 11 | evidence coverage, hypothesis precision, analyst acceptance |
| Customer/merchant case resolution | A2 | 11, 17 | first-pass resolution, escalation, policy compliance |
| Merchant onboarding/KYC workflow orchestration | A2–A3 | 11, 13, 17 | cycle time, rework, approval compliance |
| Process mining & automation discovery | A1 | 12 | variants, wait time, SLA breach, rework |
| Executive/QBR decision intelligence | A1–A2 | 05, 12, 17 | evidence traceability, decision lead time |
| Data-quality steward agent | A2 | 05, 14 | validation success, data-quality exceptions, lineage |
| AI-native software engineering quality | A2 | 01, 02, 04, 07 | rework, defect recurrence, review acceptance |
| SRE/IT incident investigation | A2–A3 | 03, 09, 11 | MTTR, rollback, repeated failure |
| Compliance evidence collection | A1–A2 | 05, 14 | evidence completeness, control freshness, audit trace |
| Digital workforce optimization | A1–A2 | 13 | utilization, unauthorized assignment blocks, SLA/cost |
| Governed API/data/agent reuse | A1–A2 | 14 | time-to-consume, reuse, dependency health, success rate |
| Multi-country AI service rollout | policy control | 15 | residency compliance, approved model route, local controls |
| AI-native virtual office | A1–A3 | 17 | handoff completeness, context loss, human/agent allocation |

## Selection rule

Prioritize use cases with:

1. a measurable baseline,
2. bounded side effects,
3. authoritative data/context,
4. a clear human accountability point,
5. an executable evaluation strategy,
6. telemetry for quality, latency, cost and override,
7. a rollback/kill path before higher autonomy is introduced.

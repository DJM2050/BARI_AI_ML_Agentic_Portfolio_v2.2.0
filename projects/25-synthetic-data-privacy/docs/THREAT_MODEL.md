# Threat Model — Synthetic Data & Privacy Engineering Lab

## Assets
Project inputs, configuration, generated artifacts, evaluation evidence and any credentials supplied only at deployment time.

## Primary threats

- memorization, quasi-identifier leakage, unrealistic synthetic distributions
- malicious or malformed input crossing a trust boundary
- secret/PII leakage into logs or generated artifacts
- unbounded compute/tool/action behavior
- evidence tampering or misleading success claims

## Controls

- synthetic/reference data by default
- explicit validation and bounded execution paths
- least-privilege integration configuration
- regression tests and auditable evidence output
- no embedded credentials; `.env.example` only where external services are supported

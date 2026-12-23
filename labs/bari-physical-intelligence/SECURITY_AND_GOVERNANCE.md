# Security and Governance

## Security baseline

- Unique workload/device identity; no shared device credentials.
- Mutual TLS and certificate rotation for device-to-gateway links.
- Zero-trust service authorization and least-privilege RBAC.
- Signed software/model artifacts and controlled deployment promotion.
- Secrets supplied at runtime through an approved secret manager; never committed.
- Network segmentation between IT, OT, robotics and management planes.
- Input validation, schema versioning, replay protection and bounded message sizes.
- Centralized security logging with sensitive telemetry minimization.
- SBOM, dependency scanning, vulnerability triage and reproducible builds.

## Governance controls

- Human accountability for consequential operational decisions.
- Explicit action/target/scope approval; approvals expire and cannot be reused for another target.
- Full audit context: actor, source event, policy version, decision, approval and result.
- Model registry, evaluation evidence, drift monitoring and rollback.
- Data classification, retention, residency and customer tenancy controls.
- Change management and documented operational ownership.

## AI-specific controls

- Treat model outputs and external agent messages as untrusted.
- Ground recommendations in source observations and expose uncertainty.
- Evaluate false-positive/false-negative rates by domain and operating condition.
- Prohibit model-only authorization of physical actions.
- Require adversarial testing for prompt injection, sensor spoofing and data poisoning.

This document defines a target baseline, not a claim of completed certification or deployed controls.

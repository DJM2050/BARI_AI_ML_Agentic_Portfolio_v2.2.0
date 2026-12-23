# Security and Governance

## Implemented prototype controls

- API-key authentication is required for all `/v1` endpoints; no built-in credential is provided.
- Observation payloads validate identifiers, units, finite numeric values, quality range and timezone-aware timestamps.
- Duplicate event identifiers are rejected.
- Consequential simulated actions fail closed unless a supplied approval envelope matches the exact action and target and has not expired.
- Decisions and simulated execution records are persisted for review.
- The API exposes no physical-device or vendor-control route.

These controls protect a local reference implementation; they are not a complete enterprise security architecture.

## Security baseline for a controlled deployment

- Unique workload/device identity; no shared device credentials.
- Mutual TLS and certificate rotation for device-to-gateway links.
- Zero-trust service authorization and least-privilege RBAC.
- Signed software/model artifacts and controlled deployment promotion.
- Secrets supplied at runtime through an approved secret manager; never committed.
- Network segmentation between IT, OT, robotics and management planes.
- Input validation, schema versioning, replay protection and bounded message sizes.\n- MQTT callback integration must use broker-side TLS/mTLS, per-device credentials, topic ACLs and a defined QoS/reconnect policy before any live broker connection is enabled. The current gateway has process-local deduplication only.
- Centralized security logging with sensitive telemetry minimization.
- SBOM, dependency scanning, vulnerability triage and reproducible builds.
- Rate limiting, request/body-size limits, abuse monitoring and controlled API ingress.

## Governance controls and limitations

- Human accountability for consequential operational decisions.
- The current API's `approved_by` field is caller-supplied data. The prototype does **not** authenticate the named approver, validate a signed approval token, or connect to an enterprise approval authority.
- The prototype API key is a single shared secret, not per-user identity, RBAC or device identity.
- Exact action/target matching and expiry are demonstration policy checks, not production authorization evidence.
- Current database audit rows are application append-only, not cryptographically immutable or tamper-proof. Retention, backup, access separation and independent audit export are not implemented.
- Production approval requires a trusted BARI ApprovalVerifier integrated with identity, authenticated human approval, signed and replay-protected evidence, policy versioning and independent audit.
- Model registry, evaluation evidence, drift monitoring and rollback are target capabilities, not implemented in this increment.
- Data classification, retention, residency and customer tenancy controls must be defined before real customer data is used.
- Change management and documented operational ownership are mandatory.

## AI-specific controls

- Treat model outputs and external agent messages as untrusted. Vision detection labels, confidence and bounding boxes must be validated and traced to an approved model version; caller-supplied model metadata is not cryptographically attested in the current API.
- Ground recommendations in source observations and expose uncertainty.
- Evaluate false-positive/false-negative rates by domain and operating condition.
- Prohibit model-only authorization of physical actions.
- Require adversarial testing for prompt injection, sensor spoofing and data poisoning.

## Physical safety boundary

The service writes simulation records only. Emergency stops, safety PLCs, certified motion controllers, protected zones and hardware interlocks must remain independent from AI, API and cloud availability.

This document defines prototype controls and a target baseline, not a claim of completed certification or deployed enterprise controls.

# Architecture

## Deployment topology

Hybrid deployment is the target topology:

- **Edge/on-premises:** sensor gateways, protocol adapters, local event buffering, local policy enforcement and simulation/robotics runtimes.
- **Private platform:** identity, event backbone, digital-twin state, orchestration, audit ledger and operational APIs.
- **Cloud (optional):** model training, fleet analytics, model registry and cross-site reporting using governed, minimized data.

The system must remain safe and operationally bounded during WAN/cloud loss. Cloud services are not in the actuator safety path.

## Logical layers

1. Device and protocol adapters: ROS 2, MQTT, OPC UA, REST and vendor-specific gateways.
2. Canonical observation/event contracts: timestamped, typed, source-attributed and validated.
3. Perception: computer vision, thermal analytics, telemetry and spatial inputs.
4. Intelligence: anomaly detection, predictive models, multimodal reasoning and digital-twin context.
5. Policy and orchestration: deterministic authorization, risk tiering, workflow and approval.
6. Execution adapters: simulation first; physical adapters require independent safety engineering and acceptance.
7. Governance and observability: identity, audit, metrics, model lineage and incident evidence.

## Domain separation

Robotics, telecom and facilities are bounded domain adapters over shared platform contracts. Domain-specific units, thresholds, maintenance procedures and safety envelopes must never be inferred from another domain.

## Data flow

Observation -> validation -> normalization -> correlation -> risk assessment -> policy decision -> recommendation or approval request -> simulation execution -> immutable-style event record.

The current lab implements a deterministic in-process slice of this flow. It is not yet a distributed service.

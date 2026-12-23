# Architecture

## Deployment topology

Hybrid deployment is the target topology:

- **Edge/on-premises:** sensor gateways, protocol adapters, local event buffering and local policy enforcement. Any future actuation path must remain isolated behind independent safety controls.
- **Private platform:** authenticated API ingress, event persistence, digital-twin state projection, policy decisions, audit records and operational dashboards.
- **Cloud (optional):** model training, fleet analytics, model registry and cross-site reporting using governed, minimized data.

The current runnable service is a single-process FastAPI/SQLAlchemy reference implementation. SQLite is the local default; PostgreSQL is supported through the optional psycopg driver. Alembic provides a versioned initial schema migration; the container entrypoint applies it before API startup. No distributed event bus, HA deployment or cloud workload is connected yet.

## Implemented service slice

1. **API ingress:** FastAPI endpoints with an explicitly configured shared API key. A broker-independent MQTT callback adapter validates envelopes and forwards normalized observations over HTTPS.\n2. **Perception contract:** structured detector outputs are validated and mapped to domain-specific inspection findings; inference remains an external provider boundary.
3. **Contracts:** typed domain observations with unique event IDs, finite values, quality bounds and timezone-aware timestamps.
4. **Persistence:** SQLAlchemy records for observations, decision audits and simulated executions.
5. **Twin projection:** deterministic domain/metric/unit rules project telemetry into NORMAL, WARNING, CRITICAL or UNKNOWN states.
6. **Policy:** deterministic exact-action/exact-target approval check for consequential simulation requests.
7. **Simulation:** allowed actions create a persistent SIMULATED execution record only.
8. **Scenario runner:** baseline, degraded and critical synthetic scenarios generate and persist events for robotics, telecom and facilities in one API request.
8. **Tests:** unit and API integration tests exercise cross-domain states, validation, duplicate events, authorization and audit behavior.

## Logical layers and future adapters

- Device/protocol adapters: the MQTT observation envelope and HTTPS forwarding boundary are implemented; live broker connection, mutual TLS, broker ACLs, ROS 2, OPC UA and vendor-specific gateways remain planned.
- Perception: computer vision, thermal analytics, telemetry and spatial inputs (planned domain integrations).
- Intelligence: anomaly detection, predictive models, multimodal reasoning and richer digital-twin context (planned).
- Policy and orchestration: deterministic authorization, risk tiering, workflow and trusted approval verification.
- Execution adapters: simulation first; physical adapters require independent safety engineering, hardware-in-the-loop testing and formal acceptance.
- Governance and observability: identity, audit, metrics, model lineage and incident evidence.

## Domain separation

Robotics, telecom and facilities are bounded domain adapters over shared platform contracts. The first twin projector uses explicit sample rules for robot battery, telecom cabinet temperature and facility rack inlet temperature. These thresholds are illustrative and must be replaced with engineering-approved limits for each asset class and operating environment. Unknown metrics and unit mismatches produce UNKNOWN, never a presumed safe state.

## Data flow

Observation -> validation -> persistence -> twin projection -> policy decision -> recommendation or approval request -> simulation record -> audit review.

## Non-goals of this increment

The implementation is not a full 3D digital twin, physics engine, autonomous-control system, trained anomaly detector, enterprise IAM integration, tamper-proof ledger or production OT gateway. Those require separate designs and acceptance evidence.

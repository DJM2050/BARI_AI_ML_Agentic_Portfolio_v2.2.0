# Architecture

## Deployment topology

Hybrid deployment is the target architecture:

- **Edge/on-premises:** sensor gateways, camera/model inference runtimes, MQTT callback handlers, local buffering and protocol adapters. Local safety controls remain independent of the AI platform.
- **Private platform:** authenticated API ingress, validated events, PostgreSQL/SQLite persistence, digital-twin state projection, inspection evaluation, robot mission planning, policy decisions and audit records.
- **Cloud (optional):** model training, fleet analytics, registry and cross-site reporting using governed, minimized data.

The current runnable service is a single-process FastAPI/SQLAlchemy reference implementation. SQLite is the local default; PostgreSQL is available through the optional psycopg driver. Alembic provides versioned migrations for core events, robot missions and vision inspection records. No HA deployment, distributed event bus or cloud workload is connected.

## Implemented service slice

1. **API ingress:** FastAPI endpoints with explicitly configured shared API-key authentication.
2. **MQTT event bridge:** broker-independent topic/payload validation and HTTPS forwarding into the observation API.
3. **Perception contract:** structured detector outputs are validated and mapped into domain-specific inspection findings; image loading and model inference remain external provider responsibilities.
4. **Contracts:** typed domain observations, action classes, robot mission requests, detector results and bounded input validation.
5. **Persistence:** observations, decision audits, simulated executions, robot mission records and inspection findings.
6. **Twin projection:** deterministic domain/metric/unit rules project telemetry into NORMAL, WARNING, CRITICAL or UNKNOWN states.
7. **Vision evaluation:** explicit domain/label/confidence rules produce explainable findings and recommendations for telecom, facilities and robotics.
8. **Robot planning:** deterministic A* grid navigation checks obstacles and an illustrative battery reserve; it does not issue movement commands.
9. **Scenario runner:** baseline, degraded and critical synthetic scenarios generate and persist events across three domains.
10. **Validation:** unit tests, API integration tests, database migration checks, Compose validation and CLI simulations.

## Logical flow

Observation or detector result -> schema and bounds validation -> persistence -> twin/perception evaluation -> deterministic policy -> human review/approval where applicable -> simulation record -> audit review.

## Domain separation

Robotics, telecom and facilities use shared contracts but separate rules:

- Robotics: simulated battery telemetry, restricted-zone/person detection, obstacle findings and A* grid routing.
- Telecom: cabinet temperature telemetry, corrosion/cable damage/missing hardware/antenna alignment findings.
- Facilities/data centers: rack inlet temperature telemetry, hot spot/smoke/water leak/blocked vent/door state findings.

Thresholds and confidence rules are illustrative sample policy. They must be calibrated and approved for actual asset classes, camera placement, lighting, sensor units and operating environments. Unknown metrics or unclassified detections produce UNKNOWN rather than an assumed safe state.

## Device and execution boundaries

The MQTT adapter does not connect to a broker or authenticate publishers. The operator must configure TLS/mTLS, per-device identity, topic ACLs, QoS/reconnect policy and network segmentation before live telemetry is trusted.

The current robot planner is a two-dimensional four-neighbour grid-world algorithm. It does not model localization error, kinematics, braking distance, acceleration, sensor latency, 3D geometry or physical battery behavior. ROS 2/Nav2, Gazebo and Isaac Sim are not integrated.

The service does not expose physical actuator, drone, RAN, facility controller or vendor-control endpoints. No external write is authorized by an AI model.

## Non-goals of this increment

This implementation is not a full 3D digital twin, physics engine, deployed computer-vision model, live MQTT broker service, OPC UA gateway, enterprise IAM integration, tamper-proof ledger, safety-certified control system or production OT deployment. Those require separate designs and acceptance evidence.

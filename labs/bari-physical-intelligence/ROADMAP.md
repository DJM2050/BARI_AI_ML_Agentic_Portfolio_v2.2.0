# Roadmap

## Foundation — implemented
- Shared typed observation and action contracts.
- Synthetic simulation for robotics, telecom and facilities.
- Deterministic policy engine and exact-scope approval envelope checks.
- API-key-protected FastAPI service.
- SQLAlchemy persistence for observations, audit decisions and simulated executions.
- SQLite local mode and optional PostgreSQL driver.
- Rules-based domain-aware digital-twin telemetry projection.
- Unit, API and scenario tests plus GitHub Actions CI.

## Simulation and digital-twin expansion
- ROS 2 and Gazebo adapter prototypes.
- Isaac Sim integration evaluation.
- Scenario library for robot navigation, tower inspection and data-center environmental events.
- 3D asset/state model, spatial context and event replay.
- Hardware-in-the-loop test harness (simulation and test equipment only until approved).

## Edge and platform integration
- Live MQTT broker client, per-device identity, mutual TLS, broker ACL and QoS/reconnect policy.\n- OPC UA gateway with authenticated device identity.
- Durable local buffering and controlled synchronization.
- OpenTelemetry traces, metrics and structured logs.
- Tenant isolation, site-level authorization, schema evolution and database migrations.
- Enterprise identity and trusted approval verification.

## Intelligence and analytics
- Integrate actual computer-vision detector providers and labeled, representative datasets.\n- Calibrate confidence thresholds and evaluate precision/recall by asset, camera and operating condition.
- Time-series anomaly detection and predictive maintenance.
- Model evaluation, calibration, drift monitoring and human-reviewed recommendations.

## Controlled pilots
- Independent cyber-physical threat modeling and safety review.
- Domain-specific operating limits and work procedures approved by qualified owners.
- Physical hardware integration only after hazard analysis, safety case approval, hardware interlocks and formal customer/site acceptance.

All phases are subject to validation. No dates or production readiness are implied by this roadmap.

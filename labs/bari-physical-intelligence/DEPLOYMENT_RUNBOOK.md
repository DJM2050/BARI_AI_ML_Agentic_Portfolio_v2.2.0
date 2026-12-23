# Deployment Runbook — Simulation and API Service

## Scope

This runbook deploys the current BARI PI API and PostgreSQL database as a local/private reference stack. The API exposes observation, twin-state, decision, audit and simulation endpoints only. It is not an OT gateway and cannot control a robot, drone, telecom site or facility controller.

## Prerequisites

- Docker Engine and the Docker Compose plugin.
- A host with patching, access control, backup and monitoring responsibilities assigned.
- A reverse proxy and TLS termination before any authorized remote access.
- High-entropy API and database credentials stored outside source control.

## Configure and start

```bash
cp .env.example .env
# Edit .env: replace every placeholder; keep the PostgreSQL password URL-safe
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 api
```

The API is published on host loopback only at `127.0.0.1:8000`. PostgreSQL is not published on a host port. Do not expose the API directly to the public internet. For remote access, use a managed ingress/reverse proxy with TLS, network policy, authentication controls and rate limiting.

## Verify

```bash
set -a
. ./.env
set +a
curl --fail http://127.0.0.1:8000/health
curl --fail \
  -H "X-API-Key: $BARI_PI_API_KEY" \
  http://127.0.0.1:8000/v1/observations
```

The health endpoint checks database connectivity. The authenticated API endpoints require the configured shared API key.

## Operations

- Review container health and logs; alert on repeated restarts and database connection failures.
- Back up the PostgreSQL volume using an approved consistent backup process and test restore procedures.
- Rotate the database credential and API key through a controlled change; restart services after updating secrets.
- Pin container image versions/digests and scan the application and base images before controlled deployment.
- The container entrypoint applies Alembic migrations before starting the API. Review new migration scripts and back up the database before every upgrade.
- Preserve audit exports in a separately controlled system before relying on them for regulated or contractual evidence.

## Known limitations

- Local development/test mode uses SQLAlchemy metadata creation by default; Compose disables it and relies on the versioned Alembic migration.
- Shared API-key authentication is not user identity, enterprise RBAC or device identity.
- Supplied approval envelopes are not cryptographically signed or verified against an enterprise approval authority.
- Audit rows are not tamper-proof or immutable storage.
- Single-instance service; high availability, horizontal scaling, distributed event streaming and disaster-recovery targets are not implemented.
- The sample thresholds in the digital-twin projector are illustrative, not approved operating limits.
- No real hardware, ROS 2, Gazebo, Isaac Sim, MQTT or OPC UA integration is connected.

Do not promote this stack to production OT or safety-critical use until the architecture, identity, authorization, audit, resilience, migrations, performance, threat model and domain-specific safety case have passed independent review.

# BARI Physical Intelligence (BARI PI)

**BARI Technologies** · Physical AI, Autonomous Systems & Intelligent Infrastructure

BARI PI is a hybrid, simulation-first reference platform connecting robotics and autonomous systems, telecom infrastructure, and data-center/industrial facilities through shared event intelligence, governed decisions, audit evidence and digital-twin-ready contracts.

This implementation is an additive platform lab within the canonical BARI Technologies portfolio. It does not replace or duplicate existing AI, telecom, cybersecurity or infrastructure projects.

## Current implementation status

| Capability | Status |
|---|---|
| Shared observation contracts and synthetic telemetry | Implemented |
| FastAPI observation, decision, audit and simulation endpoints | Implemented |
| SQLAlchemy persistence (SQLite local; PostgreSQL driver optional) | Implemented |
| Alembic versioned schema migration | Implemented |
| API-key authentication and bounded request validation | Implemented |
| Exact-scope approval gate for consequential simulated actions | Implemented |
| Audit and simulated execution persistence | Implemented |
| Rules-based cross-domain digital-twin state projection | Implemented |
| Persisted baseline/degraded/critical scenario runner | Implemented |
| Automated unit, digital-twin and API integration tests | Included |
| Non-root container and private PostgreSQL Compose template | Included |
| ROS 2, Gazebo, Isaac Sim adapters | Planned; not connected |
| Drone/robot hardware and real facility integrations | Not connected |
| Production deployment, tamper-proof audit and certification | Not claimed |

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[api,dev]"
export BARI_PI_API_KEY="replace-with-a-secret-from-your-secret-manager"
export BARI_PI_DATABASE_URL="sqlite:///./bari-pi.db"
bari-pi-api
```

OpenAPI documentation is available at `http://127.0.0.1:8000/docs`. The API binds to localhost by default. Set `BARI_PI_HOST` and `BARI_PI_PORT` explicitly for a controlled deployment.

For PostgreSQL, install `python -m pip install -e ".[api,postgres,dev]"` and use a URL such as `postgresql+psycopg://user:password@db-host:5432/bari_pi`. Supply credentials through a secret manager or protected environment; do not commit secrets.

For a local containerized hybrid reference stack, copy `.env.example` to `.env`, set its secrets, then run `docker compose up --build -d`. The container entrypoint applies Alembic migrations before starting the API. See the [deployment runbook](DEPLOYMENT_RUNBOOK.md). The sample publishes the API on host loopback and keeps PostgreSQL off host ports.

Run tests and the synthetic CLI:

```bash
python -m unittest discover -s tests -v
bari-pi
```

## API surface

All `/v1` endpoints require the `X-API-Key` header. `/health` is a minimal unauthenticated readiness check.

| Endpoint | Purpose |
|---|---|
| `POST /v1/observations` | Validate and persist a domain observation |
| `GET /v1/observations` | Filter observations by domain/source |
| `GET /v1/twin/state` | Project stored observations into domain-aware risk states |
| `POST /v1/simulations/scenarios/{scenario_name}` | Run baseline, degraded or critical synthetic events across all three domains and persist them |
| `POST /v1/actions/evaluate` | Evaluate policy and persist a decision audit |
| `POST /v1/simulations/actions` | Execute an allowed action in the simulation ledger only |
| `GET /v1/audit` | Read decision audit records |
| `GET /v1/simulations/executions` | Read simulated execution records |

## Architecture

```mermaid
flowchart TD
  A[Robotics / Telecom / Facilities adapters] --> B[Validated observation API]
  B --> C[(SQL persistence)]
  C --> T[Digital-twin state projection]
  C --> D[Policy evaluation]
  D --> E{Exact policy outcome}
  E -->|Allowed| F[Simulation execution ledger]
  E -->|Denied| G[Audit only]
  D --> H[(Decision audit)]
  F --> H
```

## Design and safety boundaries

- Sensor observations and agent messages are untrusted input.
- Timestamps must be timezone-aware; event identifiers are unique and duplicate ingestion returns HTTP 409.
- API requests require an explicitly configured API key; there is no built-in default credential.
- Consequential actions fail closed unless a supplied approval matches the exact action and target and has not expired. The current API does not authenticate the named approver or verify signed approval evidence.
- The API can write only a simulated execution record. It has no physical-device or vendor-control adapter.
- The current approval envelope is caller-supplied; the named approver is not authenticated and the envelope is not signed or verified by an enterprise approval authority.
- Database audit rows are application append-only, not cryptographically immutable or tamper-proof.
- Physical safety functions remain independent: emergency stops, safety PLCs, certified motion controllers and hardware interlocks are outside this software's authority.
- Digital-twin risk states use explicit sample thresholds; they are not trained models, calibrated site alarms, 3D physics simulation or evidence of physical safety.
- Simulation results are not evidence of physical safety or operational readiness.
- Synthetic fixtures only; do not place customer, employee, site-security or production telemetry in this lab.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Security and governance](SECURITY_AND_GOVERNANCE.md)
- [Safety case](SAFETY_CASE.md)
- [Deployment runbook](DEPLOYMENT_RUNBOOK.md)
- [Roadmap](ROADMAP.md)

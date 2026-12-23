# BARI Physical Intelligence (BARI PI)

**BARI Technologies** · Physical AI, Autonomous Systems & Intelligent Infrastructure

BARI PI is a hybrid, simulation-first reference platform connecting three operational domains through shared perception, event intelligence, policy enforcement, orchestration and observability:

1. Robotics and autonomous systems
2. Telecom infrastructure
3. Data-center and industrial facilities

This implementation is an additive platform lab within the canonical BARI Technologies portfolio. It does not replace or duplicate the portfolio's existing AI, telecom, cybersecurity or infrastructure projects.

## Current implementation status

| Capability | Status |
|---|---|
| Domain-neutral physical observation/event model | Implemented |
| Deterministic synthetic telemetry simulator | Implemented |
| Risk classification and policy decision | Implemented |
| Human-approval gate for consequential actions | Implemented |
| Safe-action execution boundary (simulation only) | Implemented |
| Unit tests and GitHub Actions CI | Included |
| ROS 2, Gazebo, Isaac Sim adapters | Planned; not connected |
| Drone/robot hardware and real facility integrations | Not connected |
| Production deployment and certification | Not claimed |

## Quick start

Requires Python 3.11+.

```bash
python -m unittest discover -s tests -v
PYTHONPATH=src python -m bari_pi.cli
```

No external services, hardware, cloud account or network access are required.

## Architecture

```mermaid
flowchart TD
  A[Simulated robots / telecom / facilities] --> B[Observation contract]
  B --> C[Event normalization]
  C --> D[Deterministic risk and policy engine]
  D --> E{Action class}
  E -->|Observe / recommend| F[Simulation action]
  E -->|Consequential| G[Human approval required]
  G -->|Approved exact scope| F
  G -->|Missing / invalid| H[Deny and audit]
  F --> I[Execution ledger]
  H --> I
```

## Design boundaries

- Sensor observations are untrusted input; validate ranges, timestamps and identifiers.
- AI-generated outputs are recommendations, never authority to actuate.
- Consequential operations fail closed unless an approval matches the exact action and target.
- Physical safety functions remain independent: emergency stops, safety PLCs, certified motion controllers and hardware interlocks are outside this software's authority.
- Simulation results are not evidence of physical safety or operational readiness.
- Synthetic fixtures only; do not place customer, employee, site-security or production telemetry in this lab.

## Domain modules

- `robotics`: simulated mobile robot status and mission events.
- `telecom`: simulated site power, temperature and equipment health.
- `facilities`: simulated rack/environment observations.
- Shared contracts and policy live in `bari_pi`; domain adapters must map vendor protocols into these contracts.

## Roadmap

See [ARCHITECTURE.md](ARCHITECTURE.md), [SECURITY_AND_GOVERNANCE.md](SECURITY_AND_GOVERNANCE.md), [SAFETY_CASE.md](SAFETY_CASE.md) and [ROADMAP.md](ROADMAP.md).

# Safety Case and Operational Boundaries

## Top-level safety claim

The current BARI PI lab cannot command physical hardware. Its only execution target is an in-memory simulation adapter.

## Safety invariants

1. Missing, malformed, stale or out-of-range observations are rejected.
2. A recommendation is not an executable command.
3. Consequential actions require a valid approval bound to the exact action and target.
4. Denied actions produce an audit decision and no execution side effect.
5. Software policy is not a substitute for certified safety controls.

## Hazard controls for future physical integration

| Hazard | Required control before physical pilot |
|---|---|
| Unintended motion | Independent safety-rated stop, bounded speed/force, protected zones |
| Incorrect maintenance action | Work-order validation, lockout/tagout and qualified human approval |
| Sensor spoofing | Device identity, plausibility checks, redundant sensing and anomaly detection |
| Network loss | Local safe state, watchdogs and deterministic fallback |
| Model error | Non-AI safety envelope, human oversight and validated operating domain |
| Unauthorized command | Mutual authentication, least privilege, replay protection and signed commands |

The current API approval envelope contains caller-supplied approver data and does not authenticate the named person or verify signed approval evidence. It must not be accepted as trusted authorization for a physical action.

The MQTT adapter validates event shape and topic/payload consistency but does not authenticate the publisher. The transport operator must enforce broker authentication, TLS/mTLS, topic ACLs, network segmentation and device identity before live telemetry is trusted.\n\n## Release gate

No physical actuator adapter may be enabled until a domain-specific hazard analysis, safety requirements, independent verification, operational procedures, hardware interlocks and customer/site authorization have been reviewed and approved.

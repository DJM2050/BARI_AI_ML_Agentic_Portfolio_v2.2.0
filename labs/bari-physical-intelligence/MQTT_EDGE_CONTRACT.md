# MQTT Edge Observation Contract

## Scope

This contract defines how an MQTT client's message callback can normalize edge telemetry into the BARI PI observation API. The implementation is broker-independent: it does not create a broker client, subscribe to topics, provision certificates or configure ACLs.

## Topic format

```text
bari/v1/observations/{domain}/{source_id}
```

Supported domain path segments:

- `robotics`
- `telecom`
- `facilities`

The `domain` and `source_id` in the payload must exactly match the topic. Wildcard topic segments are not accepted by the gateway.

## Payload schema v1

```json
{
  "schema_version": 1,
  "event_id": "site-01-telemetry-000001",
  "domain": "telecom",
  "source_id": "site-01",
  "metric": "cabinet_temperature",
  "value": 43.5,
  "unit": "celsius",
  "observed_at": "2026-12-23T14:00:00+03:00",
  "quality": 0.98
}
```

Required fields: `schema_version`, `event_id`, `domain`, `source_id`, `metric`, `value`, `unit`, `observed_at`.

Optional field: `quality` (defaults to 1.0 and must be within 0..1).

Unknown fields, non-finite numbers, naive timestamps, invalid units/identifiers, oversized messages and topic/payload mismatches are rejected. The event is converted into the shared typed `Observation` contract before it reaches the sink.

## Callback integration example

```python
from bari_pi.mqtt_gateway import HttpObservationSink, MQTTObservationGateway

sink = HttpObservationSink(
    base_url="https://bari-pi-api.example.internal",
    api_key=load_secret("BARI_PI_API_KEY"),
)
gateway = MQTTObservationGateway(sink)

def on_message(client, userdata, message):
    try:
        gateway.ingest(message.topic, message.payload)
    except Exception:
        # Replace with structured, redacted logging and a bounded retry/dead-letter policy.
        # Do not log credentials or full payloads containing sensitive operational data.
        raise
```

Register `on_message` with the selected MQTT client after its transport and identity controls are configured. The example is an integration seam, not a complete subscriber deployment.

## Delivery and duplicate handling

- The gateway maintains a bounded process-local deduplication window for event IDs and concurrent in-flight forwarding.
- The API persists observations with a unique `event_id`; database uniqueness is the durable duplicate guard across process restarts.
- An API HTTP 409 is surfaced as `DuplicateEventError`.
- A sink failure does not mark the event as accepted locally.
- QoS, retained-message policy, reconnect behavior, back-pressure, dead-letter storage and ordering guarantees must be selected for each environment.

## Required security controls before live broker use

1. TLS with per-device mutual TLS certificates or an approved device identity provider.
2. Broker-side topic ACLs restricting each device to its own domain/source topic.
3. Credential and certificate rotation, revocation and inventory ownership.
4. Network segmentation between device/OT networks, gateway and platform services.
5. Explicit QoS, retry, rate and payload-size limits; reject retained command topics.
6. HTTPS between gateway and BARI PI API. The API key is transmitted in the `X-API-Key` header, not the payload or URL.
7. Structured audit of connection identity, delivery outcome and rejection reason, with sensitive payload data minimized.

The current sink requires HTTPS except for loopback development. The API key remains a shared prototype credential; replace it with per-workload identity and scoped authorization before production.

## Implementation status

Implemented: strict topic/payload validation, event normalization, bounded message size, local duplicate suppression and HTTPS API forwarding.

Not implemented: broker connection, Paho client lifecycle, device mTLS, ACL provisioning, QoS/retry/dead-letter operations, production secrets integration or OT network deployment.

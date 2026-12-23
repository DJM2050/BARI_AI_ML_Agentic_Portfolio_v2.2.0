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
from bari_pi.outbox import DurableObservationOutbox

outbox = DurableObservationOutbox("/var/lib/bari-pi/edge-outbox.sqlite")
gateway = MQTTObservationGateway(outbox.enqueue)

sink = HttpObservationSink(
    base_url="https://bari-pi-api.example.internal",
    api_key=load_secret("BARI_PI_API_KEY"),
)

def on_message(client, userdata, message):
    # Strictly validate and durably store the observation before returning from the callback.
    gateway.ingest(message.topic, message.payload)

# A separate supervised scheduler/reconnect loop calls this periodically.
report = outbox.flush(sink, batch_size=50)
```

Register `on_message` with the selected MQTT client after its transport and identity controls are configured. Flush from a separate supervised scheduler; do not perform remote HTTP delivery inside the broker callback. This is an integration seam, not a complete subscriber deployment. See [EDGE_OUTBOX_RUNBOOK.md](EDGE_OUTBOX_RUNBOOK.md).

## Delivery and duplicate handling

- The gateway maintains a bounded process-local deduplication window for event IDs and concurrent in-flight forwarding.
- The API persists observations with a unique `event_id`; database uniqueness is the durable duplicate guard across process restarts.
- `POST /v1/observations` returns HTTP 201 for a new event, HTTP 200 when an existing event ID is retried with identical normalized content, and HTTP 409 when that ID is reused with changed content.
- `POST /v1/observations/batch` accepts 1–250 unique event IDs atomically. Identical replays do not create duplicate rows; any changed-content conflict rejects the complete batch.
- The HTTP sink accepts 200 and 201 as successful acknowledgements. A changed-content 409 is surfaced as `DuplicateEventError` and must be investigated.
- A sink failure does not mark the event as accepted in the process-local gateway.
- The optional SQLite outbox persists validated events, retries with bounded exponential backoff and retains dead-letter metadata after the configured attempt limit. It is at-least-once delivery, not exactly-once transport.
- The outbox has no scheduler, MQTT subscriber, automatic retention/TTL or byte-level disk quota. It enforces a configurable row capacity and exports fixed aggregate gauges, but integrators must supervise flush scheduling and monitor queue age and actual disk/WAL capacity.
- QoS, retained-message policy, reconnect behavior, back-pressure, broker-side dead-letter storage and ordering guarantees must be selected for each environment.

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

Implemented: strict topic/payload validation, event normalization, bounded message size, process-local duplicate suppression, exact-content API idempotency, atomic batch ingestion, durable SQLite outbox with retry/dead-letter controls, and authenticated HTTPS forwarding.

Not implemented: broker connection, Paho client lifecycle, device mTLS, ACL provisioning, managed QoS/reconnect scheduling, production secrets integration or OT network deployment.

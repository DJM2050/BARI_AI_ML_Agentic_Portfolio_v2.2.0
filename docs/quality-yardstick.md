# Engineering Quality Yardstick

A change is considered high quality only when it improves the user-facing flow without creating hidden maintenance or operating cost.

## Review dimensions

1. **User impact** — correctness, reliability, latency, understandable failure modes.
2. **Maintenance cost** — readable diff, low duplication, bounded complexity, documented decisions, tests that make future modification safer.
3. **Operating cost** — requests/operation, expensive calls, infrastructure consumption, AI inference cost, retry amplification.
4. **Change safety** — regression tests, scoped permissions, rollback or escalation path, independent verification for agent-produced work.
5. **Context durability** — intent, boundaries, alternatives and trade-offs are preserved so another engineer can change the system later.

## AI-generated work policy

AI output is a candidate contribution, not an accepted change. A human remains responsible for scope, risk acceptance, metric claims and final merge. Generated work must pass automated checks and should be independently reviewed when it changes security, reliability, cost or public behavior.

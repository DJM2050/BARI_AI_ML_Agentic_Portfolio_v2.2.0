# AI-Generated Change Rejected / Reworked

## Candidate AI proposal
For the repeated profile lookup, an AI coding agent proposed introducing a process-wide cache with TTL, cache invalidation hooks, a new cache abstraction, and an external cache dependency.

## Review decision
**Rejected.** The proposal solved a request-local duplication problem with cross-request state and additional operational complexity.

## Risk identified
- Cache invalidation could return stale profile data.
- A new dependency increases deployment and failure surface.
- The change would be harder to review than the defect itself.
- It would obscure the actual quality metric: repeated requests within one operation.

## Reworked change
Load the user record once inside the existing operation and reuse the result. This preserves behavior, reduces requests from 2 to 1, has no invalidation problem, and remains understandable in one diff.

## Principle demonstrated
AI output is reviewed for maintainability and operating cost, not accepted merely because it is functionally correct.

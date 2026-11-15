# Shared rate limiting (optional)

JARVIS keeps its current in-process rate limiter when no shared backend is configured.
For deployments with multiple workers or instances, configure an Upstash-compatible
Redis REST endpoint so authenticated API and public-chat limits are enforced atomically
across instances.

Set these two environment variables in the hosting provider's secret manager:

- `JARVIS_RATE_LIMIT_REDIS_URL`: HTTPS REST endpoint for the Redis database.
- `JARVIS_RATE_LIMIT_REDIS_TOKEN`: bearer token for that endpoint.

Do not put either value in source control, client-side code, logs, or issue reports.
No Redis database is provisioned by this repository, and no paid service is enabled
automatically. Keep the existing single-instance limiter if a shared endpoint is not
available.

When either variable is configured, both must be valid. JARVIS fails closed with
HTTP 503 if the shared limiter is unavailable; it does not silently fall back to a
per-process quota that could be bypassed by routing across instances.

The current API still uses a single owner token and shared personal memory by default.
It is a single-owner deployment, not a multi-tenant account system. Do not issue the
same token to unrelated users or expose authenticated endpoints as a public service.
Multi-user identity and per-user memory isolation require a separate reviewed change.

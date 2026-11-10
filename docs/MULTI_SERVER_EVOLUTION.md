# JARVIS Multi-Server and Safe Evolution Plan

## Goal

Run JARVIS as a portable, multi-instance service with optional worker nodes and a reviewed self-improvement pipeline. A second server is a separate deployment owned or explicitly authorized by the operator; it is not free compute automatically and must have its own runtime, secrets, limits, and monitoring.

## Deployment roles

- **Primary API**: existing `jarvis_cloud.py`, HTTPS, authentication, health endpoint, bounded public chat.
- **Worker node**: a separate process/container for queued background jobs; only accept authenticated, signed/authorized job envelopes. The worker is not enabled by this document alone.
- **Persistent state**: move critical mission/memory state to shared durable storage before claiming cross-instance consistency. Local JSON files are not a multi-server database.
- **AI providers**: use the existing provider router and server-side credentials; configure per-provider quotas/timeouts and a free-first policy.
- **Monitoring**: health checks, structured logs without tokens/prompts by default, error rates, job retries, and cost/quota alerts.

## Safe evolution loop

1. Collect opt-in, minimized feedback and task outcomes; do not upload private files or conversation history by default.
2. Turn a candidate improvement into a Git branch and a small pull request.
3. Run lint, unit, integration, dependency/security, and regression tests in isolated CI.
4. Require human review for changes to authentication, permissions, data handling, network access, tool execution, deployment configuration, or secrets.
5. Deploy to a staging instance first; run health and smoke checks.
6. Promote only a known tested commit, with rollback to the last healthy release.
7. Record the commit, test evidence, deployment status, and rollback information.

## Reliability and security gates

- Never distribute API keys, access tokens, or private user data to a worker unnecessarily.
- Use TLS between services, short-lived worker credentials, least-privilege identities, request signatures, replay protection, idempotency keys, bounded payloads, and per-job timeouts.
- Do not expose arbitrary shell, Python, repository write, or operating-system control to model output.
- Treat model-generated plans and code as untrusted. No model may approve its own production deployment.
- Make retries bounded and idempotent; use a durable queue and shared database before multi-instance task claims.
- Keep a kill switch and health-based rollback.
- Free-tier providers/hosts may sleep, throttle, change quotas, or discontinue free service. Never promise continuous free compute or guaranteed uptime.

## Implementation status

This document is an architecture and completion checklist, not proof that a second server, distributed queue, shared database, automatic deployment, or self-modifying agent is already live. Each role must be implemented, tested, and deployed separately before it is described as operational.

## Completion criteria

- [ ] Reproducible container image and health endpoint.
- [ ] Second authorized host deployed with its own secret store.
- [ ] Shared durable storage and migrations tested across two instances.
- [ ] Authenticated worker protocol with replay protection and idempotency.
- [ ] Queue retries, dead-letter handling, and concurrency limits.
- [ ] CI tests cover provider outage, duplicate jobs, and unauthorized worker calls.
- [ ] Staging smoke tests and documented rollback.
- [ ] No secrets or sensitive prompts in logs.
- [ ] Operator-approved release process; no unattended production self-modification.

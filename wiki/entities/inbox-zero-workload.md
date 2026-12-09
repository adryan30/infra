---
title: Inbox Zero Workload
type: entity
tags: [workload, inbox-zero, oauth, redis, sphere]
updated: 2026-12-09
sources:
  - docs/adr/0005-inbox-zero-exposure-and-redis.md
---

# Inbox Zero Workload

Shardblade Workload exposed at `inbox.adryan.me`, deployed from its Pinned upstream Helm chart with Sphere Postgres, BullMQ, Google/Gmail integration, and OpenRouter LLMs (`docs/adr/0005-inbox-zero-exposure-and-redis.md`).

## Architectural Decisions

- **Public auth without mesh oauth2-proxy:** Relies on Inbox Zero's own Google OAuth plus an `AUTH_ALLOWED_EMAILS` allowlist instead of double-gating behind Istio `oauth2-proxy`.
- **Workload-local Redis:** Runs chart Redis + HTTP bridge (Upstash-shaped) with extractable auth/prefix seams rather than standing up a single-tenant shared Redis platform service. Revisit only if a second consumer appears.
- **Database:** Uses Sphere for Postgres per [[workload-architecture]].

## Related

- [[shardblade-cluster]]
- [[workload-architecture]]
- [[pins-and-sizing-policy]]

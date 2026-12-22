---
title: Pins & CPU Sizing Policy
type: concept
tags: [renovate, pins, cpu, prometheus, capacity]
updated: 2026-12-22
sources:
  - CONTEXT.md
  - docs/adr/0004-renovate-pin-updates.md
  - docs/adr/0008-cpu-request-sizing-policy.md
  - renovate.json
  - docs/research/stage-kps-and-netbird-majors.md
---

# Pins & CPU Sizing Policy

Operational policies keeping [[shardblade-cluster]] up to date without uncontrolled drift or node CPU over-commitment.

## Pin Management via Renovate (`docs/adr/0004-renovate-pin-updates.md`)

- Desired versions live as **Pins** (explicit image tags / chart `targetRevision`) in the App-of-apps; Argo **Sync** applies git continuously while Renovate handles version discovery on a weekly schedule (`before 9am on monday`, 3-day `minimumReleaseAge`, `rebaseWhen: "conflicted"`, `prConcurrentLimit: 5`).
- **Automerge:** `ghcr.io/adryan30/botato` patch/minor Pins automerge immediately (ungrouped, no schedule/soak delay); non-critical Workload patch Pins batch into `workloads (patch)` and automerge weekly (requires `helm-template` CI check + branch protection).
- **Propose-only:** Non-critical Workload minor Pins batch into `workloads (minor)`; platform/operator non-major Helm `targetRevision` bumps batch into `platform (non-major)` (Istio stays in `istio monorepo`; Longhorn patches-only); majors open individually.
- **Lockstep `securo` group:** `securo` (`templates/apps/securo.yaml`) groups its chart (`argocd`) and backend/frontend image (`custom.regex`) Pins into a single `securo` PR so they never drift.
- **Floats** (`latest` / `preview`) remain unmanaged by Renovate.
- **Staged majors (#240):** Istio upgrades one minor at a time; `kube-prometheus-stack` `96` and NetBird chart `2` stay unbumped pending [[source-stage-kps-and-netbird-majors]]; External Secrets stays `2.15.0` until a later `3.0.0` PR.

## Prometheus p95 CPU Request Sizing (`docs/adr/0008-cpu-request-sizing-policy.md`)

- Never leave platform components on upstream chart CPU defaults (which previously pushed node CPU commitment to 92–97% at 14–38% actual usage).
- Size CPU requests from observed **p95 CPU usage** over Prometheus's retention window (~10 days in `kube-prometheus-stack`):
  - **Standard components:** `1.3–1.5×` observed p95.
  - **Auth- and storage-critical components** (Keycloak, [[vault-and-eso|Vault]], cert-manager, Longhorn): **`≥2×`** headroom to avoid outage blast radius.
- Any deviation must be justified in the Application's PR description.

### Notable Sizing Baseline (2026-12-20)

- **Istio sidecar proxy:** `global.proxy.resources.requests.cpu: 15m`.
- **`istiod`:** memory request `512Mi` (with `istio-cni` CPU request `10m`).
- **`securo`:** CPU request `15m`.
- **Prometheus:** CPU request `300m` (7d p95 `204m`), memory request `4Gi` (7d working-set p95 `1.99Gi`), PVC `16Gi`, `retentionSize` `12GB`.
- **Keycloak:** CPU request `25m` (7d p95 `5.3m`, already `≥2×` auth-critical).
- **Reloader / Tailscale operator / Alertmanager / Prometheus Operator:** CPU requests `2m` / `3m` / `2m` / `5m`.

## Related

- [[shardblade-cluster]]
- [[workload-architecture]]
- [[vault-and-eso]]
- [[inbox-zero-workload]]
- [[source-stage-kps-and-netbird-majors]]

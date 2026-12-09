---
title: Workload Architecture
type: concept
tags: [workload, workload-pack, app-of-apps, helm, argocd]
updated: 2026-12-09
sources:
  - CONTEXT.md
  - docs/adr/0002-workload-application-shell.md
  - docs/adr/0003-workload-enablement-pack.md
  - docs/adr/0006-workload-pack-multisource.md
---

# Workload Architecture

Three-ADR design governing how Workloads are declared, gated, and extended inside [[shardblade-cluster]]'s **App-of-apps** chart.

## 1. Hybrid Application Shell Helpers (`docs/adr/0002-workload-application-shell.md`)

- Each Workload keeps its own file under `templates/apps/` with plain YAML `source` / `valuesObject` for diff/blame locality.
- Shared Helm helpers render boilerplate (`finalizers`, destination, automated Sync, retry, `syncOptions`, Istio namespace labels, `revisionHistoryLimit`).
- Every Application declares an explicit `profile` (`workload` = full mesh defaults, `platform` = minimal) rather than inferring from namespace; rare outliers pass explicit `syncPolicy` overrides.

## 2. Fail-Closed Enablement Registry (`docs/adr/0003-workload-enablement-pack.md`)

- `workloads.<name>.enabled` plus an ingress list (host / oauth / backend) in chart values acts as the single gate for both the Application and all platform companions (VirtualService, ExternalSecrets, oauth host membership, mounts).
- Missing registry keys fail the Helm render (fail-closed). Chart-local scale-to-zero is not disablement.
- Platform companions stay in their domain trees (Istio, ESO, mounts); Sphere roles, Databases, and password generation belong to Sphere and outlive Workload disablement.
- Generic Workloads often use [[source-bjw-s-app-template|bjw-s app-template]].

## 3. Workload Packs via Multi-Source (`docs/adr/0006-workload-pack-multisource.md`)

- App-owned extras (upstream chart workarounds, CronJobs, EnvoyFilters) live under `workloads/<name>/` and attach as a second Application source (`git@github.com:adryan30/infra.git`, `targetRevision: HEAD`) so they Sync and appear under the Workload in Argo CD.
- Platform companions stay in App-of-apps domain trees — a Workload pack is not a dump for VirtualServices or ExternalSecrets.

## Related

- [[shardblade-cluster]]
- [[pins-and-sizing-policy]]
- [[inbox-zero-workload]]
- [[netbird-control-plane]]
- [[source-bjw-s-app-template]]

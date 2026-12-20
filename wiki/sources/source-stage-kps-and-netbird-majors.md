---
title: "Source: Stage kube-prometheus-stack and NetBird majors"
type: source
tags: [source, monitoring, netbird, renovate, upgrade]
updated: 2026-12-20
sources:
  - docs/research/stage-kps-and-netbird-majors.md
---

# Source: Stage kube-prometheus-stack and NetBird majors

Distilled from `docs/research/stage-kps-and-netbird-majors.md`.

## Key Takeaways

- Do not merge Renovate #233 (`kube-prometheus-stack` `89.2.4` → `96.9.1`) or #235 (NetBird chart `1.9.0` → `2.0.1`) as pin-only bumps. Current monitoring values still render on 96.9.1; current NetBird 1.x values fail 2.0.1 schema validation.
- kube-prometheus-stack 90+ rewrites kubelet ServiceMonitor auth, 94 disables Alertmanager token automount, 95 fixes Grafana sidecar admin-credential leak (GHSA-w924-56xw-8jfv), and 96 defaults Alertmanager to distroless. CRDs already go through `crds.upgradeJob`.
- NetBird chart 2 moves values under `backend.split.*`, defaults embedded IdP on (this Workload uses Keycloak), and must reuse the existing datastore key, relay secret, and `1Gi` management PVC. `ha.adryan.me` depends on the home peer, so soak HA HTTPS after any control-plane change.
- External Secrets chart 3.0.0 is a separate later bump: `v1beta1` is already gone; `PushSecret` and generators stay on `v1alpha1`.

## Related

- [[shardblade-cluster]]
- [[netbird-control-plane]]
- [[vault-and-eso]]
- [[pins-and-sizing-policy]]

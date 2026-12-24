---
title: Vault & ESO
type: entity
tags: [vault, eso, secrets, security, oidc]
updated: 2026-12-24
sources:
  - docs/agents/vault.md
  - docs/research/vault-auto-unseal.md
  - templates/apps/vault.yaml
  - docs/research/stage-kps-and-netbird-majors.md
---

# Vault & ESO

In-cluster HashiCorp Vault deployment on [[shardblade-cluster]], serving as the central KV v2 secrets store (`kv`) for both cluster Workloads and the companion `adryan30/homelab` repo. Live seal type is **`ocikms`** auto-unseal with Shamir recovery keys.

## Access Paths

- **Operators & agents:** Use `VAULT_ADDR=https://vault.adryan.me` and `vault login` (SSO/OIDC → `operators` policy, full `kv/*` CRUD). Never use `kubectl port-forward` for routine reads/writes (`docs/agents/vault.md`).
- **In-cluster ESO (`ClusterSecretStore` `vault`):** Talks to `http://vault.vault.svc.cluster.local:8200` using Vault's Kubernetes auth method (role `eso`, policy `eso-kv-read` — read-only except `storage/*`, which Sphere's `PushSecret` writes to).
- **Path convention:** KV mount is `kv` (v2); ExternalSecret keys omit the `data/` segment (e.g., `inbox-zero/app` ↔ `vault kv get kv/inbox-zero/app`).
- **Backup credentials:** Historical B2 keys remain at `kv/storage/b2-backups` (ExternalSecrets `longhorn-b2` and `sphere-b2-backup` removed on 2026-12-24 while off-cluster backups are disabled). Never store the application key in git.
- **ESO chart Pin:** stays `2.15.0`. Chart `3.0.0` removes `v1beta1` only; `PushSecret` and `ClusterGenerator` remain `v1alpha1` ([[source-stage-kps-and-netbird-majors]]).

## Seal & Availability Notes

- Single replica `vault-0` with `storage=file` on Longhorn PVC. Live seal is **`ocikms`** (OCI KMS auto-unseal, API-key auth via Secret `vault-oci-kms` from `bootstrap/kms`); Shamir keys are **recovery** keys only. Backend comparison and the completed Shamir migration path are in [[source-vault-auto-unseal]]. Recovery keys and KMS credentials stay out of git.
- Treated as auth/storage-critical under [[pins-and-sizing-policy]] (≥2× CPU request headroom).
- Prometheus scrapes Vault with listener `unauthenticated_metrics_access` and `serverTelemetry.serviceMonitor`; blackbox also probes `https://vault.adryan.me/v1/sys/health` so a sealed Vault pages even if metrics disappear.

## Related

- [[shardblade-cluster]]
- [[source-vault-auto-unseal]]
- [[pins-and-sizing-policy]]
- [[source-stage-kps-and-netbird-majors]]

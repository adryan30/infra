---
title: Vault & ESO
type: entity
tags: [vault, eso, secrets, security, oidc]
updated: 2026-12-20
sources:
  - docs/agents/vault.md
  - docs/research/vault-auto-unseal.md
---

# Vault & ESO

In-cluster HashiCorp Vault deployment on [[shardblade-cluster]], serving as the central KV v2 secrets store (`kv`) for both cluster Workloads and the companion `adryan30/homelab` repo.

## Access Paths

- **Operators & agents:** Use `VAULT_ADDR=https://vault.adryan.me` and `vault login` (SSO/OIDC → `operators` policy, full `kv/*` CRUD). Never use `kubectl port-forward` for routine reads/writes (`docs/agents/vault.md`).
- **In-cluster ESO (`ClusterSecretStore` `vault`):** Talks to `http://vault.vault.svc.cluster.local:8200` using Vault's Kubernetes auth method (role `eso`, policy `eso-kv-read` — read-only except `storage/*`, which Sphere's `PushSecret` writes to).
- **Path convention:** KV mount is `kv` (v2); ExternalSecret keys omit the `data/` segment (e.g., `inbox-zero/app` ↔ `vault kv get kv/inbox-zero/app`).
- **Backup credentials:** Longhorn and Sphere B2 keys live at `kv/storage/b2-backups` and project through ExternalSecrets `longhorn-b2` and `sphere-b2-backup`. Never store the application key in git.

## Seal & Availability Notes

- Single replica `vault-0` with `storage=file` on Longhorn PVC; auto-unseal trade-offs and OSS backends (such as `ocikms` on OCI) are documented in [[source-vault-auto-unseal]].
- Treated as auth/storage-critical under [[pins-and-sizing-policy]] (≥2× CPU request headroom).
- Prometheus scrapes Vault with listener `unauthenticated_metrics_access` and `serverTelemetry.serviceMonitor`; blackbox also probes `https://vault.adryan.me/v1/sys/health` so a sealed Vault pages even if metrics disappear.

## Related

- [[shardblade-cluster]]
- [[source-vault-auto-unseal]]
- [[pins-and-sizing-policy]]

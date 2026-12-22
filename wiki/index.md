# Shardblade Second Brain Index

> Content-oriented catalog of every compiled page in `wiki/`. **Read this first** before grepping or scanning the repo. See `WIKI_SCHEMA.md` for ingest, query, and lint rules. *(Public repo — never place secrets or private data in `raw/` or `wiki/`.)*

## Entities

- [[shardblade-cluster]] — OCI k3s cluster (`shardblade-001/002`), single public repo layout (`bootstrap/` + root App-of-apps), Argo CD Sync, Sphere Postgres, leftover OLM for CloudNativePG and Kiali, Longhorn `v1.11.2` HA/snapshots plus B2 off-cluster backups and PVC rightsizing (Minecraft world kept; empty datadir/backupdir trim-only while scaled to 0), Istio `1.31.6` with HA gateway and istiod, CoreDNS HA, Alertmanager HA, and platform alerting including backup/WAL failure alerts (updated 2026-12-20).
- [[vault-and-eso]] — HashiCorp Vault (`https://vault.adryan.me`) with live `ocikms` auto-unseal + ESO Kubernetes auth (`eso` / `eso-kv-read`), operator OIDC login, Prometheus telemetry, B2 backup credentials at `kv/storage/b2-backups`, no port-forward.
- [[netbird-control-plane]] — Self-hosted NetBird control plane (`netbirdio/helms` + Keycloak OIDC, relay-only TCP/443) paired with `adryan30/homelab`'s exit-node home peer.
- [[inbox-zero-workload]] — `inbox.adryan.me` Workload using app-native Google OAuth + `AUTH_ALLOWED_EMAILS` (no mesh oauth2-proxy), Sphere Postgres, and Workload-local Redis.

## Concepts

- [[workload-architecture]] — Hybrid Application shell helpers (ADR-0002), fail-closed enablement registry & companion gating (ADR-0003), and multi-source Workload packs under `workloads/<name>/` (ADR-0006).
- [[pins-and-sizing-policy]] — Weekly Renovate batching, `workloads (patch)`/`botato` automerge, `securo` lockstep group, `platform (non-major)` group, and Floats (ADR-0004), plus Prometheus p95 CPU sizing incl. platform/Prometheus disk baselines (ADR-0008; updated 2026-12-22).

## Sources

- [[source-vault-auto-unseal]] — Distilled research from `docs/research/vault-auto-unseal.md` (live `ocikms` auto-unseal, Shamir recovery keys, OSS backend comparison).
- [[source-olm-cnpg-kiali]] — Distilled research from `docs/research/olm-cnpg-kiali.md` (leftover OLM still installs CloudNativePG and Kiali; keep until a dedicated migration).
- [[source-rclone-drive-csi]] — Distilled research from `docs/research/rclone-drive-csi-mount.md` (`veloxpack/csi-driver-rclone` Go-embedded CSI driver vs Longhorn CronJob alternative).
- [[source-bjw-s-app-template]] — Distilled research from `docs/research/bjw-s-app-template.md` (`bjw-s-labs` `app-template` channels and usage for generic Workloads).
- [[source-stage-kps-and-netbird-majors]] — Distilled research from `docs/research/stage-kps-and-netbird-majors.md` (staged kube-prometheus-stack `89` → `96` and NetBird chart `1` → `2`; Pins not bumped).

## Syntheses

_No query syntheses filed yet. File durable cross-cutting analyses under `wiki/syntheses/` and register them here._

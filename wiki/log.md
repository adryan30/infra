# Shardblade Second Brain Log

> Append-only chronological audit trail of wiki operations (`seed`, `ingest`, `query`, `lint`). Parse recent entries with `grep "^## \[" wiki/log.md | tail -n 10`.

## [2026-12-09] seed | Bootstrap Karpathy LLM Wiki second brain
- Created `WIKI_SCHEMA.md`, `raw/` (immutable public source inbox), and `wiki/` (`entities/`, `concepts/`, `sources/`, `syntheses/`).
- Seeded initial entity & concept pages from `CONTEXT.md`, `docs/adr/0001`–`0008`, and `docs/agents/vault.md`: `[[shardblade-cluster]]`, `[[vault-and-eso]]`, `[[netbird-control-plane]]`, `[[inbox-zero-workload]]`, `[[workload-architecture]]`, `[[pins-and-sizing-policy]]`.
- Seeded distilled source summaries from `docs/research/`: `[[source-vault-auto-unseal]]`, `[[source-rclone-drive-csi]]`, `[[source-bjw-s-app-template]]`.
- Added `scripts/wiki-lint.py`, Claude Code hooks (`.claude/settings.json` + `.claude/hooks/`), Git pre-commit hook (`.githooks/pre-commit`), and `.helmignore` exclusions.

## [2026-12-20] update | Record cluster hardening, sizing, and pin updates
- Updated `[[shardblade-cluster]]` (`updated: 2026-12-20`) with node containerd relocation/mounts/journald cap and Docker removal on `shardblade-001`, Istio `1.30.10` repo migration/HA/sizing, CoreDNS HPA, Longhorn over-provisioning/2× critical volumes/`daily-snapshot` & `daily-trim` RecurringJobs (Prometheus TSDB opted out of snapshots), `netbird-operator` `0.10.0` webhook namespace exclusions, platform/workload Pin updates (`cert-manager` `v1.22.0` SSA, `securo` `v0.27.0`, `vault` chart `0.35.0` / binary `1.20.4`, `fluxer` `2026.1220.24258`, `lavalink` `4.3.0-alpine`, `t3code` `v0.28.19` with kubectl RBAC), PgAdmin/Crunchy PGO removal, and CI (`tests/*/*.py` + `wiki-lint.py`).
- Updated `[[pins-and-sizing-policy]]` (`updated: 2026-12-20`) with Istio sidecar `15m`, `istiod` `512Mi`, `securo` `15m` sizing updates and the `securo` lockstep Renovate custom regex manager.
- Refreshed `wiki/index.md` catalog summaries for `[[shardblade-cluster]]` and `[[pins-and-sizing-policy]]`.

## [2026-12-20] update | Record Stoat and Percona MongoDB removal
- Updated `[[shardblade-cluster]]` (`updated: 2026-12-20`) with full Stoat teardown, including the leftover `storage/stoat-rs0` MongoDB, Percona operator, and related secrets (#137).

## [2026-12-20] update | Record platform alerting additions
- Updated `[[shardblade-cluster]]` with Telegram Alertmanager, blackbox public HTTPS probes, Watchdog Healthchecks.io heartbeat, and Prometheus scrapes/alerts for Longhorn, Vault, cert-manager, and Sphere.
- Updated `[[vault-and-eso]]` with unauthenticated Prometheus telemetry and the public Vault health probe.
- Refreshed `wiki/index.md` catalog summaries for `[[shardblade-cluster]]` and `[[vault-and-eso]]`.

## [2026-12-20] update | Record Backblaze B2 off-cluster backups
- Updated `[[shardblade-cluster]]` with Longhorn B2 `BackupTarget` / `daily-backup` and Sphere Barman/WAL to bucket `shardblade`, plus restore notes in `docs/agents/backups.md`.
- Updated `[[vault-and-eso]]` with backup credential path `kv/storage/b2-backups`.
- Refreshed `wiki/index.md` catalog summaries for `[[shardblade-cluster]]` and `[[vault-and-eso]]`.

## [2026-12-20] update | Record backup-size reductions
- Updated `[[shardblade-cluster]]` so Sphere volumes stay off Longhorn backup, Barman uses `zstd`, and restore notes mention the snapshot/trim opt-out.

## [2026-12-20] update | Record Longhorn PVC rightsizing
- Updated `[[shardblade-cluster]]` with the 2026-12-20 live PVC shrinks and remaining skip list.
- Added `docs/agents/pvc-rightsizing.md` with the remesure table and migration notes.

## [2026-12-20] update | Record Minecraft empty-volume backup opt-out
- Updated `[[shardblade-cluster]]` so the Minecraft world PVC stays in the default Longhorn backup group, while empty `minecraft-datadir` and `minecraft-backupdir` stay on `daily-trim` only while the server is scaled to 0.
- Refreshed `wiki/index.md` catalog summary for `[[shardblade-cluster]]`.

## [2026-12-20] update | Record backup and WAL failure alerts
- Updated `[[shardblade-cluster]]` with `PrometheusRule/platform-alerts` coverage for Sphere WAL archive failures, stale or missing Sphere backups, Longhorn BackupTarget availability via kube-state-metrics, and Longhorn backup Error state.
- Refreshed `wiki/index.md` catalog summary for `[[shardblade-cluster]]`.

## [2026-12-20] update | Record remaining platform CPU and Prometheus headroom
- Updated `[[pins-and-sizing-policy]]` with Prometheus CPU `300m` / memory `4Gi` / PVC `16Gi`, Keycloak `25m`, and explicit CPU requests for reloader, Tailscale operator, Alertmanager, and Prometheus Operator.

## [2026-12-20] update | Record istiod and Alertmanager HA
- Updated `[[shardblade-cluster]]` with istiod `autoscaleMin: 2` plus preferred hostname anti-affinity, Alertmanager 2-replica gossip HA, and the remaining single-replica Vault, Prometheus, and Keycloak decisions.
- Refreshed the `wiki/index.md` catalog summary for `[[shardblade-cluster]]`.

## [2026-12-20] update | Record Longhorn chart Pin v1.11.2
- Updated `[[shardblade-cluster]]` with the Longhorn chart Pin `v1.11.2` (first #238 step from `v1.10.0`; `v1.11.3` deferred until k3s is `>= v1.34`).
- Refreshed `wiki/index.md` catalog summary for `[[shardblade-cluster]]`.

## [2026-12-20] update | Record live Vault ocikms auto-unseal
- Updated `[[vault-and-eso]]` and `[[source-vault-auto-unseal]]` so they state live Vault seal type `ocikms` with Shamir recovery keys.
- Refreshed `wiki/index.md` catalog summaries for `[[vault-and-eso]]` and `[[source-vault-auto-unseal]]`.

## [2026-12-20] ingest | Record leftover OLM evaluation
- Ingested `docs/research/olm-cnpg-kiali.md` as `[[source-olm-cnpg-kiali]]`: keep OLM because CloudNativePG and Kiali Operator are still Subscription/CSV installs.
- Updated `[[shardblade-cluster]]` with the leftover `olm` namespace and the keep-OLM recommendation.
- Added `[[source-olm-cnpg-kiali]]` to `wiki/index.md`.

## [2026-12-20] ingest | Stage kube-prometheus-stack and NetBird majors
- Distilled `docs/research/stage-kps-and-netbird-majors.md` into `[[source-stage-kps-and-netbird-majors]]`.
- Cross-linked `[[shardblade-cluster]]`, `[[netbird-control-plane]]`, `[[vault-and-eso]]`, and `[[pins-and-sizing-policy]]`; Pins for kube-prometheus-stack `89.2.4`, NetBird chart `1.9.0`, and External Secrets `2.15.0` stay unchanged.


## [2026-12-22] update | Quiet Renovate PR noise
- Updated `renovate.json`, `docs/adr/0004-renovate-pin-updates.md`, and `[[pins-and-sizing-policy]]` to add weekly batching (`before 9am on monday`), 3-day `minimumReleaseAge`, `rebaseWhen: "conflicted"`, `prConcurrentLimit: 5`, grouped `workloads (patch)` (automerge), `workloads (minor)`, `platform (non-major)`, and lockstep `securo` PRs while keeping `ghcr.io/adryan30/botato` immediate.

## [2026-12-23] update | Record CoreDNS OCI resolver guardrails and boot ordering
- Added systemd `dns-order.conf` drop-ins on `shardblade-001` (`k3s.service.d`) and `shardblade-002` (`k3s-agent.service.d`) so k3s waits for `systemd-resolved.service` on boot instead of falling back to `8.8.8.8`.
- Added GitOps `ConfigMap/coredns-custom` (`templates/kube-system/coredns-custom.yaml`) forwarding `oraclevcn.com` to `169.254.169.254` and `CoreDNSHighServfailRate` in `templates/monitoring/rules/platform.yaml`.
- Updated `[[shardblade-cluster]]` (`updated: 2026-12-23`).

## [2026-12-24] update | Disable off-cluster B2 backups and backup alerts
- Disabled Longhorn `defaultBackupStore` / `RecurringJob/daily-backup`, Sphere Barman `spec.backup` / `ScheduledBackup/sphere-daily`, ExternalSecrets `longhorn-b2` / `sphere-b2-backup`, kube-state-metrics `BackupTarget` custom resource state, and the 8 backup/WAL alerts in `templates/monitoring/rules/platform.yaml`.
- Kept local Longhorn `daily-snapshot` / `daily-trim`, Sphere 2-instance replication, Vault `kv/storage/b2-backups`, and existing B2 bucket objects untouched.
- Updated `docs/agents/backups.md`, `tests/backups/test_backups.py`, `[[shardblade-cluster]]`, `[[vault-and-eso]]`, and `wiki/index.md`.

---
title: Shardblade Cluster
type: entity
tags: [shardblade, k3s, argocd, gitops, oci]
updated: 2026-12-23
sources:
  - CONTEXT.md
  - docs/adr/0001-single-public-infra-repo.md
  - docs/agents/git-workflow.md
  - .github/workflows/ci.yaml
  - templates/kube-system/coredns-custom.yaml
  - templates/kube-system/coredns-hpa.yaml
  - templates/storage/longhorn-recurring-jobs.yaml
  - templates/storage/longhorn-backup-labels.yaml
  - templates/storage/sphere.yaml
  - templates/apps/longhorn.yaml
  - templates/apps/minecraft.yaml
  - templates/apps/monitoring.yaml
  - templates/istio/mesh.yaml
  - templates/istio/gateway.yaml
  - templates/apps/blackbox.yaml
  - templates/monitoring/rules/platform.yaml
  - docs/agents/backups.md
  - docs/agents/pvc-rightsizing.md
  - docs/research/olm-cnpg-kiali.md
  - templates/operators/cnpg.yaml
  - templates/operators/kiali-operator.yaml
  - docs/research/stage-kps-and-netbird-majors.md
---

# Shardblade Cluster

Personal k3s Kubernetes cluster running on Oracle Cloud compute (`shardblade-001/002`), managed declaratively from this single public repository `adryan30/infra` (`docs/adr/0001-single-public-infra-repo.md`).

## Repository Layout & Boundaries

- **Bootstrap (`bootstrap/`):** Rarely touched Terraform path installing Argo CD and the root Application; secrets (`*.tfvars`, `*.tfstate*`) stay local and gitignored.
- **App-of-apps (repo root Helm chart):** Continuously **Synced** by Argo CD from `main`. Because `main` is live, all changes must land via feature branch + PR with Conventional Commits (`docs/agents/git-workflow.md`) and pass `helm template . --debug`.
- **CI checks (`.github/workflows/ci.yaml`):** Validates `helm template . --debug`, runs the full `tests/*/*.py` contract test suite, and runs `python3 scripts/wiki-lint.py`.
- **Workload architecture:** See [[workload-architecture]] for Application shell helpers, enablement registry, and Workload packs (`workloads/<name>/`).
- **Platform services:**
  - **Sphere:** Shared CloudNativePG Postgres cluster owning roles, Databases, and password material (Workloads only consume projected credentials). The CloudNativePG operator is still installed via leftover OLM ([[source-olm-cnpg-kiali]]).
  - **Secrets:** [[vault-and-eso]] (`https://vault.adryan.me` + ESO Kubernetes auth; live seal `ocikms`).
  - **Networking / VPN:** Istio gateway + Keycloak OIDC + [[netbird-control-plane]] (with home-network exit node managed separately in `adryan30/homelab`).
  - **Storage & mounts:** Longhorn PVCs + Google Drive CSI research ([[source-rclone-drive-csi]]).
  - **Monitoring:** kube-prometheus-stack `89.2.4` with Telegram Alertmanager; blackbox HTTPS probes; Watchdog heartbeat to Healthchecks.io; scrapes and alerts for Longhorn, Vault, cert-manager, and Sphere. Chart `96.9.1` is staged in [[source-stage-kps-and-netbird-majors]] and is not bumped yet.
- **Maintenance & capacity:** [[pins-and-sizing-policy]] (Renovate Pin bumps and Prometheus p95 CPU sizing).

## Cluster Hardening & Baseline (2026-12-20)

- **Nodes (`shardblade-001`, `shardblade-002`):**
  - Containerd relocated to `/mnt/block-001/k3s-containerd` and `/mnt/block-002/k3s-containerd` (root filesystem `/` at `24.3%` and `10.7%`).
  - Bind mounts configured with `bind,_netdev,x-systemd.requires-mounts-for=...` plus systemd `RequiresMountsFor=` drop-ins on `k3s`/`k3s-agent`.
  - Systemd `dns-order.conf` drop-ins on `k3s.service.d` (`shardblade-001`) and `k3s-agent.service.d` (`shardblade-002`) order k3s after `systemd-resolved.service` (`Wants=` + `After=`) so kubelet never falls back to `8.8.8.8` at boot.
  - `journald` capped at `500M`; Docker removed from `shardblade-001`.
- **Istio `1.31.6`:**
  - Helm chart repo migrated to `https://blob.istio.io/istio-release/charts`.
  - HA `istio-gateway` (`minReplicas: 2` + preferred hostname anti-affinity).
  - HA `istiod` (`autoscaleMin: 2` + preferred hostname anti-affinity); the istiod chart also emits a `PodDisruptionBudget` once the HPA floor is above 1.
  - Sizing: `global.proxy.resources.requests.cpu: 15m`, `istiod` memory request `512Mi`, `istio-cni` CPU `10m` (see [[pins-and-sizing-policy]]).
- **CoreDNS HA & OCI DNS guardrail:** `HorizontalPodAutoscaler` `coredns` (`minReplicas: 2`, `maxReplicas: 4`) plus `ConfigMap/coredns-custom` (`templates/kube-system/coredns-custom.yaml`) forwarding `oraclevcn.com` directly to the OCI VCN resolver (`169.254.169.254`) so VCN search-domain queries never SERVFAIL against public DNS.
- **Longhorn:**
  - Chart Pin `v1.11.2` (`templates/apps/longhorn.yaml`). First stepped upgrade from `v1.10.0` toward issue #238; `v1.11.3` needs Kubernetes `>= v1.34` and this cluster is still k3s `v1.33.5`. Replica count `1`, gzip backup default, B2 `BackupTarget`, instance-manager CPU `6%`, and over-provisioning `150` stay as GitOps values. Renovate still proposes Longhorn patches only.
  - `storageOverProvisioningPercentage: "150"`.
  - 6 critical volumes on 2× replication: `vault`, `grafana`, `netbird-management`, `securo-redis-master`, `t3code-home`, `t3code-workspace`.
  - GitOps `RecurringJob/daily-snapshot` (`03:00Z`, `retain: 3`) and `RecurringJob/daily-trim` (`02:00Z`).
  - Prometheus TSDB opted out of snapshots while retaining `daily-trim`.
  - Minecraft world PVC `minecraft` stays in the default backup group. While the server is scaled to 0 and `minecraft-datadir` / `minecraft-backupdir` are empty, CronJob `longhorn-backup-labels` keeps those volumes on `daily-trim` only.
  - Off-cluster backups to Backblaze B2 bucket `shardblade` (`us-east-005`): Longhorn `BackupTarget` prefix `longhorn/` via `RecurringJob/daily-backup` (`04:00Z`, `retain: 7`); Sphere Barman/WAL under `cnpg/` with `ScheduledBackup/sphere-daily` (`04:30Z`, `14d` retention, `zstd`). Sphere volumes stay on Longhorn snapshot/trim and out of the default backup group. Credentials in Vault `kv/storage/b2-backups`. Restore notes: `docs/agents/backups.md`.
  - PVC rightsizing (`docs/agents/pvc-rightsizing.md`, #164): Kubernetes cannot shrink claims in place. 2026-12-20 live cutovers reduced oversized idle Longhorn volumes (`fluxer` 2Gi, `calibre-library` 5Gi, `calibre-plugins`/`calibre-ingest`/`openclaw`/`comet`/`teamspeak` 1Gi, idle `minecraft-datadir`/`minecraft-backupdir` 5Gi). Prometheus stays a grow candidate; Vault, Sphere, Grafana, Storyteller data, and the current T3 Code workspace stay out of generic shrinks.
- **`netbird-operator` `0.10.0`:** Webhook `namespaceSelectors` scoped to exclude the 11 platform/storage namespaces (`kube-system`, `longhorn`, `istio-system`, `istio-ingress`, `monitoring`, `storage`, `operators`, `cert-manager`, `argocd`, `vault`, `olm`).
- **Platform & Workload Pins / Cleanups:**
  - `cert-manager` `v1.22.0` (`ServerSideApply=true`).
  - `securo` `v0.27.0` with lockstep Renovate custom regex manager (see [[pins-and-sizing-policy]]).
  - `vault` chart `0.35.0` (binary pinned `1.20.4`; see [[vault-and-eso]]).
  - `fluxer` `2026.1220.24258`.
  - `lavalink` `4.3.0-alpine`.
  - `t3code` `v0.28.19` with kubectl RBAC.
  - PgAdmin and Crunchy PGO (including CRDs) removed.
  - Stoat and its dedicated Percona MongoDB (`storage/stoat-rs0`) fully removed, including the operator (#137).
  - **OLM leftover:** namespace `olm` still runs catalog-operator, olm-operator, packageserver, and OperatorHub catalog for CloudNativePG `1.31.0` and Kiali Operator `2.36.0` (~408–490Mi). Keep OLM until a dedicated Helm/manifest migration; ripping Subscriptions would delete those operators ([[source-olm-cnpg-kiali]]).
- **Alerting:**
  - Alertmanager runs 2 replicas (kube-prometheus-stack `89.2.4` gossip HA + preferred hostname anti-affinity). Each replica still mounts the Telegram and Watchdog Secrets. Watchdog pings a Healthchecks.io check every minute (ping URL in Vault `kv/monitoring/alertmanager-watchdog`, never in git).
  - Left single-replica on purpose: Vault (`storage=file`, not Raft), Prometheus (RWO Longhorn PVC), and Keycloak (cloudpirates chart `0.24.2` does not declare JGroups `7800`/`57800`, and the `keycloak` namespace injects Istio sidecars with JGroups mTLS).
  - `blackbox` Workload (`prometheus-blackbox-exporter` chart `12.2.0`) probes public HTTPS hosts and Vault `/v1/sys/health`.
  - ServiceMonitors/PodMonitor scrape Longhorn, Vault (unauthenticated Prometheus telemetry), cert-manager, and Sphere CNPG.
  - `PrometheusRule/platform-alerts` covers probe failure, TLS expiry, Vault sealed, Longhorn volume/node/disk health, cert-manager renewal, Sphere replication, and CoreDNS high SERVFAIL rate (`CoreDNSHighServfailRate`).
  - Backup alerts: Sphere WAL archive failures, Sphere last successful backup missing (26h hold past the first `04:30Z` window) or older than 36h, Longhorn BackupTarget unavailable (`longhorn_backup_target_available` from kube-state-metrics; Longhorn `1.10` has no native target metric), and Longhorn backup Error (`longhorn_backup_state == 4`) once Backup CRs exist.

## Related

- [[workload-architecture]]
- [[pins-and-sizing-policy]]
- [[vault-and-eso]]
- [[netbird-control-plane]]
- [[inbox-zero-workload]]
- [[source-bjw-s-app-template]]
- [[source-rclone-drive-csi]]
- [[source-olm-cnpg-kiali]]
- [[source-stage-kps-and-netbird-majors]]

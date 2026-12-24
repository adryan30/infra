# Off-cluster backups

> **Status (2026-12-24):** Off-cluster Backblaze B2 backups, their `ExternalSecret`s (`longhorn-b2`, `sphere-b2-backup`), and the B2 backup/WAL alerts are **disabled** in GitOps. Local Longhorn `daily-snapshot` and `daily-trim` jobs remain enabled, and Sphere keeps 2-instance streaming replication. Existing objects in the B2 bucket and Vault `kv/storage/b2-backups` are left untouched for reference or re-enabling.

Longhorn volumes and Sphere Postgres previously wrote to the private Backblaze B2 bucket `shardblade` (`us-east-005`). Credentials remain in Vault `kv/storage/b2-backups` and never in git.

## What is backed up

- **Longhorn:** `RecurringJob/daily-backup` at `04:00Z`, `retain: 7`, group `default`. Prometheus TSDB stays out of that group and keeps only `daily-trim`. Sphere volumes also stay out of Longhorn backup and keep `daily-snapshot` plus `daily-trim`; Barman is the Postgres restore path. Minecraft world PVC `minecraft` stays in the default backup group. While the server is scaled to 0 and `minecraft-datadir` / `minecraft-backupdir` are empty, CronJob `longhorn-backup-labels` keeps those two volumes on `daily-trim` only (no snapshot or backup). If the Deployment is scaled up or either volume holds data, they return to the default group. Those idle volumes were shrunk live to 5Gi; Kubernetes cannot shrink a claim in place (issue [#164](https://github.com/adryan30/infra/issues/164)).
- **Minecraft sizes (remeasured 2026-12-20):** world PVC `minecraft` 5Gi declared / 0.85Gi actual; `minecraft-datadir` and `minecraft-backupdir` 5Gi declared / 0 actual after the live PVC cutover.
- **Sphere:** CloudNativePG Barman base backups plus WAL archiving under `s3://shardblade/cnpg/`. `ScheduledBackup/sphere-daily` runs at `04:30Z`. Retention is a 14-day recovery window. Base backups and WAL use `zstd`.

B2 lifecycle on the bucket is **Keep only the last version**, so Longhorn and Barman deletes reclaim space.

## Restore Longhorn

1. Confirm `BackupTarget/default` in namespace `longhorn` is available.
2. Pick a backup in the Longhorn UI, or list `backups.longhorn.io`.
3. Create a volume from that backup (`fromBackup` on a new PVC/volume). Do not overwrite a live volume in place.
4. Point the Workload at the restored PVC and confirm the application starts.

## Restore Sphere

1. Confirm base backups and WAL objects exist under the `cnpg/` prefix.
2. Recover into a **new** CloudNativePG `Cluster` with `bootstrap.recovery` pointing at the same `barmanObjectStore` and, if needed, a `recoveryTarget`.
3. Recreate Sphere `Database` / role projections, then fail Workloads over to the recovered cluster.
4. Keep the original cluster until the recovered one is healthy.

Point-in-time recovery needs both a base backup and the WAL archive after that backup.

## Alerts

`PrometheusRule/platform-alerts` covers backup and WAL failures. Alertmanager routes them to Telegram.

- **Sphere WAL:** `SphereWALArchiveFailed` (recent increase in `cnpg_pg_stat_archiver_failed_count`) and `SphereWALArchiveStalled` (last failure newer than last successful archive). Absolute `failed_count` is not used: the counter can already be non-zero after earlier retries.
- **Sphere base backup:** `SphereBackupFailed` when the last failed backup is newer than the last available one. `SphereBackupMissing` waits **26h** with `cnpg_collector_last_available_backup_timestamp == 0` so enabling backups does not page before the first `04:30Z` run. `SphereBackupTooOld` fires when a successful backup is older than 36 hours.
- **Longhorn target:** Longhorn `1.10` does not export BackupTarget metrics. kube-state-metrics publishes `longhorn_backup_target_available` from `BackupTarget/default`. `LonghornBackupTargetUnavailable` pages when that gauge is 0.
- **Longhorn backups:** `LonghornBackupFailed` uses `longhorn_backup_state == 4` (Error). Those series appear only after Backup CRs exist, so the alert stays inactive until the first `04:00Z` `daily-backup`.

## Related

- Issue [#237](https://github.com/adryan30/infra/issues/237)
- Issue [#164](https://github.com/adryan30/infra/issues/164) (PVC rightsize; shrink needs copy/cutover)
- `templates/apps/longhorn.yaml`
- `templates/apps/minecraft.yaml`
- `templates/storage/longhorn-recurring-jobs.yaml`
- `templates/storage/longhorn-backup-labels.yaml`
- `templates/storage/sphere.yaml`
- `docs/agents/pvc-rightsizing.md`

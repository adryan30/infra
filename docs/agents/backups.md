# Off-cluster backups

Longhorn volumes and Sphere Postgres both write to the private Backblaze B2 bucket `shardblade` (`us-east-005`). Credentials live in Vault `kv/storage/b2-backups` and never in git.

## What is backed up

- **Longhorn:** `RecurringJob/daily-backup` at `04:00Z`, `retain: 7`, group `default`. Prometheus TSDB stays out of that group and keeps only `daily-trim`. Sphere volumes also stay out of Longhorn backup and keep `daily-snapshot` plus `daily-trim`; Barman is the Postgres restore path.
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

## Related

- Issue [#237](https://github.com/adryan30/infra/issues/237)
- `templates/apps/longhorn.yaml`
- `templates/storage/longhorn-recurring-jobs.yaml`
- `templates/storage/sphere.yaml`
- `docs/agents/pvc-rightsizing.md`

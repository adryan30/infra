# Longhorn PVC rightsizing

Kubernetes cannot shrink a PVC `storage` request in place. Rightsizing a Longhorn volume means copying data onto a new smaller PVC, cutting the Workload over, verifying health, then deleting the old volume. Issue [#164](https://github.com/adryan30/infra/issues/164) tracks the cluster-wide pass.

Drive CSI library PVCs (`pvc-storyteller-library`, `pvc-storyteller-beta-library`) are not Longhorn and are out of scope.

## 2026-12-20 remesure

Longhorn declared capacity before this pass was **247.0G** with **23.8G** actual (9.6%). Filesystem usage is often far below Longhorn `actualSize` because snapshots and filesystem metadata count toward actual.

| PVC | Declared | FS used | Longhorn actual | Action |
|---|---|---|---|---|
| `fluxer/data-fluxer-0` | 20Gi | 5.8M | 0.45G | shrunk live to **2Gi** |
| `t3code/t3code-workspace` | 20Gi | 11M | 0.46G | skipped — current agent workspace |
| `books/calibre-library` | 20Gi | 117M | 0.59G | shrunk live to **5Gi** |
| `t3code/t3code-home` | 15Gi | 3.8G | 4.09G | skipped — agent home; already ~27% used |
| `minecraft/minecraft-datadir` | 10Gi | 24K | 0 | shrunk live to **5Gi** (idle, empty) |
| `minecraft/minecraft-backupdir` | 10Gi | 24K | 0 | shrunk live to **5Gi** (idle, empty) |
| `openclaw/openclaw` | 10Gi | 7.3M | 0.23G | shrunk live to **1Gi** |
| `books/calibre-plugins` | 10Gi | 3.3M | 0.23G | shrunk live to **1Gi** |
| `vault/data-vault-0` | 10Gi | 1.7M | 0.27G | skipped — Vault StatefulSet |
| `storage/sphere-1` | 10Gi | — | 1.08G | skipped — Sphere / CNPG |
| `storage/sphere-2` | 10Gi | — | 1.21G | skipped — Sphere / CNPG |
| `books/storyteller` | 40Gi | 1.3G | 1.94G | skipped — needs a proven Storyteller migration |
| `books/storyteller-beta` | 10Gi | 3.9G | 4.10G | skipped — already ~40% used |
| `books/calibre-ingest` | 4Gi | 24K | 0.13G | shrunk live to **1Gi** |
| `comet/comet` | 5Gi | 60K | 0.15G | shrunk live to **1Gi** |
| `teamspeak/teamspeak` | 5Gi | 99M | 0.24G | shrunk live to **1Gi** |
| `monitoring/monitoring-grafana` | 5Gi | — | 0.23G | skipped — Grafana chart PVC |
| `monitoring/prometheus-…-0` | 8Gi | — | 6.60G | **grow, do not shrink** (~83% full) |
| `securo/*` RWX volumes | 5Gi | ~0 | 0.14G | skipped — RWX multi-mount |
| Drive CSI storyteller libraries | 50Gi | — | — | skipped — not Longhorn |

After the live cutovers, Longhorn declared capacity was **175.0G**. GitOps sizes in this change match those live PVCs.

## Remaining candidates

- `t3code-workspace` (20Gi / ~11M) and, later, a planned `t3code-home` window.
- `vault/data-vault-0` via a Vault-supported recreate, not a generic rsync.
- `books/storyteller` 40Gi after a proven data migration.
- Grafana, Sphere, Prometheus, and Securo RWX volumes only through each operator or chart’s supported path.
- Leftover `minecraft/minecraft` 5Gi world volume (Retain PV) is unused by the current Deployment; do not delete it while it still holds world data.

## Live migration notes

1. Pause Argo auto-sync on the owning Application. `main` still has the old size until this PR merges; self-heal would expand a shrunk PVC.
2. Snapshot the Longhorn volume, scale the Workload to 0, copy to a temporary PVC, verify file counts and bytes, recreate the original claim name at the new size, copy back, scale up, then delete the temporary PVC.
3. StatefulSet `volumeClaimTemplates` are immutable. Fluxer needed an orphan delete and recreate of `sts/fluxer` so the live template matched **2Gi**.
4. Re-enable auto-sync only after Git matches the live PVC sizes.

Restore from Longhorn backups still follows `docs/agents/backups.md`.

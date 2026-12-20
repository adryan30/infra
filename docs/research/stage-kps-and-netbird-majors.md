# Stage kube-prometheus-stack 89 → 96 and NetBird 1 → 2

Research notes for issue #240. Pins stay at `kube-prometheus-stack` `89.2.4` (`templates/apps/monitoring.yaml`) and NetBird chart `1.9.0` (`templates/apps/netbird.yaml`). Do not merge Renovate PRs #233 or #235 as pin-only bumps. Helm `89.2.4` and `96.9.1` both render with the current monitoring `valuesObject`. Helm `2.0.1` rejects the current NetBird values (`Additional property management/relay is not allowed`).

Cluster facts treated as given (2026-12-20): k3s `v1.33.5+k3s1`; monitoring Application uses OCI chart + `crds.upgradeJob`; Grafana sidecars still emit `REQ_USERNAME`/`REQ_PASSWORD`; Alertmanager mounts Telegram and Watchdog files; NetBird management/signal/dashboard run chart defaults (`0.46.0` / `v2.13.1`), relay is pinned `0.77.1`, PVC `netbird-management` is `1Gi`, store is sqlite, OIDC is Keycloak, ingress is Istio VirtualServices (not chart Ingress), and `netbird` protects `ha.adryan.me`.

## kube-prometheus-stack 89.2.4 → 96.9.1

Target chart `96.9.1` (`appVersion` prometheus-operator `v0.96.0`). Upgrade notes from [UPGRADE.md](https://github.com/prometheus-community/helm-charts/blob/kube-prometheus-stack-96.9.1/charts/kube-prometheus-stack/UPGRADE.md):

| Hop | Breaking / operational change | This cluster |
| --- | --- | --- |
| 89 → 90 | Control-plane ServiceMonitors drop `bearerTokenFile` / `tlsConfig.caFile`. Chart creates a long-lived `*-prometheus-token` Secret and points kubelet scrape at `authorization` + `kube-root-ca.crt`. Removed values include `kubelet.serviceMonitor.insecureSkipVerify` (moved under `tlsConfig`). | Current render uses `bearerTokenFile` and `caFile`. 96 render keeps this Application's two kubelet relabelings (k3s ExternalIP). CRDs already applied by `crds.upgradeJob`. |
| 90 → 91 | Operator `v0.94.0`; ClusterRole no longer grants `*`. CRD bump. | Upgrade Job already enabled with `forceConflicts`. |
| 91 → 92 | Workloads default `nodeSelector: kubernetes.io/os: linux`. Pods restart once. | Linux-only nodes. Harmless. |
| 92 → 93 | Operator `v0.95.1`; CRD bump; operator loses `delete` on pods. | Same CRD Job path. |
| 93 → 94 | Alertmanager `automountServiceAccountToken` defaults `false`. | Live STS currently mounts a token; 96 render sets `automount: false`. Telegram/Watchdog file mounts do not need the API. |
| 94 → 95 | Grafana chart 15 fixes [GHSA-w924-56xw-8jfv](https://github.com/grafana-community/helm-charts/security/advisories/GHSA-w924-56xw-8jfv). Sidecars must not set `REQ_USERNAME`/`REQ_PASSWORD`. | Live sidecars still send those env vars. 96 render switches to `GRAFANA_API_*` + reload script. Rotate the Grafana admin password after Sync if untrusted users can create labeled ConfigMaps/Secrets. This Application does not override those env vars, so render succeeds. |
| 95 → 96 | Alertmanager image defaults to distroless (`v0.35.1-distroless` in the 96.9.1 render). | File-based `bot_token_file` / `chat_id_file` / `url_file` should keep working; verify Telegram + Watchdog after Sync. |

Rendered 96.9.1 with current values also moved Prometheus to `v3.17.0-distroless`, kept Grafana PVC `5Gi`, Prometheus PVC `8Gi` / `10d` / `7GB`, node-exporter `hostNetwork: false` + Istio inject off, and the 30 default PrometheusRules. Extra objects vs 89: `monitoring-prometheus-token` Secret and Grafana sidecar reload/test helpers.

### Staged plan (do not bump yet)

1. Keep `89.2.4` until a dedicated PR. Do not merge #233.
2. In that PR, bump `targetRevision` to `96.9.1` with current values. Confirm `helm template` of the chart still accepts kubelet relabelings, Grafana admin Secret, Alertmanager secret mounts, and `crds.upgradeJob`.
3. After merge/Sync: CRD Job succeeded; Prometheus/Alertmanager/Grafana/operator Ready; kubelet scrape still uses ExternalIP; Grafana UI; Telegram test alert; Watchdog heartbeat; Longhorn/Vault/cert-manager/Sphere ServiceMonitors.
4. Rotate Grafana admin password after the sidecar credential leak fix is live.
5. Re-check Prometheus p95 CPU sizing (ADR-0008) after a few days of 96 metrics; request `600m` was sized on chart 89.

## NetBird chart 1.9.0 → 2.0.1

Chart `2.0.1` is a rewrite (`appVersion` `0.85.2`, dashboard `v2.103.0`, tested backends `0.74.0`–`0.85.2`). Resource names and selector labels stay the same, so an in-place Helm/Argo upgrade is possible **after** a values rewrite. Official notes: [chart README](https://github.com/netbirdio/helms/blob/netbird-v2.0.1/charts/netbird/README.md).

Breaking / cluster-specific items:

- Top-level `management` / `signal` / `relay` become `backend.split.*`. Current `templates/apps/netbird.yaml` values fail 2.0.1 schema validation.
- Chart 2 defaults **embedded IdP on**. This Workload uses Keycloak (`auth.adryan.me`). The rewrite must set `idpManagerConfig.managerType: keycloak` (or equivalent typed config) and `embeddedIdp.enabled: false`, and keep dashboard OIDC env mapped onto `dashboard.config.api.*`.
- Credentials must keep the existing datastore encryption key and relay auth secret (`netbird-relay` ExternalSecret). A new datastore key makes sqlite unreadable. Prefer `dataStoreEncryptionKeyRef` / `authSecretRef` against the already-projected Secret keys (`datastoreEncryptionKey`, `secret`) rather than regenerating.
- Management PVC stays `netbird-management` at `1Gi` (matches chart 2 default). SQLite stays; MySQL is unused.
- Chart 2 default backend `0.85.2` jumps management/signal from live `0.46.0`. Chart 2 tested range starts at `0.74.0`. Stage image pins: either stay on a 1.x chart while bumping management/signal toward `0.77.x` (relay is already `0.77.1`), or pin 2.0.1 images to a tested version before taking `0.85.2`.
- Chart Ingress stays off; public hosts remain Istio VirtualServices. Re-apply the live Service `appProtocol` patches after any Service recreate (`netbird-management` `kubernetes.io/h2c`, `netbird-relay` `tcp`) — chart 1.9 and the current 2.0 values surface still omit those protocols on the main Services.
- `ha.adryan.me` depends on the home NetBird peer. Soak dashboard login, management gRPC, relay, and Home Assistant HTTPS before considering the bump done.
- `netbird-operator` `0.10.0` is a separate Pin; confirm operator/control-plane compatibility before or with the chart 2 bump.

### Staged plan (do not bump yet)

1. Keep chart `1.9.0`. Do not merge #235.
2. Optional pre-step on 1.9: pin management/signal (and dashboard) forward inside the 1.x chart if those images can move without a values rewrite.
3. Dedicated PR: rewrite `valuesObject` to chart 2 schema, disable embedded IdP, keep Keycloak, reuse existing Secrets and the `1Gi` PVC, pin images deliberately, `helm template` chart 2.0.1 until schema validation passes, then compare rendered Deployments/Services/PVC names with live objects.
4. After Sync: management/signal/relay/dashboard Ready; re-patch `appProtocol` if Services were recreated; dashboard OIDC; relay logs; `https://netbird.adryan.me`; `https://ha.adryan.me`; home peer `netbird status`.
5. Only then consider chart-default `0.85.2` / dashboard `v2.103.0` if the staged image pins were older.

## Related ESO 3.0.0 (#234)

External Secrets chart stays `2.15.0` until a later PR. Chart 3.0.0 removes `v1beta1` only. `PushSecret` and `ClusterGenerator` remain `v1alpha1`. See the #240 ESO API lock PR rather than rewriting those manifests.

## Sources

- kube-prometheus-stack UPGRADE.md at tag `kube-prometheus-stack-96.9.1`
- NetBird Helm chart 2.0.1 README and values
- External Secrets [Upgrade to 3.0](https://external-secrets.io/latest/guides/migration-3.0/)
- Live cluster renders and `helm template` of charts `89.2.4`, `96.9.1`, `1.9.0`, and `2.0.1` (2026-12-20)

# Leftover OLM for CloudNativePG and Kiali

Research notes on whether Operator Lifecycle Manager (OLM) can be removed from Shardblade. Cluster facts observed 2026-12-20: OLM still runs in namespace `olm`; GitOps only declares the two OperatorHub Subscriptions.

## Live inventory

| Component | Where | Notes |
|-----------|--------|------|
| `catalog-operator`, `olm-operator` | `olm` | Control plane, ~405 days old. Images pinned by digest on `quay.io/operator-framework/olm`. |
| `packageserver` (2 replicas) | `olm` | CSV `packageserver` `0.28.0`. |
| `operatorhubio-catalog` | `olm` | CatalogSource using **Float** `quay.io/operatorhubio/catalog:latest`. |
| CloudNativePG CSV `1.31.0` | copied cluster-wide | Subscription `operators/cnpg`, channel `stable-v1`, source `operatorhubio-catalog`. |
| Kiali Operator CSV `2.36.0` | copied cluster-wide | Subscription `operators/kiali`, channel `stable`. Kiali Operator installModes allow **AllNamespaces only**. |
| OperatorGroup `global-operators` | `operators` | Empty `spec` (all namespaces). Result: 67 CSV objects across 34 namespaces. |

Observed memory (`kubectl top`, 2026-12-20): catalog-operator 140Mi, olm-operator 69Mi, catalog 55Mi, two packageservers 71Mi + 73Mi → **~408Mi**. Earlier sampling put the same set near 490Mi. CPU is a few millicores.

GitOps coverage:

- App-of-apps declares Subscriptions in `templates/operators/cnpg.yaml` and `templates/operators/kiali-operator.yaml`.
- OLM itself (namespaces, CRDs, catalog, OperatorGroups) is **not** in this repo.
- `netbird-operator` webhook exclusions already list `olm`.

Workloads that depend on those operators:

- **Sphere** (`storage/sphere`): CloudNativePG `Cluster`, 2/2 ready. CRDs and the operator Deployment are `olm.managed` and owned by CSV `cloudnative-pg.v1.31.0`.
- **Kiali** (`istio-system/kiali`): `Kiali` CR reconciled by `kiali-operator` `v2.36.0`, also CSV-owned.

Deleting a Subscription or CSV can garbage-collect the operator Deployment and, depending on OLM cleanup, the CRDs those workloads need. That would take Sphere Postgres and Kiali down even if the CRs themselves were left in place.

## Replacement options (exist upstream)

Both operators have non-OLM installs. Neither is a drop-in git change.

- **CloudNativePG:** official Helm chart `cloudnative-pg` (`https://cloudnative-pg.github.io/charts`) or the operator YAML manifest. Chart `0.30.0` currently tracks operator `1.31.0`. Helm default namespace is `cnpg-system` and default Deployment name is `cnpg-cloudnative-pg`; this cluster currently runs `cnpg-controller-manager` in `operators`. Existing CRDs must be kept (`crds.create=false` or equivalent ownership transfer).
- **Kiali:** Helm chart `kiali-operator` (`https://kiali.org/helm-charts`) is the documented path for clusters without OperatorHub. The existing `Kiali` CR in `istio-system` can stay. Chart default namespace is `kiali-operator`, not `operators`.

Helm replacements would also let Renovate Pin operator versions. Today OLM Subscriptions float on catalog channels (`stable-v1` / `stable`) and the catalog image itself is `latest`.

## Why this is a larger migration

A safe cutover has to keep Sphere and Kiali running while ownership moves off OLM:

1. Install replacement operators **without** deleting CRDs or CRs.
2. Transfer or re-label CRDs so they are no longer `olm.managed`.
3. Point webhooks and RBAC at the new Deployments (names and namespaces will change unless overridden).
4. Only then remove Subscriptions, copied CSVs, OperatorGroups, CatalogSource, and the OLM control plane.
5. Remove leftover OLM CRDs after nothing references them.

Doing step 4 first, or letting Argo prune Subscriptions before Helm operators are healthy, deletes CNPG or Kiali. That violates the constraint to leave those operators in place.

OLM also cannot be removed while either Subscription remains: the control plane is what installs and upgrades those CSVs.

## Recommendation

**Keep OLM for now.** Leave `templates/operators/cnpg.yaml` and `kiali-operator.yaml` as they are. Do not uninstall the `olm` namespace, CatalogSource, or CSVs.

Removing OLM is feasible later as a dedicated migration: Helm (or manifests) for CloudNativePG **and** Kiali Operator, CRD ownership transfer, Sphere/Kiali health checks, then OLM teardown. That work belongs in its own PR with a maintenance plan, not in a docs correction.

Until that migration, the ~400–490Mi OLM tax stays. The leftover is not idle: it is the live installer for Sphere’s Postgres operator and for Kiali.

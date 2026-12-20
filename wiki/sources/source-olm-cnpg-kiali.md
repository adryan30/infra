---
title: "Source: Leftover OLM for CloudNativePG and Kiali"
type: source
tags: [source, olm, cnpg, kiali, operators]
updated: 2026-12-20
sources:
  - docs/research/olm-cnpg-kiali.md
---

# Source: Leftover OLM for CloudNativePG and Kiali

Distilled from `docs/research/olm-cnpg-kiali.md`.

## Key Takeaways

- Namespace `olm` still runs catalog-operator, olm-operator, packageserver, and CatalogSource `operatorhubio-catalog` (`quay.io/operatorhubio/catalog:latest`). Observed memory is about 408–490Mi. The OLM control plane is not declared in this repo.
- GitOps only owns Subscriptions `operators/cnpg` (CloudNativePG `1.31.0`, channel `stable-v1`) and `operators/kiali` (Kiali Operator `2.36.0`, channel `stable`). OperatorGroup `global-operators` copies those CSVs into every namespace.
- **Sphere** (CloudNativePG `Cluster`) and the Istio **Kiali** CR depend on those CSV-owned operators. Deleting Subscriptions or CSVs can remove the operator Deployments and `olm.managed` CRDs.
- Upstream Helm charts exist for both operators, but switching install method is a CRD-ownership and webhook migration. **Keep OLM** until a dedicated cutover PR; do not rip it out while CNPG or Kiali still depend on it.

## Related

- [[shardblade-cluster]]

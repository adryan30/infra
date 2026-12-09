---
title: Shardblade Cluster
type: entity
tags: [shardblade, k3s, argocd, gitops, oci]
updated: 2026-12-09
sources:
  - CONTEXT.md
  - docs/adr/0001-single-public-infra-repo.md
  - docs/agents/git-workflow.md
---

# Shardblade Cluster

Personal k3s Kubernetes cluster running on Oracle Cloud compute (`shardblade-001/002`), managed declaratively from this single public repository `adryan30/infra` (`docs/adr/0001-single-public-infra-repo.md`).

## Repository Layout & Boundaries

- **Bootstrap (`bootstrap/`):** Rarely touched Terraform path installing Argo CD and the root Application; secrets (`*.tfvars`, `*.tfstate*`) stay local and gitignored.
- **App-of-apps (repo root Helm chart):** Continuously **Synced** by Argo CD from `main`. Because `main` is live, all changes must land via feature branch + PR with Conventional Commits (`docs/agents/git-workflow.md`) and pass `helm template . --debug`.
- **Workload architecture:** See [[workload-architecture]] for Application shell helpers, enablement registry, and Workload packs (`workloads/<name>/`).
- **Platform services:**
  - **Sphere:** Shared CloudNativePG Postgres cluster owning roles, Databases, and password material (Workloads only consume projected credentials).
  - **Secrets:** [[vault-and-eso]] (`https://vault.adryan.me` + ESO Kubernetes auth).
  - **Networking / VPN:** Istio gateway + Keycloak OIDC + [[netbird-control-plane]] (with home-network exit node managed separately in `adryan30/homelab`).
  - **Storage & mounts:** Longhorn PVCs + Google Drive CSI research ([[source-rclone-drive-csi]]).
- **Maintenance & capacity:** [[pins-and-sizing-policy]] (Renovate Pin bumps and Prometheus p95 CPU sizing).

## Related

- [[workload-architecture]]
- [[pins-and-sizing-policy]]
- [[vault-and-eso]]
- [[netbird-control-plane]]
- [[inbox-zero-workload]]
- [[source-bjw-s-app-template]]
- [[source-rclone-drive-csi]]

---
title: NetBird Control Plane
type: entity
tags: [netbird, vpn, istio, keycloak, homelab]
updated: 2026-12-20
sources:
  - docs/adr/0007-netbird-self-hosted-control-plane.md
  - docs/research/stage-kps-and-netbird-majors.md
---

# NetBird Control Plane

Self-hosted NetBird control plane deployed on [[shardblade-cluster]] (`netbird` Workload via `netbirdio/helms`: management, signal, relay, and dashboard) reusing Keycloak as its OIDC provider (`docs/adr/0007-netbird-self-hosted-control-plane.md`).

## Scope & Topology

- **Control plane only in-cluster:** Does not advertise the cluster pod CIDR (avoiding route conflicts with the existing Tailscale `Connector`).
- **Transport:** Relay-only over the existing Istio gateway (`TCP/443`); no dedicated UDP/STUN exposure.
- **Companion home peer:** Home-LAN devices are out of this repo's scope. The home peer is a low-power Ubuntu Server box managed in `adryan30/homelab`, enrolled via Ansible using a setup key from [[vault-and-eso]], acting strictly as an **exit node** (not a subnet router).
- **Per-pod residential egress:** Feasible via NetBird's `kubernetes-operator` sidecar injection with Istio sidecar injection disabled on opted-in pods, tracked as follow-on work in this repo.
- **Chart Pin:** stays `1.9.0`. Chart `2.0.1` is a values rewrite (and defaults embedded IdP on); staging notes are in [[source-stage-kps-and-netbird-majors]]. `ha.adryan.me` depends on this control plane plus the home peer.

## Related

- [[shardblade-cluster]]
- [[vault-and-eso]]
- [[workload-architecture]]
- [[source-stage-kps-and-netbird-majors]]

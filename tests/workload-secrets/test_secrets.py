#!/usr/bin/env python3
"""Tests for Workload ExternalSecret companion gating (ADR-0003 / issue #4).

Seam: helm-rendered ExternalSecrets (and Applications) — registry enablement
gate with explicit Workload names, including awkward secret metadata names.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def render(*extra_args: str) -> list[dict]:
    cmd = ["helm", "template", "test", str(ROOT), *extra_args]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def applications(docs: list[dict]) -> dict[str, dict]:
    return {
        d["metadata"]["name"]: d
        for d in docs
        if d.get("kind") == "Application" and d.get("metadata", {}).get("namespace") == "argocd"
    }


def external_secrets(docs: list[dict]) -> dict[str, dict]:
    return {
        d["metadata"]["name"]: d
        for d in docs
        if d.get("kind") == "ExternalSecret"
    }


def test_disabled_workload_omits_application_and_externalsecrets() -> None:
    """Disabled Workloads omit Application and Workload ExternalSecrets together."""
    docs = render()
    apps = applications(docs)
    secrets = external_secrets(docs)

    assert "plex" not in apps
    assert "plex-key" not in secrets

    assert "zurg" not in apps
    assert "zurg-config" not in secrets

    assert "streaming" not in apps
    assert "vpn-riven" not in secrets

    botato_off = render("--set", "workloads.botato.enabled=false")
    assert "botato" not in applications(botato_off)
    assert "botato-env" not in external_secrets(botato_off)


def test_disable_enabled_workload_drops_application_and_secret() -> None:
    """Flipping an enabled Workload off drops Application and its ExternalSecret together."""
    docs = render("--set", "workloads.storyteller.enabled=false")
    apps = applications(docs)
    secrets = external_secrets(docs)
    assert "storyteller" not in apps
    assert "storyteller-env" not in secrets


def test_reenable_restores_externalsecrets() -> None:
    """Re-enabling a Workload restores its ExternalSecrets (awkward names included)."""
    default_secrets = external_secrets(render())
    assert "inbox-zero-db" not in default_secrets
    assert "inbox-zero-secret" not in default_secrets

    docs = render(
        "--set",
        "workloads.inbox-zero.enabled=true",
    )
    secrets = external_secrets(docs)
    assert "inbox-zero-db" in secrets
    assert "inbox-zero-secret" in secrets
    assert "botato-env" in secrets
    assert "botato" in applications(docs)


def test_awkward_secret_names_gate_on_explicit_workload() -> None:
    """Secret metadata names that differ from the Workload key still gate correctly."""
    # storyteller-env → storyteller (covered by disable above when false)
    enabled = external_secrets(render())
    assert "storyteller-env" in enabled
    assert "rcon" in enabled
    assert "teamspeak-env" in enabled
    assert "monitoring-grafana-admin" in enabled
    assert "alertmanager-telegram" in enabled
    assert "alertmanager-watchdog" in enabled

    disabled = external_secrets(
        render(
            "--set",
            "workloads.minecraft.enabled=false",
            "--set",
            "workloads.teamspeak.enabled=false",
            "--set",
            "workloads.monitoring.enabled=false",
        )
    )
    assert "rcon" not in disabled
    assert "teamspeak-env" not in disabled
    assert "monitoring-grafana-admin" not in disabled
    assert "alertmanager-telegram" not in disabled
    assert "alertmanager-watchdog" not in disabled
    # Application must drop with the secret
    apps = applications(
        render(
            "--set",
            "workloads.minecraft.enabled=false",
            "--set",
            "workloads.teamspeak.enabled=false",
            "--set",
            "workloads.monitoring.enabled=false",
        )
    )
    assert "minecraft" not in apps
    assert "teamspeak" not in apps
    assert "monitoring" not in apps


def test_non_workload_secrets_still_render() -> None:
    """Platform / non-Workload secrets are not gated by the Workload registry."""
    docs = render("--set", "workloads.cert-manager.enabled=false")
    secrets = external_secrets(docs)
    # argocd-oidc is a platform (bootstrap) ExternalSecret, not a registry Workload
    assert "argocd-oidc" in secrets
    kinds = {d["metadata"]["name"]: d["kind"] for d in docs}
    assert kinds.get("wildcard-certificate") == "ClusterExternalSecret"


def test_netbird_operator_secret_gates_on_netbird_workload() -> None:
    """netbird-operator-api-key (#113) shares the netbird Workload's registry key."""
    enabled = external_secrets(render())
    assert "netbird-operator-api-key" in enabled
    assert "netbird-idp" in enabled, "control-plane secret unaffected by the operator addition"

    disabled = external_secrets(render("--set", "workloads.netbird.enabled=false"))
    assert "netbird-operator-api-key" not in disabled
    assert "netbird-idp" not in disabled


def main() -> int:
    tests = [
        test_disabled_workload_omits_application_and_externalsecrets,
        test_disable_enabled_workload_drops_application_and_secret,
        test_reenable_restores_externalsecrets,
        test_awkward_secret_names_gate_on_explicit_workload,
        test_non_workload_secrets_still_render,
        test_netbird_operator_secret_gates_on_netbird_workload,
    ]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except Exception as exc:  # noqa: BLE001 — report and continue
            failed += 1
            print(f"FAIL  {test.__name__}: {exc}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

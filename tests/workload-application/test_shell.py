#!/usr/bin/env python3
"""Tests for Workload Application shell helpers (ADR-0002) and enablement registry (ADR-0003).

Seam: helm-rendered Application CRs under templates/apps/ —
registry enablement gate, syncPolicy profiles, destination server.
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
    docs = [d for d in yaml.safe_load_all(proc.stdout) if d]
    return docs


def applications(docs: list[dict]) -> dict[str, dict]:
    return {
        d["metadata"]["name"]: d
        for d in docs
        if d.get("kind") == "Application" and d.get("metadata", {}).get("namespace") == "argocd"
    }


def sync_options(app: dict) -> list[str]:
    return app["spec"]["syncPolicy"].get("syncOptions") or []


def test_workload_profile_storyteller() -> None:
    apps = applications(render())
    assert "storyteller" in apps, "storyteller Application missing from render"
    app = apps["storyteller"]
    sp = app["spec"]["syncPolicy"]
    assert sp["managedNamespaceMetadata"]["labels"]["istio-injection"] == "enabled"
    assert sp["automated"] == {"enabled": True, "prune": True, "selfHeal": True}
    assert sync_options(app) == [
        "CreateNamespace=true",
        "ServerSideApply=true",
        "RespectIgnoreDifferences=true",
    ]
    assert sp["retry"]["limit"] == 5
    assert app["spec"]["destination"]["server"] == "https://kubernetes.default.svc"
    assert app["spec"]["revisionHistoryLimit"] == 3
    assert app["metadata"]["finalizers"] == ["resources-finalizer.argocd.argoproj.io"]


def test_platform_profile_keycloak() -> None:
    apps = applications(render())
    assert "keycloak" in apps, "keycloak Application missing — migrate to helpers"
    app = apps["keycloak"]
    sp = app["spec"]["syncPolicy"]
    assert "managedNamespaceMetadata" not in sp
    assert sync_options(app) == ["CreateNamespace=true"]


def test_workload_istio_disabled_tailscale() -> None:
    apps = applications(render())
    assert "tailscale" in apps, "tailscale Application missing — migrate to helpers"
    app = apps["tailscale"]
    sp = app["spec"]["syncPolicy"]
    assert sp["managedNamespaceMetadata"]["labels"]["istio-injection"] == "disabled"
    assert "ServerSideApply=true" in sync_options(app)


def test_platform_with_ssa_reloader() -> None:
    apps = applications(render())
    assert "reloader" in apps, "reloader Application missing — migrate to helpers"
    app = apps["reloader"]
    sp = app["spec"]["syncPolicy"]
    assert "managedNamespaceMetadata" not in sp
    assert sync_options(app) == [
        "CreateNamespace=true",
        "ServerSideApply=true",
        "RespectIgnoreDifferences=true",
    ]


def test_teamspeak_loadbalancer_udp_and_recreate() -> None:
    """Voice is UDP LoadBalancer; Recreate keeps RWO SQLite on one pod; no mesh sidecar; floats on latest with Always pullPolicy + updater pack."""
    apps = applications(render())
    assert "teamspeak" in apps, "teamspeak should render when enabled is true"
    sources = apps["teamspeak"]["spec"]["sources"]
    chart_source = next(s for s in sources if s.get("chart") == "app-template")
    pack_paths = [s.get("path") for s in sources if s.get("path")]
    assert "workloads/teamspeak" in pack_paths
    values = chart_source["helm"]["valuesObject"]
    assert values["controllers"]["main"]["strategy"] == "Recreate"
    assert values["controllers"]["main"]["pod"]["labels"]["sidecar.istio.io/inject"] == "false"
    assert values["controllers"]["main"]["pod"]["nodeSelector"]["kubernetes.io/hostname"] == "shardblade-001"
    svc = values["service"]["main"]
    assert svc["type"] == "LoadBalancer"
    assert svc["ports"]["voice"]["port"] == 9987
    assert svc["ports"]["voice"]["protocol"] == "UDP"
    assert svc["ports"]["filetransfer"]["port"] == 30033
    assert svc["ports"]["filetransfer"]["protocol"] == "TCP"
    image = values["controllers"]["main"]["containers"]["main"]["image"]
    assert image["repository"] == "teamspeaksystems/teamspeak6-server"
    assert image["tag"] == "latest"
    assert image["pullPolicy"] == "Always"
    persistence = values["persistence"]["data"]
    assert persistence["type"] == "persistentVolumeClaim"
    assert persistence["accessMode"] == "ReadWriteOnce"

    disabled = applications(render("--set", "workloads.teamspeak.enabled=false"))
    assert "teamspeak" not in disabled, "registry enabled=false must omit teamspeak"


def test_botato_lavalink_recreates_for_rwo_plugins() -> None:
    """Lavalink Recreate: RWO plugins PVC cannot attach to two pods across nodes."""
    apps = applications(render())
    assert "botato" in apps, "botato should render when enabled is true"
    values = apps["botato"]["spec"]["source"]["helm"]["valuesObject"]
    plugins = values["persistence"]["lavalink-plugins"]
    assert plugins["type"] == "persistentVolumeClaim"
    assert plugins["accessMode"] == "ReadWriteOnce"
    assert values["controllers"]["lavalink"]["strategy"] == "Recreate"
    assert values["controllers"]["bot"]["strategy"] == "RollingUpdate"


def test_enabled_false_omits_application() -> None:
    """Disabled Workloads (enabled: false) must not appear as Applications."""
    apps = applications(render())
    for name in (
        "streaming",
        "jellyfin",
        "plex",
        "zurg",
        "suwayomi",
    ):
        assert name not in apps, f"{name} should be omitted when enabled is false"
    assert "botato" in apps, "botato should render when enabled is true"


def test_missing_registry_key_fails_render() -> None:
    """A Workload Application whose name is absent from the registry must fail helm template."""
    proc = subprocess.run(
        [
            "helm",
            "template",
            "test",
            str(ROOT),
            "--set",
            "workloads.storyteller=null",
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0, "render must fail when a Workload key is missing from the registry"
    assert "not in the enablement registry" in proc.stderr


def test_registry_override_controls_application_presence() -> None:
    """Applications gate on the values registry, not inline enablement literals."""
    disabled = applications(render("--set", "workloads.storyteller.enabled=false"))
    assert "storyteller" not in disabled, "registry enabled=false must omit the Application"

    enabled = applications(render("--set", "workloads.inbox-zero.enabled=true"))
    assert "inbox-zero" in enabled, "registry enabled=true must render the Application"


def test_netbird_operator_shares_netbird_workload_gate() -> None:
    """netbird-operator (#113) is a second Application under the netbird Workload,
    gated by the same registry key as the netbird control-plane Application, with
    a Workload pack (ADR-0006) second source at workloads/netbird."""
    apps = applications(render())
    assert "netbird" in apps, "netbird control-plane Application missing from render"
    assert "netbird-operator" in apps, "netbird-operator Application missing from render"

    app = apps["netbird-operator"]
    assert app["spec"]["destination"]["namespace"] == "netbird"
    paths = [s.get("path") for s in app["spec"]["sources"]]
    assert "workloads/netbird" in paths

    disabled = applications(render("--set", "workloads.netbird.enabled=false"))
    assert "netbird" not in disabled
    assert "netbird-operator" not in disabled, "operator Application must drop with the control plane"


def test_t3code_recreate_rwo_and_rootless() -> None:
    """t3code uses Recreate for RWO PVCs/SQLite, single-port router on 8080, rootless main container, and kubectl RBAC pack."""
    apps = applications(render())
    assert "t3code" in apps, "t3code Application missing from render"
    app = apps["t3code"]
    assert app["spec"]["destination"]["namespace"] == "t3code"
    sources = app["spec"]["sources"]
    chart_source = next(s for s in sources if s.get("chart") == "app-template")
    pack_paths = [s.get("path") for s in sources if s.get("path")]
    assert "workloads/t3code" in pack_paths
    values = chart_source["helm"]["valuesObject"]
    assert values["defaultPodOptions"]["automountServiceAccountToken"] is True
    assert values["serviceAccount"]["t3code"]["enabled"] is False
    ctrl = values["controllers"]["main"]
    assert ctrl["strategy"] == "Recreate"
    assert ctrl["serviceAccount"]["name"] == "t3code-kubectl"
    assert ctrl["pod"]["hostname"] == "shardblade"
    main = ctrl["containers"]["main"]
    assert main["image"]["repository"] == "ghcr.io/dizys/t3code-docker"
    assert main["env"]["T3_SINGLE_PORT"] == "8080"
    assert main["env"]["T3_PUBLIC_URL"] == "https://t3.adryan.me"
    assert main["securityContext"]["runAsNonRoot"] is True
    assert main["securityContext"]["runAsUser"] == 1000
    assert values["persistence"]["home"]["accessMode"] == "ReadWriteOnce"
    assert values["persistence"]["workspace"]["accessMode"] == "ReadWriteOnce"
    assert values["persistence"]["shm"]["medium"] == "Memory"

    disabled = applications(render("--set", "workloads.t3code.enabled=false"))
    assert "t3code" not in disabled, "registry enabled=false must omit t3code"


def main() -> int:
    tests = [
        test_workload_profile_storyteller,
        test_platform_profile_keycloak,
        test_workload_istio_disabled_tailscale,
        test_platform_with_ssa_reloader,
        test_teamspeak_loadbalancer_udp_and_recreate,
        test_botato_lavalink_recreates_for_rwo_plugins,
        test_enabled_false_omits_application,
        test_missing_registry_key_fails_render,
        test_registry_override_controls_application_presence,
        test_netbird_operator_shares_netbird_workload_gate,
        test_t3code_recreate_rwo_and_rootless,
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

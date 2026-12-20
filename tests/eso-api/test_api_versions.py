#!/usr/bin/env python3
"""ESO API versions required before external-secrets chart 3.0.0 (issue #240).

Seam: helm-rendered App-of-apps chart. Chart 3.0.0 removes
`external-secrets.io/v1beta1` from ExternalSecret / ClusterExternalSecret /
SecretStore / ClusterSecretStore. PushSecret and generators stay on
`v1alpha1` in both 2.15.0 and 3.0.0 — that is the required API, not a leftover.
This suite stays on chart 2.15.0 and does not bump to 3.0.0.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

V1_KINDS = {
    "ExternalSecret",
    "ClusterExternalSecret",
    "SecretStore",
    "ClusterSecretStore",
}
V1ALPHA1_CORE_KINDS = {"PushSecret", "ClusterPushSecret"}
GENERATOR_GROUP = "generators.external-secrets.io"


def render() -> list[dict]:
    proc = subprocess.run(
        ["helm", "template", "test", str(ROOT)],
        check=True,
        capture_output=True,
        text=True,
    )
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def test_core_eso_kinds_use_v1_and_drop_v1beta1() -> None:
    docs = render()
    offenders: list[str] = []
    seen = 0
    for doc in docs:
        kind = doc.get("kind")
        api = doc.get("apiVersion") or ""
        if kind in V1_KINDS:
            seen += 1
            if api != "external-secrets.io/v1":
                offenders.append(f"{kind}/{doc['metadata']['name']} apiVersion={api}")
        if "v1beta1" in api:
            offenders.append(f"{kind}/{doc['metadata']['name']} still uses {api}")
    assert seen > 0, "expected rendered ExternalSecret / SecretStore objects"
    assert not offenders, "ESO core kinds must be external-secrets.io/v1 before 3.0.0: " + "; ".join(
        offenders
    )


def test_pushsecret_and_generators_stay_on_required_v1alpha1() -> None:
    """3.0.0 CRDs still serve only v1alpha1 for PushSecret and ClusterGenerator."""
    docs = render()
    push = [d for d in docs if d.get("kind") in V1ALPHA1_CORE_KINDS]
    generators = [
        d
        for d in docs
        if (d.get("apiVersion") or "").startswith(GENERATOR_GROUP + "/")
        or d.get("kind") in {"ClusterGenerator", "Password"}
    ]
    assert push, "expected Sphere PushSecrets"
    assert generators, "expected ClusterGenerators"
    offenders: list[str] = []
    for doc in push:
        if doc.get("apiVersion") != "external-secrets.io/v1alpha1":
            offenders.append(
                f"{doc['kind']}/{doc['metadata']['name']} apiVersion={doc.get('apiVersion')}"
            )
    for doc in generators:
        if doc.get("apiVersion") != "generators.external-secrets.io/v1alpha1":
            offenders.append(
                f"{doc['kind']}/{doc['metadata']['name']} apiVersion={doc.get('apiVersion')}"
            )
    assert not offenders, "PushSecret/generators must keep the CRD-served v1alpha1 API: " + "; ".join(
        offenders
    )


def test_generator_refs_use_generators_v1alpha1() -> None:
    docs = render()
    refs = 0
    offenders: list[str] = []
    for doc in docs:
        spec = doc.get("spec") or {}
        nested = spec.get("externalSecretSpec") or {}
        for source in list(spec.get("dataFrom") or []) + list(nested.get("dataFrom") or []):
            ref = ((source.get("sourceRef") or {}).get("generatorRef")) or {}
            if not ref:
                continue
            refs += 1
            api = ref.get("apiVersion")
            if api != "generators.external-secrets.io/v1alpha1":
                offenders.append(
                    f"{doc.get('kind')}/{doc['metadata']['name']} generatorRef apiVersion={api}"
                )
    assert refs > 0, "expected generatorRef consumers"
    assert not offenders, "generatorRef must stay generators.external-secrets.io/v1alpha1: " + "; ".join(
        offenders
    )


def test_external_secrets_chart_stays_on_2_15_until_3_0_pr() -> None:
    docs = render()
    apps = {
        d["metadata"]["name"]: d
        for d in docs
        if d.get("kind") == "Application" and d.get("metadata", {}).get("namespace") == "argocd"
    }
    app = apps["external-secrets-operator"]
    revision = app["spec"]["source"]["targetRevision"]
    assert revision == "2.15.0", (
        "chart 3.0.0 is a separate PR after this API lock; "
        f"external-secrets-operator targetRevision is {revision}"
    )


def main() -> int:
    tests = [
        test_core_eso_kinds_use_v1_and_drop_v1beta1,
        test_pushsecret_and_generators_stay_on_required_v1alpha1,
        test_generator_refs_use_generators_v1alpha1,
        test_external_secrets_chart_stays_on_2_15_until_3_0_pr,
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

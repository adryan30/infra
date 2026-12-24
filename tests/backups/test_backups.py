#!/usr/bin/env python3
"""Contract tests confirming off-cluster B2 backups are disabled while local Longhorn snapshot/trim remain."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def render() -> list[dict]:
    proc = subprocess.run(
        ["helm", "template", "test", str(ROOT)],
        check=True,
        capture_output=True,
        text=True,
    )
    return [d for d in yaml.safe_load_all(proc.stdout) if d]


def by_kind_name(docs: list[dict], kind: str) -> dict[str, dict]:
    return {
        d["metadata"]["name"]: d
        for d in docs
        if d.get("kind") == kind and d.get("metadata", {}).get("name")
    }


def _cronjob_script(docs: list[dict]) -> str:
    labels = by_kind_name(docs, "CronJob")["longhorn-backup-labels"]
    container = labels["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]
    return container["command"][-1]


def _alert_rules(docs: list[dict]) -> dict[str, dict]:
    rules = by_kind_name(docs, "PrometheusRule")["platform-alerts"]
    found: dict[str, dict] = {}
    for group in rules["spec"]["groups"]:
        for rule in group.get("rules", []):
            name = rule.get("alert")
            if name:
                found[name] = rule
    return found


def test_longhorn_offcluster_backup_disabled() -> None:
    docs = render()
    apps = by_kind_name(docs, "Application")
    values = apps["longhorn"]["spec"]["source"]["helm"]["valuesObject"]
    assert "defaultBackupStore" not in values
    assert values["defaultSettings"]["backupCompressionMethod"] == "gzip"

    jobs = by_kind_name(docs, "RecurringJob")
    assert "daily-backup" not in jobs
    assert "daily-snapshot" in jobs
    assert "daily-trim" in jobs
    labels = by_kind_name(docs, "CronJob")["longhorn-backup-labels"]
    assert labels["metadata"]["namespace"] == "longhorn"


def test_minecraft_backup_label_policy() -> None:
    docs = render()
    script = _cronjob_script(docs)
    assert "minecraft-datadir" in script
    assert "minecraft-backupdir" in script
    assert "trim_only_if_empty_idle minecraft minecraft-datadir" in script
    assert "trim_only_if_empty_idle minecraft minecraft-backupdir" in script
    assert "label_pvc minecraft minecraft " not in script
    assert "recurring-job.longhorn.io/daily-trim=enabled" in script
    assert '[ "$mc_replicas" = "0" ]' in script
    assert '[ "$actual" = "0" ]' in script

    apps = by_kind_name(docs, "Application")
    minecraft = apps["minecraft"]
    values = minecraft["spec"]["source"]["helm"]["valuesObject"]
    assert values["replicaCount"] == 0
    assert values["persistence"]["dataDir"]["Size"] == "5Gi"
    assert values["mcbackup"]["persistence"]["backupDir"]["Size"] == "5Gi"
    ignored = minecraft["spec"]["ignoreDifferences"][0]
    assert ignored["kind"] == "PersistentVolumeClaim"
    assert '.metadata.labels["recurring-job.longhorn.io/source"]' in ignored["jqPathExpressions"]
    assert '.metadata.labels["recurring-job.longhorn.io/daily-trim"]' in ignored["jqPathExpressions"]
    assert '.metadata.annotations["volume.beta.kubernetes.io/storage-class"]' in ignored["jqPathExpressions"]


def test_backup_external_secrets_removed() -> None:
    docs = render()
    secrets = by_kind_name(docs, "ExternalSecret")
    assert "longhorn-b2" not in secrets
    assert "sphere-b2-backup" not in secrets


def test_sphere_barman_and_schedule_disabled() -> None:
    docs = render()
    cluster = by_kind_name(docs, "Cluster")["sphere"]
    assert "backup" not in cluster["spec"]
    assert "env" not in cluster["spec"]
    assert cluster["spec"]["postgresql"]["parameters"]["wal_keep_size"] == "128MB"
    labels = cluster["spec"]["inheritedMetadata"]["labels"]
    assert labels["recurring-job.longhorn.io/daily-snapshot"] == "enabled"
    assert "recurring-job-group.longhorn.io/default" not in labels
    assert "sphere-daily" not in by_kind_name(docs, "ScheduledBackup")


def test_backup_failure_alerts_removed() -> None:
    docs = render()
    alerts = _alert_rules(docs)
    for name in (
        "SphereWALArchiveFailed",
        "SphereWALArchiveStalled",
        "SphereBackupFailed",
        "SphereBackupMissing",
        "SphereBackupTooOld",
        "LonghornBackupTargetMetricsMissing",
        "LonghornBackupTargetUnavailable",
        "LonghornBackupFailed",
    ):
        assert name not in alerts

    monitoring = by_kind_name(docs, "Application")["monitoring"]
    ksm = monitoring["spec"]["source"]["helm"]["valuesObject"]["kube-state-metrics"]
    assert "customResourceState" not in ksm
    assert "rbac" not in ksm


if __name__ == "__main__":
    test_longhorn_offcluster_backup_disabled()
    test_minecraft_backup_label_policy()
    test_backup_external_secrets_removed()
    test_sphere_barman_and_schedule_disabled()
    test_backup_failure_alerts_removed()
    print("ok")

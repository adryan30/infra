#!/usr/bin/env python3
"""Contract tests for off-cluster Longhorn and Sphere backups (issue #237)."""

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


def test_longhorn_backup_target_and_job() -> None:
    docs = render()
    apps = by_kind_name(docs, "Application")
    longhorn = apps["longhorn"]
    store = longhorn["spec"]["source"]["helm"]["valuesObject"]["defaultBackupStore"]
    assert store["backupTarget"] == "s3://shardblade@us-east-005/longhorn/"
    assert store["backupTargetCredentialSecret"] == "longhorn-b2"

    settings = longhorn["spec"]["source"]["helm"]["valuesObject"]["defaultSettings"]
    assert settings["backupCompressionMethod"] == "gzip"

    jobs = by_kind_name(docs, "RecurringJob")
    backup = jobs["daily-backup"]
    assert backup["spec"]["task"] == "backup"
    assert backup["spec"]["retain"] == 7
    assert backup["spec"]["groups"] == ["default"]
    assert "daily-snapshot" in jobs
    assert "daily-trim" in jobs
    labels = by_kind_name(docs, "CronJob")["longhorn-backup-labels"]
    assert labels["metadata"]["namespace"] == "longhorn"


def _cronjob_script(docs: list[dict]) -> str:
    labels = by_kind_name(docs, "CronJob")["longhorn-backup-labels"]
    container = labels["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"][0]
    return container["command"][-1]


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


def test_backup_external_secrets_use_vault_path() -> None:
    docs = render()
    secrets = by_kind_name(docs, "ExternalSecret")
    longhorn = secrets["longhorn-b2"]
    sphere = secrets["sphere-b2-backup"]
    assert longhorn["metadata"]["namespace"] == "longhorn"
    assert sphere["metadata"]["namespace"] == "storage"
    longhorn_keys = {item["remoteRef"]["key"] for item in longhorn["spec"]["data"]}
    sphere_keys = {item["remoteRef"]["key"] for item in sphere["spec"]["data"]}
    assert longhorn_keys == {"storage/b2-backups"}
    assert sphere_keys == {"storage/b2-backups"}
    template = longhorn["spec"]["target"]["template"]["data"]
    assert template["AWS_ACCESS_KEY_ID"] == "{{ .AWS_ACCESS_KEY_ID }}"
    assert template["AWS_SECRET_ACCESS_KEY"] == "{{ .AWS_SECRET_ACCESS_KEY }}"
    assert template["AWS_ENDPOINTS"] == "{{ .AWS_ENDPOINTS }}"
    assert template["VIRTUAL_HOSTED_STYLE"] == "true"
    rendered = yaml.dump(docs)
    assert "AWS_SECRET_ACCESS_KEY" in rendered
    assert "K005" not in rendered


def test_sphere_barman_and_schedule() -> None:
    docs = render()
    cluster = by_kind_name(docs, "Cluster")["sphere"]
    backup = cluster["spec"]["backup"]
    store = backup["barmanObjectStore"]
    assert backup["retentionPolicy"] == "14d"
    assert store["destinationPath"] == "s3://shardblade/cnpg/"
    assert store["endpointURL"] == "https://s3.us-east-005.backblazeb2.com"
    assert store["wal"]["maxParallel"] == 1
    assert store["data"]["compression"] == "zstd"
    assert store["wal"]["compression"] == "zstd"
    assert cluster["spec"]["postgresql"]["parameters"]["wal_keep_size"] == "128MB"
    labels = cluster["spec"]["inheritedMetadata"]["labels"]
    assert labels["recurring-job.longhorn.io/daily-snapshot"] == "enabled"
    assert "recurring-job-group.longhorn.io/default" not in labels
    env = {item["name"]: item["value"] for item in cluster["spec"]["env"]}
    assert env["AWS_REQUEST_CHECKSUM_CALCULATION"] == "when_required"
    assert env["AWS_DEFAULT_REGION"] == "us-east-005"

    scheduled = by_kind_name(docs, "ScheduledBackup")["sphere-daily"]
    assert scheduled["spec"]["cluster"]["name"] == "sphere"
    assert scheduled["spec"]["method"] == "barmanObjectStore"
    assert scheduled["spec"]["immediate"] is False
    assert scheduled["spec"]["schedule"] == "0 30 4 * * *"
    assert scheduled["spec"]["target"] == "prefer-standby"


def _alert_rules(docs: list[dict]) -> dict[str, dict]:
    rules = by_kind_name(docs, "PrometheusRule")["platform-alerts"]
    found: dict[str, dict] = {}
    for group in rules["spec"]["groups"]:
        for rule in group.get("rules", []):
            name = rule.get("alert")
            if name:
                found[name] = rule
    return found


def test_backup_failure_alerts_render() -> None:
    docs = render()
    alerts = _alert_rules(docs)

    wal = alerts["SphereWALArchiveFailed"]
    assert "cnpg_pg_stat_archiver_failed_count" in wal["expr"]
    assert "increase(" in wal["expr"]
    stalled = alerts["SphereWALArchiveStalled"]
    assert "cnpg_pg_stat_archiver_last_failed_time" in stalled["expr"]
    assert "cnpg_pg_stat_archiver_last_archived_time" in stalled["expr"]

    missing = alerts["SphereBackupMissing"]
    assert "cnpg_collector_last_available_backup_timestamp" in missing["expr"]
    assert missing["for"] == "26h"
    too_old = alerts["SphereBackupTooOld"]
    assert "cnpg_collector_last_available_backup_timestamp" in too_old["expr"]
    assert "36 * 3600" in too_old["expr"]
    failed = alerts["SphereBackupFailed"]
    assert "cnpg_collector_last_failed_backup_timestamp" in failed["expr"]

    target_missing = alerts["LonghornBackupTargetMetricsMissing"]
    assert "longhorn_backup_target_available" in target_missing["expr"]
    target = alerts["LonghornBackupTargetUnavailable"]
    assert "longhorn_backup_target_available" in target["expr"]
    assert target["for"] == "15m"
    backup_failed = alerts["LonghornBackupFailed"]
    assert "longhorn_backup_state" in backup_failed["expr"]
    assert "== 4" in backup_failed["expr"]

    monitoring = by_kind_name(docs, "Application")["monitoring"]
    ksm = monitoring["spec"]["source"]["helm"]["valuesObject"]["kube-state-metrics"]
    assert ksm["customResourceState"]["enabled"] is True
    resources = ksm["customResourceState"]["config"]["spec"]["resources"]
    backup_target = next(
        item
        for item in resources
        if item["groupVersionKind"]["kind"] == "BackupTarget"
    )
    metric_names = {metric["name"] for metric in backup_target["metrics"]}
    assert "backup_target_available" in metric_names
    extra = ksm["rbac"]["extraRules"]
    assert extra[0]["resources"] == ["backuptargets"]


if __name__ == "__main__":
    test_longhorn_backup_target_and_job()
    test_minecraft_backup_label_policy()
    test_backup_external_secrets_use_vault_path()
    test_sphere_barman_and_schedule()
    test_backup_failure_alerts_render()
    print("ok")

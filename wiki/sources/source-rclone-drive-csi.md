---
title: "Source: Google Drive CSI Mount (csi-driver-rclone)"
type: source
tags: [source, rclone, csi, storage, storyteller, longhorn]
updated: 2026-12-09
sources:
  - docs/research/rclone-drive-csi-mount.md
---

# Source: Google Drive CSI Mount (csi-driver-rclone)

Distilled from `docs/research/rclone-drive-csi-mount.md`.

## Key Takeaways

- `veloxpack/csi-driver-rclone` (`rclone.csi.veloxpack.io`, Apache-2.0) is a clean reimplementation inspired by `wunderio/csi-rclone` and `csi-driver-nfs` that embeds rclone as a Go library rather than shelling out to an `rclone` binary.
- Used on [[shardblade-cluster]] via statically provisioned PV/PVC pairs (`accessModes: ReadOnlyMany`, `csi.readOnly: true`, ExternalSecret pulling rclone remote config from [[vault-and-eso]]) for Storyteller's `/library` mount.
- Because Longhorn is already deployed in-cluster, a CronJob syncing Google Drive into a Longhorn PVC is a viable alternative if FUSE/CSI stability becomes an issue.

## Related

- [[shardblade-cluster]]
- [[vault-and-eso]]
- [[source-bjw-s-app-template]]

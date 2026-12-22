# Renovate for Pin bumps (not cluster mutate)

Desired versions live as Pins in the App-of-apps. Argo Sync already applies git continuously; the gap was version discovery. We use the Renovate GitHub App on a weekly schedule (`before 9am on monday`, 3-day `minimumReleaseAge`, `rebaseWhen: "conflicted"`, `prConcurrentLimit: 5`) to keep PR noise low:
- **Immediate automerge:** `ghcr.io/adryan30/botato` patch/minor Pins (`schedule: ["at any time"]`, ungrouped).
- **Batched workload updates:** Non-critical Workload patch Pins batch into `workloads (patch)` and automerge; non-critical Workload minor Pins batch into `workloads (minor)` (propose-only).
- **Lockstep & platform updates (propose-only):** `securo` chart + backend + frontend Pins group into one `securo` PR; platform and operator chart non-major Pins batch into `platform (non-major)` (Istio stays in its own `istio monorepo` group; Longhorn stays patches-only); majors open individually.
- **Floats** (`latest` / `preview`) stay unmanaged.

Rejected Argo CD Image Updater alone (images only; weak for charts) and Dependabot (poor fit for Application `valuesObject` + Helm Pins). Automerge requires the repo `helm-template` CI job and branch protection that requires that check — without the latter, “safely” is incomplete.

---
title: "Source: Vault Auto-Unseal"
type: source
tags: [source, vault, kms, ocikms, unseal]
updated: 2026-12-20
sources:
  - docs/research/vault-auto-unseal.md
---

# Source: Vault Auto-Unseal

Distilled from `docs/research/vault-auto-unseal.md`.

## Key Takeaways

- Live [[vault-and-eso|Vault]] on [[shardblade-cluster]] uses **`ocikms` auto-unseal** (unsealed, Vault `1.20.4`, Helm chart `0.35.0`). Shamir is the **recovery** seal (`recovery_seal_type=shamir`, threshold 1). Pod restarts come back unsealed without `vault operator unseal`.
- Seal config is `seal "ocikms"` in `templates/apps/vault.yaml` with API-key auth; key id and KMS endpoints come from Secret `vault-oci-kms` provisioned by `bootstrap/kms`. Nodes span tenancies, so instance principal is not used.
- OSS auto-unseal also supports `awskms`, `azurekeyvault`, `gcpckms`, and `transit` (requires a second unsealed Vault). `pkcs11` is Enterprise-only.
- Recovery keys cannot decrypt the root key if the KMS key is gone; losing that key permanently renders Vault storage unrecoverable even from backups. Recovery keys and KMS credentials stay out of git.

## Related

- [[vault-and-eso]]
- [[shardblade-cluster]]

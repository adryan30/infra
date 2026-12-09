---
title: "Source: Vault Auto-Unseal"
type: source
tags: [source, vault, kms, ocikms, unseal]
updated: 2026-12-09
sources:
  - docs/research/vault-auto-unseal.md
---

# Source: Vault Auto-Unseal

Distilled from `docs/research/vault-auto-unseal.md`.

## Key Takeaways

- With default Shamir seal, Vault reseals on every pod restart; under a strict liveness probe a restart loop leaves [[vault-and-eso|Vault]] persistently sealed.
- OSS auto-unseal supports `ocikms` (natural fit for OCI compute via instance principal or API key), `awskms`, `azurekeyvault`, `gcpckms`, and `transit` (requires a second unsealed Vault). `pkcs11` is Enterprise-only.
- Auto-unseal replaces unseal keys with **recovery keys** for quorum operations; losing the underlying KMS key permanently renders Vault storage unrecoverable even from backups.

## Related

- [[vault-and-eso]]
- [[shardblade-cluster]]

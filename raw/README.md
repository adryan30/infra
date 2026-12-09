# Raw Sources (`raw/`)

Drop immutable source material here: public upstream release notes, design drafts, public architecture references, or sanitized incident postmortems for Shardblade.

## Rules

- **PUBLIC REPOSITORY:** `adryan30/infra` is public (ADR-0001). **Never** place credentials, tokens, private hostnames/IPs, or sensitive dumps in `raw/` or `wiki/` — keep private raw notes in `adryan30/homelab` or `adryan30/playground`.
- **Immutable for LLMs:** Agents read from `raw/` and compile knowledge into `wiki/`, but **never edit or delete** files in `raw/`.
- **Assets:** Put images or binary attachments referenced by raw clippings in `raw/assets/`.
- **Ingest workflow:** After adding a file here, ask your agent to **ingest** it (the `SessionStart` hook surfaces uningested files automatically). The agent will create a summary under `wiki/sources/`, update affected pages under `wiki/entities/` and `wiki/concepts/`, refresh `wiki/index.md`, and append an entry to `wiki/log.md`.

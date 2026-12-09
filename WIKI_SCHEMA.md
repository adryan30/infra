# Second Brain Schema (Karpathy LLM Wiki Pattern)

This repository uses Andrej Karpathy's **LLM Wiki** ("second brain") pattern alongside `CONTEXT.md`, `docs/adr/`, and `docs/research/` to compile Shardblade cluster architecture, Workload conventions, and operational research into persistent, interlinked Markdown.

> **Public repo & GitOps guardrails:** `adryan30/infra` is **public** (ADR-0001) and `main` is **live** (Argo CD auto-syncs; `docs/agents/git-workflow.md`). Never put secrets or private operator data in `raw/` or `wiki/`, and always commit wiki updates on a feature branch + PR.

## Three Layers

1. **`raw/` — Immutable Source Layer**
   - Public, sanitized source material dropped in by the operator (`raw/assets/` for media).
   - **Rule:** LLMs read from `raw/` and **never edit or delete** files inside `raw/`. Enforced by `.githooks/pre-commit` (override intentionally with `ALLOW_RAW_EDIT=1`).
   - Existing curated docs (`CONTEXT.md`, `docs/adr/`, `docs/research/`, `docs/agents/vault.md`) stay in place as primary sources linked from `wiki/`.

2. **`wiki/` — Compiled Knowledge Layer (LLM-Owned)**
   - `wiki/index.md` — Content-oriented catalog of every wiki page. **Read `wiki/index.md` first** before scanning the repo.
   - `wiki/log.md` — Append-only chronological audit trail (`## [YYYY-MM-DD] <op> | <title>`).
   - `wiki/entities/` — Cluster subsystems and notable Workloads (`shardblade-cluster`, `vault-and-eso`, `netbird-control-plane`, `inbox-zero-workload`).
   - `wiki/concepts/` — Repo-wide architecture and operating policies (`workload-architecture`, `pins-and-sizing-policy`).
   - `wiki/sources/` — Distilled summaries of ingested `raw/` files and `docs/research/` notes.
   - `wiki/syntheses/` — Durable cross-cutting analyses filed back from queries.

3. **Schema & Hooks — Automation Layer**
   - `WIKI_SCHEMA.md` (this file) + `AGENTS.md` — Rules and workflows.
   - `scripts/wiki-lint.py` — Deterministic validator (frontmatter, broken `[[wikilinks]]`, `index.md` coverage, orphans, uningested `raw/` files).
   - `.claude/hooks/` + `.claude/settings.json` — Claude Code lifecycle hooks (`SessionStart`, `PostToolUse`, `Stop`).
   - `.githooks/pre-commit` — Git pre-commit safety gate (`git config core.hooksPath .githooks`).
   - `.helmignore` excludes `WIKI_SCHEMA.md`, `raw/`, `wiki/`, `scripts/`, `.claude/`, and `.githooks/` from the App-of-apps Helm chart.

## Page Conventions

Every Markdown page under `wiki/` (except `wiki/index.md` and `wiki/log.md`) MUST include YAML frontmatter:

```yaml
---
title: Human-Readable Page Title
type: entity | concept | source | synthesis
tags: [tag-one, tag-two]
updated: YYYY-MM-DD
sources:
  - path/to/source.md
---
```

- **Links:** Use `[[page-slug]]` or `[[page-slug|Display Text]]` for intra-wiki links. Filenames are unique lowercase kebab-case across `wiki/`.
- **Vocabulary:** Strictly follow `CONTEXT.md` (**Bootstrap**, **App-of-apps**, **Workload**, **Workload pack**, **Sphere**, **Pin**, **Float**, **Sync**).
- **ADR conflicts:** Never silently override `docs/adr/`; flag contradictions explicitly.

## Core Operations

### 1. Ingest
1. Read new source(s) in `raw/`. **Never modify `raw/`.**
2. Write a distilled summary under `wiki/sources/<slug>.md`.
3. Update or create affected pages in `wiki/entities/` and `wiki/concepts/` with `[[wikilinks]]` and `sources:` entries.
4. Update `wiki/index.md` and append an `ingest` entry to `wiki/log.md`.
5. Run `python3 scripts/wiki-lint.py` (and `helm template . --debug >/dev/null` if chart files changed).

### 2. Query
1. Read `wiki/index.md` and `CONTEXT.md` first.
2. Follow links to only the relevant pages (drilling into `docs/`, `templates/`, or `raw/` only when primary detail is needed).
3. If the answer yields durable synthesis, file it in `wiki/syntheses/<slug>.md`, update `wiki/index.md`, and append a `query` entry to `wiki/log.md`.

### 3. Lint
1. Run `python3 scripts/wiki-lint.py`.
2. Review for stale claims, ADR drift, contradictions, or missing cross-links.
3. Append a `lint` entry to `wiki/log.md`.

## Hook Setup (Fresh Clone)

```bash
git config core.hooksPath .githooks
```

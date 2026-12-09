#!/usr/bin/env python3
"""Deterministic linter and status reporter for the Karpathy LLM Wiki second brain.

Zero external dependencies (Python 3 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

VALID_TYPES = {"entity", "concept", "source", "synthesis"}
REQUIRED_FIELDS = ("title", "type", "updated")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WIKILINK_RE = re.compile(r"\[\[([^\[\]]+)\]\]")
LOG_HEADING_RE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\]\s+(.+)$")


def find_repo_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for candidate in (cur, *cur.parents):
        if (candidate / "WIKI_SCHEMA.md").exists() or (candidate / "wiki" / "index.md").exists():
            return candidate
    return cur


def strip_code(text: str) -> str:
    # Remove fenced code blocks and inline code spans before scanning for wikilinks.
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]+`", "", text)
    return text


def parse_frontmatter(text: str) -> tuple[dict[str, object] | None, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text

    data: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in lines[1:end_idx]:
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            lst = data.setdefault(current_list_key, [])
            if isinstance(lst, list):
                lst.append(stripped[2:].strip().strip("\"'"))
            continue
        if ":" in raw_line:
            key, val = raw_line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val == "":
                data[key] = []
                current_list_key = key
            elif val.startswith("[") and val.endswith("]"):
                items = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
                data[key] = items
                current_list_key = None
            else:
                data[key] = val.strip("\"'")
                current_list_key = None

    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def extract_wikilinks(text: str) -> list[str]:
    targets: list[str] = []
    for match in WIKILINK_RE.finditer(strip_code(text)):
        raw = match.group(1).strip()
        target = raw.split("|", 1)[0].split("#", 1)[0].strip()
        if target:
            targets.append(target)
    return targets


def collect_wiki_pages(wiki_dir: Path) -> tuple[dict[str, Path], list[str]]:
    pages: dict[str, Path] = {}
    errors: list[str] = []
    if not wiki_dir.exists():
        return pages, ["Missing wiki/ directory"]

    for path in sorted(wiki_dir.rglob("*.md")):
        rel = path.relative_to(wiki_dir)
        if rel.name in {"index.md", "log.md"} and len(rel.parts) == 1:
            continue
        slug = path.stem
        if slug in pages:
            errors.append(
                f"Duplicate wiki slug '{slug}': {pages[slug].relative_to(wiki_dir.parent)} and {path.relative_to(wiki_dir.parent)}"
            )
        pages[slug] = path
    return pages, errors


def check_page(
    path: Path,
    repo_root: Path,
    pages: dict[str, Path],
) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    rel = path.relative_to(repo_root)
    text = path.read_text(encoding="utf-8")

    fm, body = parse_frontmatter(text)
    if fm is None:
        errors.append(f"{rel}: missing or unterminated YAML frontmatter")
    else:
        for field in REQUIRED_FIELDS:
            if not fm.get(field):
                errors.append(f"{rel}: missing required frontmatter field '{field}'")
        page_type = fm.get("type")
        if page_type and page_type not in VALID_TYPES:
            errors.append(
                f"{rel}: invalid frontmatter type '{page_type}' (expected one of {sorted(VALID_TYPES)})"
            )
        updated = fm.get("updated")
        if updated and not DATE_RE.match(str(updated)):
            errors.append(f"{rel}: frontmatter 'updated' must be YYYY-MM-DD (got '{updated}')")
        sources = fm.get("sources")
        if isinstance(sources, list):
            for src in sources:
                s = str(src)
                if s.startswith(("http://", "https://")):
                    continue
                if not (repo_root / s).exists():
                    warnings.append(f"{rel}: frontmatter source path not found: {s}")

    links = extract_wikilinks(body)
    for target in links:
        if target not in pages and not (repo_root / target).exists():
            errors.append(f"{rel}: broken wikilink [[{target}]]")

    return errors, warnings, links


def find_uningested_raw(repo_root: Path) -> list[str]:
    raw_dir = repo_root / "raw"
    if not raw_dir.exists():
        return []

    wiki_dir = repo_root / "wiki"
    corpus_parts: list[str] = []
    log_path = wiki_dir / "log.md"
    if log_path.exists():
        corpus_parts.append(log_path.read_text(encoding="utf-8"))
    sources_dir = wiki_dir / "sources"
    if sources_dir.exists():
        for md in sources_dir.rglob("*.md"):
            corpus_parts.append(md.read_text(encoding="utf-8"))
    corpus = "\n".join(corpus_parts)

    uningested: list[str] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root).as_posix()
        rel_in_raw = path.relative_to(raw_dir)
        if rel_in_raw.name in {"README.md", ".gitkeep"}:
            continue
        if rel_in_raw.parts and rel_in_raw.parts[0] == "assets":
            continue
        if rel not in corpus and path.name not in corpus:
            uningested.append(rel)
    return uningested


def read_recent_log(wiki_dir: Path, limit: int = 3) -> list[str]:
    log_path = wiki_dir / "log.md"
    if not log_path.exists():
        return []
    entries = [
        line.strip()[3:]
        for line in log_path.read_text(encoding="utf-8").splitlines()
        if LOG_HEADING_RE.match(line.strip())
    ]
    return entries[-limit:]


def run_full_check(repo_root: Path) -> dict[str, object]:
    wiki_dir = repo_root / "wiki"
    pages, errors = collect_wiki_pages(wiki_dir)
    warnings: list[str] = []

    inbound: dict[str, set[str]] = {slug: set() for slug in pages}

    for slug, path in pages.items():
        p_errors, p_warnings, links = check_page(path, repo_root, pages)
        errors.extend(p_errors)
        warnings.extend(p_warnings)
        for target in links:
            if target in inbound and target != slug:
                inbound[target].add(slug)

    # Check wiki/index.md coverage and links.
    index_path = wiki_dir / "index.md"
    if not index_path.exists():
        errors.append("Missing wiki/index.md")
    else:
        index_links = set(extract_wikilinks(index_path.read_text(encoding="utf-8")))
        for slug in sorted(pages):
            if slug not in index_links:
                errors.append(
                    f"wiki/index.md: missing catalog entry for [[{slug}]] ({pages[slug].relative_to(repo_root)})"
                )
        for target in sorted(index_links):
            if target not in pages:
                errors.append(f"wiki/index.md: broken wikilink [[{target}]]")

    # Check wiki/log.md exists.
    log_path = wiki_dir / "log.md"
    if not log_path.exists():
        errors.append("Missing wiki/log.md")

    # Orphan warning (pages with no inbound links from other wiki pages).
    for slug in sorted(pages):
        if not inbound[slug]:
            warnings.append(
                f"Orphan page (no inbound wikilinks): [[{slug}]] ({pages[slug].relative_to(repo_root)})"
            )

    uningested = find_uningested_raw(repo_root)
    recent_log = read_recent_log(wiki_dir, limit=3)

    return {
        "page_count": len(pages),
        "errors": errors,
        "warnings": warnings,
        "uningested_raw": uningested,
        "recent_log": recent_log,
    }


def run_single_file_check(repo_root: Path, file_path: Path) -> dict[str, object]:
    wiki_dir = repo_root / "wiki"
    pages, dup_errors = collect_wiki_pages(wiki_dir)
    resolved = file_path.resolve()
    errors: list[str] = []
    warnings: list[str] = []

    try:
        rel = resolved.relative_to(repo_root)
    except ValueError:
        return {"errors": [], "warnings": [], "checked": str(file_path)}

    if rel.as_posix() == "wiki/index.md":
        index_links = extract_wikilinks(resolved.read_text(encoding="utf-8"))
        for target in index_links:
            if target not in pages:
                errors.append(f"wiki/index.md: broken wikilink [[{target}]]")
        for slug in sorted(pages):
            if slug not in set(index_links):
                warnings.append(f"wiki/index.md: page [[{slug}]] is not listed")
    elif rel.as_posix() == "wiki/log.md":
        pass
    elif rel.parts and rel.parts[0] == "wiki" and resolved.suffix == ".md":
        p_errors, p_warnings, _ = check_page(resolved, repo_root, pages)
        errors.extend(p_errors)
        warnings.extend(p_warnings)
        index_path = wiki_dir / "index.md"
        if index_path.exists():
            index_links = set(extract_wikilinks(index_path.read_text(encoding="utf-8")))
            if resolved.stem not in index_links:
                warnings.append(
                    f"{rel}: not yet cataloged in wiki/index.md — add [[{resolved.stem}]] and append to wiki/log.md"
                )
        for err in dup_errors:
            if f"'{resolved.stem}'" in err:
                errors.append(err)

    return {"errors": errors, "warnings": warnings, "checked": rel.as_posix()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint the Karpathy LLM Wiki second brain.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    parser.add_argument("--summary", action="store_true", help="Emit compact session-start summary")
    parser.add_argument("--strict", action="store_true", help="Strict mode for pre-commit hooks")
    parser.add_argument("--check-file", type=Path, help="Fast check for a single edited file")
    args = parser.parse_args()

    repo_root = find_repo_root()

    if args.check_file:
        result = run_single_file_check(repo_root, args.check_file)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            for err in result["errors"]:
                print(f"ERROR: {err}")
            for warn in result["warnings"]:
                print(f"WARN: {warn}")
        return 1 if result["errors"] else 0

    result = run_full_check(repo_root)
    errors: list[str] = result["errors"]  # type: ignore[assignment]
    warnings: list[str] = result["warnings"]  # type: ignore[assignment]
    uningested: list[str] = result["uningested_raw"]  # type: ignore[assignment]
    recent_log: list[str] = result["recent_log"]  # type: ignore[assignment]

    if args.json:
        print(json.dumps(result, indent=2))
        return 1 if errors else 0

    if args.summary:
        lines = [
            f"Second Brain (LLM Wiki): {result['page_count']} compiled pages | {len(errors)} errors | {len(warnings)} warnings | {len(uningested)} uningested raw file(s)."
        ]
        if uningested:
            lines.append("Uningested raw/ inbox: " + ", ".join(uningested))
        if errors:
            lines.append("Lint errors: " + "; ".join(errors[:5]))
        if recent_log:
            lines.append("Recent wiki/log.md: " + " || ".join(recent_log))
        lines.append("Read wiki/index.md first; follow WIKI_SCHEMA.md for ingest/query/lint.")
        print("\n".join(lines))
        return 0

    print(
        f"Wiki lint: {result['page_count']} pages, {len(errors)} error(s), {len(warnings)} warning(s), {len(uningested)} uningested raw file(s)."
    )
    for err in errors:
        print(f"  ERROR: {err}")
    for warn in warnings:
        print(f"  WARN:  {warn}")
    for raw_file in uningested:
        print(f"  INBOX: {raw_file} (not yet ingested into wiki/)")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

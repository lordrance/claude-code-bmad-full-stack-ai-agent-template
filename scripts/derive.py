#!/usr/bin/env python3
"""Finalize a project derived from claude-code-bmad-foundation.

"Use this template" / clone copies the files but leaves the template's own
identity behind: package.json is still named "claude-code-bmad-foundation",
the README title still says so, and playwright.config.ts points at the
template's default dev-server URL. This script rewrites those identity bits in
one shot so a freshly-derived project starts as itself.

Stdlib only, no dependencies — same constraint as health-check.py.

Usage:
    python scripts/derive.py "My New Project"
    python scripts/derive.py "My New Project" --base-url http://localhost:3000
    python scripts/derive.py "My New Project" --no-playwright
    python scripts/derive.py "My New Project" --dry-run

What it does NOT do (still your job, by design):
    - Rewrite the README body (it describes the template; replace the prose).
    - Change the LICENSE copyright holder.
    - Pick a tech stack — add that inside the derived project.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

PLAYWRIGHT_FILES = ["package.json", "playwright.config.ts"]
PLAYWRIGHT_DIR = "e2e"


def slugify(name: str) -> str:
    """Turn a human project name into a valid npm package name."""
    slug = name.strip().lower()
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"[^a-z0-9._-]", "", slug)
    slug = re.sub(r"-{2,}", "-", slug).strip("-.")
    return slug or "my-project"


def _log(action: str, detail: str, dry_run: bool) -> None:
    prefix = "WOULD" if dry_run else "DID"
    print(f"  [{prefix}] {action}: {detail}")


def update_package_name(name: str, dry_run: bool) -> None:
    pkg_path = REPO_ROOT / "package.json"
    if not pkg_path.is_file():
        return
    data = json.loads(pkg_path.read_text(encoding="utf-8"))
    old = data.get("name")
    new = slugify(name)
    if old == new:
        return
    data["name"] = new
    if not dry_run:
        pkg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    _log("package.json name", f"{old!r} -> {new!r}", dry_run)


def update_readme_title(name: str, dry_run: bool) -> None:
    readme = REPO_ROOT / "README.md"
    if not readme.is_file():
        return
    lines = readme.read_text(encoding="utf-8").splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.lstrip().startswith("# "):
            old = line.strip()
            new_line = f"# {name.strip()}\n"
            if line == new_line:
                return
            lines[i] = new_line
            if not dry_run:
                readme.write_text("".join(lines), encoding="utf-8")
            _log("README.md title", f"{old!r} -> '# {name.strip()}'", dry_run)
            return


def update_base_url(base_url: str, dry_run: bool) -> None:
    config = REPO_ROOT / "playwright.config.ts"
    if not config.is_file():
        return
    text = config.read_text(encoding="utf-8")
    new_text, n = re.subn(
        r'baseURL:\s*"[^"]*"', f'baseURL: "{base_url}"', text, count=1
    )
    if n == 0:
        print(f"  [SKIP] playwright baseURL: pattern not found in {config.name}")
        return
    if not dry_run:
        config.write_text(new_text, encoding="utf-8")
    _log("playwright baseURL", f'-> "{base_url}"', dry_run)


def remove_playwright(dry_run: bool) -> None:
    for rel in PLAYWRIGHT_FILES:
        path = REPO_ROOT / rel
        if path.is_file():
            if not dry_run:
                path.unlink()
            _log("delete", rel, dry_run)
    e2e = REPO_ROOT / PLAYWRIGHT_DIR
    if e2e.is_dir():
        if not dry_run:
            shutil.rmtree(e2e)
        _log("delete", f"{PLAYWRIGHT_DIR}/", dry_run)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Finalize a project derived from claude-code-bmad-foundation."
    )
    parser.add_argument("name", help="human-readable project name, e.g. \"My App\"")
    parser.add_argument(
        "--base-url",
        help="rewrite playwright.config.ts baseURL (e.g. http://localhost:3000)",
    )
    parser.add_argument(
        "--no-playwright",
        action="store_true",
        help="delete package.json, playwright.config.ts, and e2e/ (backend/CLI projects)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print what would change without writing anything",
    )
    args = parser.parse_args()

    print(f"Deriving project: {args.name!r}{'  (dry run)' if args.dry_run else ''}\n")

    if args.no_playwright:
        if args.base_url:
            print("  [SKIP] --base-url ignored because --no-playwright was given")
        remove_playwright(args.dry_run)
    else:
        update_package_name(args.name, args.dry_run)
        if args.base_url:
            update_base_url(args.base_url, args.dry_run)

    update_readme_title(args.name, args.dry_run)

    print("\nNext steps (not automated, on purpose):")
    print("  - Replace the README body with your project's description.")
    print("  - Update the LICENSE copyright holder if needed.")
    print("  - Run: python scripts/health-check.py")
    if args.dry_run:
        print("\nDry run only — no files were changed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

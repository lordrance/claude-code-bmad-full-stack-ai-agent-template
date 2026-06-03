#!/usr/bin/env python3
"""Self-test for apply_overlay.py.

Builds a synthetic "target project" that mimics the shape of a vstorm-co
generated app (its own CLAUDE.md, AGENTS.md, and a minimal .claude/settings.json),
runs apply_overlay.py against it, and asserts the copy + merge + idempotency +
dry-run behavior. Pure stdlib, no network, no generator needed.

Run:  python scripts/test_overlay.py   (exit 0 = all pass)

This guards the merge logic from silent regressions -- the kind of bug that
"looks fine" until a real project's CLAUDE.md gets clobbered.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

FOUNDATION = Path(__file__).resolve().parent.parent
APPLY = FOUNDATION / "scripts" / "apply_overlay.py"

_results: list[tuple[bool, str]] = []


def check(cond: bool, label: str) -> None:
    _results.append((bool(cond), label))


def make_target(root: Path) -> None:
    """Write a synthetic vstorm-like project into root."""
    (root / ".claude").mkdir(parents=True, exist_ok=True)
    (root / "CLAUDE.md").write_text(
        "# CLAUDE.md\n\n## Project Overview\n\nFastAPI + Next.js app. Stack-specific notes here.\n",
        encoding="utf-8",
    )
    (root / "AGENTS.md").write_text("# AGENTS.md\n\nAgent instructions for this project.\n", encoding="utf-8")
    (root / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"allow": ["Read", "Bash(cd backend && uv run pytest*)"]}}, indent=2),
        encoding="utf-8",
    )


def run_apply(target: Path, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(APPLY), str(target), *flags],
        capture_output=True, text=True, encoding="utf-8",
        env={"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", **_os_environ()},
    )


def _os_environ() -> dict:
    import os
    return dict(os.environ)


def test_apply_and_idempotency() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="overlay-test-"))
    try:
        target = tmp / "app"
        target.mkdir()
        make_target(target)

        r = run_apply(target)
        check(r.returncode == 0, f"apply exits 0 (got {r.returncode}; {r.stderr[:200]})")

        # copies landed
        check((target / ".mcp.json").is_file(), "copied .mcp.json")
        check((target / ".claude/hooks/block_dangerous_commands.py").is_file(), "copied safety hook")
        check((target / ".claude/agents/code-reviewer.md").is_file(), "copied code-reviewer subagent")
        check((target / ".claude/commands/loop.md").is_file(), "copied /loop command")
        check((target / "_bmad").is_dir(), "copied _bmad")
        check(any((target / ".claude/skills").glob("bmad-*")), "copied bmad skills")
        check((target / ".claude/.overlay-version").is_file(), "wrote version stamp")

        # settings merged
        s = json.loads((target / ".claude/settings.json").read_text(encoding="utf-8"))
        p = s["permissions"]
        check(p.get("defaultMode") == "acceptEdits", "settings: defaultMode adopted")
        check(any("uv run pytest" in a for a in p["allow"]), "settings: target's own allow kept")
        check("Bash(git status:*)" in p["allow"], "settings: foundation allow merged")
        check(len(p.get("deny", [])) > 0, "settings: deny list added")
        pre = s.get("hooks", {}).get("PreToolUse", [])
        wired = any("block_dangerous_commands.py" in h.get("command", "")
                    for e in pre for h in e.get("hooks", []))
        check(wired, "settings: PreToolUse hook wired")

        # CLAUDE.md merged (both layers, single marker)
        c = (target / "CLAUDE.md").read_text(encoding="utf-8")
        check(c.count("bmad-foundation-overlay:begin") == 1, "CLAUDE.md: exactly one marker")
        check("FastAPI" in c, "CLAUDE.md: target's own content preserved")
        check("Think Before Coding" in c, "CLAUDE.md: foundation baseline appended")

        # AGENTS.md gets a pointer (not the full baseline → no token duplication)
        a = (target / "AGENTS.md").read_text(encoding="utf-8")
        check(a.count("bmad-foundation-overlay:begin") == 1, "AGENTS.md: pointer added once")
        check("Think Before Coding" not in a, "AGENTS.md: baseline NOT duplicated (just a pointer)")

        # copied hook actually blocks
        ev = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf /tmp/x"}})
        hook = target / ".claude/hooks/block_dangerous_commands.py"
        hr = subprocess.run([sys.executable, str(hook)], input=ev, capture_output=True, text=True)
        check(hr.returncode == 2, "copied hook blocks a dangerous command")

        # idempotency: re-run, counts stable
        allow_before = len(p["allow"])
        run_apply(target)
        s2 = json.loads((target / ".claude/settings.json").read_text(encoding="utf-8"))
        c2 = (target / "CLAUDE.md").read_text(encoding="utf-8")
        a2 = (target / "AGENTS.md").read_text(encoding="utf-8")
        check(len(s2["permissions"]["allow"]) == allow_before, "idempotent: allow count stable")
        check(c2.count("bmad-foundation-overlay:begin") == 1, "idempotent: CLAUDE.md still one marker")
        check(a2.count("bmad-foundation-overlay:begin") == 1, "idempotent: AGENTS.md still one marker")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_dry_run_writes_nothing() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="overlay-dry-"))
    try:
        target = tmp / "app"
        target.mkdir()
        make_target(target)
        settings_before = (target / ".claude/settings.json").read_text(encoding="utf-8")
        claude_before = (target / "CLAUDE.md").read_text(encoding="utf-8")

        r = run_apply(target, "--dry-run")
        check(r.returncode == 0, "dry-run exits 0")
        check(not (target / ".mcp.json").exists(), "dry-run: did not copy .mcp.json")
        check(not (target / "_bmad").exists(), "dry-run: did not copy _bmad")
        check((target / ".claude/settings.json").read_text(encoding="utf-8") == settings_before,
              "dry-run: settings.json untouched")
        check((target / "CLAUDE.md").read_text(encoding="utf-8") == claude_before,
              "dry-run: CLAUDE.md untouched")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _git_t(target: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(target), *args], capture_output=True, text=True)


def test_brownfield_protection() -> None:
    """The point of --brownfield: after attaching the overlay to someone else's
    repo, `git status` must show NOTHING from the overlay, so it can't be committed."""
    tmp = Path(tempfile.mkdtemp(prefix="overlay-bf-"))
    try:
        target = tmp / "app"
        target.mkdir()
        make_target(target)
        # make it a real repo with the shared files tracked + committed
        _git_t(target, "init", "-q")
        _git_t(target, "add", "CLAUDE.md", "AGENTS.md", ".claude/settings.json")
        subprocess.run(
            ["git", "-C", str(target), "-c", "user.email=t@t", "-c", "user.name=t",
             "commit", "-q", "-m", "init"],
            capture_output=True, text=True,
        )

        r = run_apply(target, "--brownfield")
        check(r.returncode == 0, f"brownfield apply exits 0 (got {r.returncode}; {r.stderr[:200]})")

        # overlay is physically present locally...
        check((target / "_bmad").is_dir(), "brownfield: _bmad present locally")
        check((target / ".claude/agents/code-reviewer.md").is_file(), "brownfield: subagent present locally")
        c = (target / "CLAUDE.md").read_text(encoding="utf-8")
        check("bmad-foundation-overlay:begin" in c, "brownfield: CLAUDE.md actually merged locally")

        # ...yet git sees nothing (the whole point)
        status = _git_t(target, "status", "--porcelain").stdout.strip()
        check(status == "", f"brownfield: git status clean -- overlay invisible to git (saw {status[:120]!r})")

        ex_path = _git_t(target, "rev-parse", "--git-path", "info/exclude").stdout.strip()
        ex = (target / ex_path).read_text(encoding="utf-8")
        check("_bmad/" in ex, "brownfield: _bmad/ written to .git/info/exclude")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    test_apply_and_idempotency()
    test_dry_run_writes_nothing()
    test_brownfield_protection()

    failed = [label for ok, label in _results if not ok]
    for ok, label in _results:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    print(f"\n{len(_results) - len(failed)}/{len(_results)} passed")
    if failed:
        print("FAILED:\n  - " + "\n  - ".join(failed))
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

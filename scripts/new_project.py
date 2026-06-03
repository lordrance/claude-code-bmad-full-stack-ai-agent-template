#!/usr/bin/env python3
"""One step: generate a vstorm-co project AND stack the foundation overlay on it.

    python scripts/new_project.py <name> [fastapi-fullstack create flags...]

Examples:
    python scripts/new_project.py myapp --preset ai-agent --llm-provider openai
    python scripts/new_project.py myapp -o E:/projects --minimal

It runs `fastapi-fullstack create <name> ...` with Python UTF-8 mode forced on
(the generator's post-gen hook crashes on Windows non-UTF-8 locales otherwise),
then runs apply_overlay.py on the freshly generated project.

Requires `fastapi-fullstack` on PATH (uv tool install fastapi-fullstack).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

FOUNDATION = Path(__file__).resolve().parent.parent


def _output_dir(create_flags: list[str]) -> Path:
    """Mirror the generator's own rule for where the project lands."""
    for flag in ("-o", "--output"):
        if flag in create_flags:
            return Path(create_flags[create_flags.index(flag) + 1]).resolve()
    return Path.cwd()


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: python scripts/new_project.py <name> [create flags...]")
        return 2

    if shutil.which("fastapi-fullstack") is None:
        print("error: 'fastapi-fullstack' is not on PATH.")
        print("install the generator first:  uv tool install fastapi-fullstack")
        return 1

    name, create_flags = args[0], args[1:]
    outdir = _output_dir(create_flags)
    outdir.mkdir(parents=True, exist_ok=True)  # generator requires -o dir to exist
    target = outdir / name

    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}

    print(f"[1/2] generating '{name}' with fastapi-fullstack ...\n")
    gen = subprocess.run(
        ["fastapi-fullstack", "create", name, *create_flags], env=env
    )
    if gen.returncode != 0:
        print("\nGeneration failed; overlay not applied.")
        return gen.returncode

    if not target.is_dir():
        print(f"\nGenerated, but could not locate project at {target}.")
        print(f"Run the overlay yourself: python scripts/apply_overlay.py <dir>")
        return 1

    print(f"\n[2/2] applying foundation overlay onto {target} ...\n")
    return subprocess.run(
        [sys.executable, str(FOUNDATION / "scripts" / "apply_overlay.py"), str(target)]
    ).returncode


if __name__ == "__main__":
    sys.exit(main())

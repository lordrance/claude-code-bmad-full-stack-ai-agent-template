# Combining this foundation with the vstorm-co full-stack generator

Two layers, not competitors:

| Layer | Repo | Gives you |
| --- | --- | --- |
| **Workflow** (this repo) | `claude-code-bmad-foundation` | *How* to work: BMAD SDLC skills, the safety hook, Context7 + Sequential-Thinking MCP, `/loop` and `/docs`, a `code-reviewer` subagent. |
| **Business code** | [`vstorm-co/full-stack-ai-agent-template`](https://github.com/vstorm-co/full-stack-ai-agent-template) | *What* gets built: a FastAPI + Next.js + AI-agent + RAG project, generated fresh each time via the `fastapi-fullstack` CLI. |

The full-stack generator already ships its own `CLAUDE.md`, `AGENTS.md`, and
`.claude/settings.json`, so we **merge** those and **copy** everything else.
`scripts/apply_overlay.py` does both; this foundation repo is the source of truth
*and* the installer.

## One-time setup

```bash
uv tool install fastapi-fullstack          # the business-code generator
# (frontend dev later also needs `bun`, and `make dev` needs Docker; generation itself does not)
```

## Start a new project (the two-step you'll use)

```bash
# from this foundation repo:
python scripts/new_project.py myapp --preset ai-agent --llm-provider openai -o E:/projects
```

That single command generates the full-stack app **and** stacks this foundation's
workflow layer on top. It forces Python UTF-8 mode (so it doesn't crash on a
non-UTF-8 Windows locale), creates the output dir if missing, and refuses early
with an install hint if `fastapi-fullstack` isn't on PATH.

Pick `fastapi-fullstack` flags per project — that's the whole point of choosing the
overlay approach over a frozen template. See `fastapi-fullstack create --help`.

### Or apply onto a project you already generated

```bash
python scripts/apply_overlay.py path/to/your-app            # apply
python scripts/apply_overlay.py path/to/your-app --dry-run  # preview only, writes nothing
```

Re-running is safe (idempotent): copies refresh, the settings/CLAUDE.md/AGENTS.md
merges de-dupe. The merge logic is covered by `scripts/test_overlay.py` — run it
after editing the overlay.

## What the overlay does to the target

- **Copies** (foundation-owned, overwritten on re-run): `.mcp.json`,
  `.claude/hooks/block_dangerous_commands.py`, `.claude/commands/loop.md` + `docs.md`,
  `.claude/agents/` (the `code-reviewer` subagent), `.claude/skills/bmad-*`, `_bmad/`.
- **Merges** `.claude/settings.json`: unions the allow/deny lists (keeping the
  generator's `cd backend && uv run ...` entries) and wires in the PreToolUse safety hook.
- **Merges** `CLAUDE.md`: appends this foundation's behavioral baseline inside a
  `bmad-foundation-overlay` marker block, below the generated project's own stack notes.
- **Notes** `AGENTS.md` (if present): adds a short pointer block (not the full baseline
  -- that would double the context an agent loads) so it stays consistent with CLAUDE.md.
- **Stamps** `.claude/.overlay-version` with the foundation revision + date, so you can
  tell which overlay a project has and re-apply after the foundation changes.
- **Leaves untouched** the generator's own `.claude/rules/` and `.claude/commands/`
  (`add-endpoint`, `fix-issue`, `review`).

### Known constraint: the safety hook uses a project-root-relative path

The wired hook command is `python .claude/hooks/block_dangerous_commands.py`
(relative). It resolves correctly in normal use, because Claude Code's working
directory stays at the project root. It only breaks if you manually `cd` out of the
project root and run shell commands from there. The portable `$CLAUDE_PROJECT_DIR`
form is **deliberately not used**: on Windows that variable is passed literally to
`cmd.exe` (no `$VAR` expansion) and would break the hook outright.

## Brownfield: attach to a project you don't own

`new_project.py` is for **new** projects (it generates a fresh app). To add a feature
to **someone else's existing repo**, don't generate — *attach* the workflow with
`--brownfield`, which applies the overlay locally and then makes git ignore it so your
feature commits never carry the framework:

```bash
python scripts/apply_overlay.py path/to/their-repo --brownfield
```

How the protection works:

- **Added files** (`_bmad/`, `.claude/skills/`, `.claude/agents/`, the hook, `.mcp.json`,
  `.claude/.overlay-version`, the `/loop` + `/docs` commands) are appended to
  `.git/info/exclude` — a repo-private ignore file that is never committed and never
  seen by collaborators.
- **Merged-into files** that were already tracked (their `CLAUDE.md`, `AGENTS.md`,
  `.claude/settings.json`) are flagged with `git update-index --skip-worktree`, so the
  local edits are hidden from `git status` and can't be staged by accident.

Net effect: `git status` shows nothing from the overlay; `git add .` is safe.
`scripts/test_overlay.py` asserts exactly this (a real throwaway git repo ends up with
a clean status after `--brownfield`).

Recommended brownfield flow once attached: `@analyst investigate ...` (or
`bmad-document-project`) to build a mental model first, then `bmad-quick-dev` / `@dev`
to implement *following the project's existing conventions*, then the `code-reviewer`
subagent before handing back. Commit only your feature code.

To detach later: delete the added files and run
`git update-index --no-skip-worktree CLAUDE.md AGENTS.md .claude/settings.json`.

## DeepSeek as the LLM

The generator has no native `deepseek` option, but DeepSeek is OpenAI-compatible.
Generate with `--llm-provider openai`, then in the project's `.env` point the
OpenAI-compatible base URL at DeepSeek (`https://api.deepseek.com`), set the model
(e.g. `deepseek-chat`), and put your DeepSeek key. Confirm the exact PydanticAI
setting via `/docs pydantic-ai openai-compatible` before wiring it.

# Combining this foundation with the vstorm-co full-stack generator

Two layers, not competitors:

| Layer | Repo | Gives you |
| --- | --- | --- |
| **Workflow** (this repo) | `claude-code-bmad-foundation` | *How* to work: BMAD SDLC skills, the safety hook, Context7 + Sequential-Thinking MCP, `/loop` and `/docs`. |
| **Business code** | [`vstorm-co/full-stack-ai-agent-template`](https://github.com/vstorm-co/full-stack-ai-agent-template) | *What* gets built: a FastAPI + Next.js + AI-agent + RAG project, generated fresh each time via the `fastapi-fullstack` CLI. |

The full-stack generator already ships its own `CLAUDE.md` and `.claude/settings.json`,
so we **merge** those two files and **copy** everything else. `scripts/apply_overlay.py`
does both; this foundation repo is the source of truth *and* the installer.

## One-time setup

```bash
uv tool install fastapi-fullstack          # the business-code generator
# (frontend dev later also needs `bun`; generation itself does not)
```

## Start a new project (the two-step you'll use)

```bash
# from this foundation repo:
python scripts/new_project.py myapp --preset ai-agent --llm-provider openai -o E:/projects
```

That single command:
1. generates `E:/projects/myapp` with `fastapi-fullstack` (Python UTF-8 mode forced
   on, so it doesn't crash on a Windows non-UTF-8 locale), then
2. stacks this foundation's workflow layer onto it.

Pick `fastapi-fullstack` flags per project — that's the whole point of choosing the
overlay approach over a frozen template. See `fastapi-fullstack create --help`.

### Or apply onto a project you already generated

```bash
python scripts/apply_overlay.py E:/projects/myapp
```

Re-running is safe (idempotent): copies refresh, the settings/CLAUDE.md merges de-dupe.

## What the overlay does to the target

- **Copies** (overwrites these foundation-owned files): `.mcp.json`,
  `.claude/hooks/block_dangerous_commands.py`, `.claude/commands/loop.md` + `docs.md`,
  `.claude/skills/bmad-*`, `_bmad/`.
- **Merges** `.claude/settings.json`: unions the allow/deny lists (keeping the
  generator's `cd backend && uv run …` entries) and wires in the PreToolUse safety hook.
- **Merges** `CLAUDE.md`: appends this foundation's behavioral baseline inside a
  `bmad-foundation-overlay` marker block, below the generated project's own stack notes.
- **Leaves untouched** the generator's own `.claude/rules/` and `.claude/commands/`
  (`add-endpoint`, `fix-issue`, `review`).

## DeepSeek as the LLM

The generator has no native `deepseek` option, but DeepSeek is OpenAI-compatible.
Generate with `--llm-provider openai`, then in the project's `.env` point the
OpenAI-compatible base URL at DeepSeek (`https://api.deepseek.com`), set the model
(e.g. `deepseek-chat`), and put your DeepSeek key. Confirm the exact PydanticAI
setting via `/docs pydantic-ai openai-compatible` before wiring it.
```

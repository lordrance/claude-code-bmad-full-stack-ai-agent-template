# claude-code-bmad-foundation

A **lightweight** Claude Code template for solo developers who want to ship code fast. The heavy lifting of "how do features get planned, designed, built, and tested" is handed to [**BMAD-METHOD**](https://github.com/bmad-code-org/BMAD-METHOD); this repo only provides the minimum scaffolding above it.

This is a **base template**, not an application. It has no business code, no tech stack, no app features.

## Who this is for

**Use this if you...**
- Work solo or in a tiny team (1–3 people)
- Want Claude Code to follow a structured PRD → architecture → stories → code → QA workflow ([BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD))
- Want a safety floor (Claude can't `rm -rf`, read `.env`, force-push) plus ~80 pre-approved read/build/test commands so you don't click "Approve" all day
- Will probably build something with a frontend (Playwright is pre-staged)

**Use [`claude-code-industrial-workbench`](https://github.com/lordrance/claude-code-industrial-workbench) instead if you...**
- Have 4+ collaborators and need branch protection, CODEOWNERS, signed commits
- Handle regulated data (HIPAA, GDPR, PCI, etc.)
- Ship to real customers and need full CI / security / scorecard / SBOM workflows

## Quickstart

```bash
# 1. On github.com, click "Use this template" → create your new repo.

# 2. Clone it locally
gh repo clone <your-org>/<your-new-project> && cd <your-new-project>

# 3. Verify the template installed cleanly (~20 invariants checked)
python scripts/health-check.py

# 4. If your project has a frontend, activate Playwright (one-time)
pnpm install && pnpm e2e:install

# 5. Open Claude Code and talk to the BMAD PM agent
#    @pm I want to build <one sentence about your project>
#    BMAD then drives PM → Architect → Dev → QA, one story at a time.
```

Full walkthrough in [`docs/usage.md`](./docs/usage.md).

## 🔗 Combine with a full-stack app generator (vstorm-co)

This foundation is the **workflow layer** — *how* you work (the BMAD PRD→Dev→QA
loop, the safety hook, Context7 MCP, `/loop`). It pairs with a **business-code
layer** — *what* gets built. The natural partner is
[`vstorm-co/full-stack-ai-agent-template`](https://github.com/vstorm-co/full-stack-ai-agent-template),
a generator for FastAPI + Next.js + AI-agent + RAG projects. They are two layers,
not competitors — you can **stack this foundation onto a freshly generated app**:

```bash
# one-time: install the business-code generator
uv tool install fastapi-fullstack

# every new project (pick any generator flags you like):
python scripts/new_project.py myapp --preset ai-agent --llm-provider openai -o E:/projects
```

That single command generates the full-stack app **and** stacks this foundation's
workflow layer on top (copies BMAD + MCP + the safety hook; merges the two files
both templates own — `CLAUDE.md` and `.claude/settings.json`). To overlay onto a
project you already generated:

```bash
python scripts/apply_overlay.py path/to/your-app
```

Both scripts are pure-stdlib, idempotent, and force Python UTF-8 mode so they don't
choke on non-UTF-8 Windows locales. Full details — what's copied, what's merged,
and how to point the LLM at DeepSeek — in [`docs/combine-with-fullstack.md`](./docs/combine-with-fullstack.md).

## 🚀 How to build a project with this — step by step

A concrete example: say you want an **AI customer-support bot** that reads your
product docs and answers users in a chat UI.

**0. One-time setup** — install the business-code generator:

```bash
uv tool install fastapi-fullstack
```

**1. Create the project — one command** (run from this repo):

```bash
python scripts/new_project.py support-bot --preset ai-agent --llm-provider openai -o E:/projects
```

This generates the FastAPI + Next.js + AI-agent + RAG app **and** stacks the
workflow layer on top, producing `E:/projects/support-bot/`. Add `--dry-run` to
preview without writing anything. (Using DeepSeek? Generate with
`--llm-provider openai`, then point the project's `.env` at `https://api.deepseek.com`.)

**2. Open the generated project in Claude Code** — open the new `support-bot/`
folder in a fresh Claude Code window. The workflow layer is now live
automatically: the safety hook (no `rm -rf` / `.env` reads / force-push),
low-friction `acceptEdits` mode, Context7 for current library docs, the BMAD
agents, and a `code-reviewer` subagent.

**3. Let BMAD turn the idea into code — the core loop.** Talk to Claude like
you're chatting, and go **one story at a time**:

```text
@pm            I want an AI support bot that reads my product docs and answers users in a chat UI
@architect     read the PRD and propose an architecture
@scrum-master  break the architecture into developer stories
@dev           implement story 1.1
@qa            verify story 1.1
```

Then commit that one story and move to the next:

```bash
git add . && git commit -m "feat: document upload (story 1.1)"
```

Repeat `@dev` / `@qa` for story 1.2, 1.3, … Each story is small and mergeable —
don't ask it to "build everything at once."

**4. Or autopilot a story** — instead of `@dev`→`@qa` by hand:

```text
/loop story-1.1
```

runs dev → review (on a cheaper Haiku model) → fix, up to 3 rounds, then hands you
one summary at the end.

**Cheat sheet**

| You want to… | Do this |
| --- | --- |
| Start a new project | `python scripts/new_project.py <name> --preset ai-agent -o E:/projects` |
| Look up a library's current API | `/docs react useEffect` (inside the project) |
| Turn a requirement into code | `@pm` → `@architect` → `@scrum-master` → `@dev` → `@qa`, **one story at a time** |
| Autopilot dev + review | `/loop story-x.x` |
| Actually run the app | follow the generated project's own README (usually `make dev`, needs Docker) |

## 🛠️ Modify someone else's project (brownfield) — without polluting their repo

The daily-work case: your boss hands you a half-built project and asks for a
feature. You want this workflow's tooling **locally**, but your commits must **not**
drag the framework into their repo. Use `--brownfield`:

```bash
python scripts/apply_overlay.py D:/work/boss-project --brownfield
```

This applies the overlay **and makes git ignore it**:
- files it *adds* (`_bmad/`, `.claude/skills/`, the hook, `.mcp.json`, …) are written
  to the repo-private `.git/info/exclude` (local-only, never committed, invisible to
  teammates);
- files it *merged into* an existing tracked file (their `CLAUDE.md`,
  `.claude/settings.json`) are flagged `git update-index --skip-worktree`.

Net result: `git status` stays clean of the overlay, so you can `git add .` and commit
your feature freely and **never upload the framework**. (Verified by
`scripts/test_overlay.py`.)

Then work brownfield-style — understand first, change surgically:

```text
@analyst   investigate how <area> works in this codebase    # build a mental model first
@dev       implement <the feature>, following the existing patterns and file layout
```

Use `bmad-quick-dev` for changes that must match the project's existing conventions,
`/docs <lib>` for the libraries they use, and the `code-reviewer` subagent before you
hand it back. Commit **only your feature code**.

**To detach later:** delete the added files and run
`git update-index --no-skip-worktree CLAUDE.md AGENTS.md .claude/settings.json`.

## 1. What this is

- A Karpathy-style [`CLAUDE.md`](./CLAUDE.md) — the upstream behavioral baseline plus a short section telling Claude to use the template's installed tools (Context7, /loop, different-model code review) before training memory.
- Basic project hygiene: [`.gitignore`](./.gitignore), [`.gitattributes`](./.gitattributes), [`.editorconfig`](./.editorconfig), [`LICENSE`](./LICENSE) (MIT).
- A single safety hook: `.claude/hooks/block_dangerous_commands.py` — prevents Claude from running `rm -rf`, reading `.env`, force-pushing, etc.
- Two pre-wired MCP servers in [`.mcp.json`](./.mcp.json): **Context7** (live, version-specific library docs — no stale-API hallucinations) and **Sequential Thinking** (Anthropic-maintained MCP for structured multi-step reasoning that complements BMAD's planning chain). Both are free, no API key needed.
- **Playwright pre-staged** for frontend end-to-end tests: [`package.json`](./package.json), [`playwright.config.ts`](./playwright.config.ts), and [`e2e/example.spec.ts`](./e2e/example.spec.ts) (`test.skip`'d placeholder). Activate per derived project via `pnpm install && pnpm e2e:install`. If your project is backend-only or CLI-only, delete these three files.
- **Self-verification:** [`scripts/health-check.py`](./scripts/health-check.py) — cross-platform Python (no deps). Run `python scripts/health-check.py` after deriving the template to verify ~20 invariants at once (file presence, JSON validity, MCP entries, Playwright stage, BMad install, runtime tools on PATH, safety hook compiles). Exit 0 = green.
- GitHub PR + Issue templates in [`.github/`](./.github/) — language-agnostic, keeps contributions structured.
- **BMAD-METHOD installed on top** — provides the PM / Architect / Developer / QA workflow and 12+ specialized agents.
- Two short docs in `docs/` explaining how to use the template and how it relates to the heavyweight sibling repo.

**Prerequisites:** [Node 18+](https://nodejs.org/) and [pnpm](https://pnpm.io/installation) (`npm install -g pnpm`) are required to activate Playwright. If you'll never need a frontend, you can skip both and delete the Playwright files (see above).

## 2. What is NOT in here (by design)

- No application-stack manifest (`pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`, etc.) — the only `package.json` is the minimal one that pulls in Playwright as a devDependency.
- No `Dockerfile`, Terraform, Kubernetes, or app-framework configs (vite/next/jest/pytest/etc.) — `playwright.config.ts` is the only framework config and is opt-out (delete it for non-frontend projects).
- No `src/`, `app/`, `server/`, `client/` — no source code skeleton. (`e2e/` is the Playwright test directory, not application code.)
- No CI / security / supply-chain workflows. Those live in the heavyweight sibling repo: [`claude-code-industrial-workbench`](https://github.com/lordrance/claude-code-industrial-workbench).
- No SuperClaude, no wshobson/agents — not installed by default to keep Claude's tool surface focused.
- No homemade SDLC workflow (specs/, .specify/, custom skills, custom subagents) — BMAD owns this layer.

## 3. How to use this template

The Quickstart above is the 5-command version. For the deeper walkthrough (BMAD agent handoffs, auto-pilot mode, memory layers, graduation tools), see [`docs/usage.md`](./docs/usage.md).

## 4. Related: when to use the full workbench instead

If you're working on a multi-person project, dealing with regulated data, or already shipping to customers — use the heavyweight sibling: [`claude-code-industrial-workbench`](https://github.com/lordrance/claude-code-industrial-workbench). It adds CODEOWNERS, branch protection, OpenSSF Scorecard, SBOM / container / IaC scanning, AI governance policies, and a Tier 1.5 universal engineering skeleton.

See [`docs/decision-bmad-vs-full-workbench.md`](./docs/decision-bmad-vs-full-workbench.md) for the full trade-off.

## 5. Attribution

This template includes BMAD-METHOD-generated files from [`bmad-code-org/BMAD-METHOD`](https://github.com/bmad-code-org/BMAD-METHOD). BMAD-METHOD is licensed under MIT. BMad-related names and trademarks (BMad™, BMad Method™, BMAD-METHOD™, BMad Core™) belong to BMad Code, LLC. **This repository is not an official BMAD project** and is not affiliated with, sponsored by, or endorsed by BMad Code, LLC.

The full list of third-party components and the license/trademark scope live in [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md).

---

License: [MIT](./LICENSE). Not affiliated with, endorsed by, or created by Anthropic, GitHub, Cursor, or Andrej Karpathy.

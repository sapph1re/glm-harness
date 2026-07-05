# glm-harness

Mission: reliable, versatile access to frontier open-source models (GLM 5.x) with Claude-Code-grade agentic workflows — tools, subagents, browser use, headless orchestration.

## Success criteria

- **A — GLM subagents from Claude Code**: a running Claude Code session can spawn a subagent whose LLM is GLM 5.x, give it full tools, communicate with it, and collect results.
- **B — Independent GLM-native harness**: a standalone Claude-Code-like harness where GLM 5.x is the driving model (reusing/retargeting Claude Code itself or an open-source harness like OpenCode).

Either suffices; both are being pursued until one proves out end-to-end.

## Constraints

- This machine (16 GB RAM MacBook) must NOT run models locally — inference via API providers (Z.ai, OpenRouter, DeepInfra, …) or a rented server, whichever is more economical.
- Final deliverables must be globally available to any Claude Code session (global skills / `~/.local/bin` wrappers / global CLAUDE.md pointers), not confined to this directory. This directory holds the working artifacts.

## Quickstart (new machine)

Prereqs: the Claude Code CLI (`claude`, v2.1.x+) on PATH; Python 3; a [Z.ai](https://z.ai/subscribe)
account with a GLM Coding Plan (Lite is enough) or API credit — create an API key at
z.ai → API Keys.

```sh
git clone <this-repo> && cd glm-harness
mkdir -p ~/.config/glm-harness/profiles ~/.local/bin
cp config/env.example ~/.config/glm-harness/env        # then paste your Z.ai key into it
cp config/profiles/*.env ~/.config/glm-harness/profiles/
chmod 600 ~/.config/glm-harness/env ~/.config/glm-harness/profiles/*
ln -s "$PWD/bin/glm-agent" "$PWD/bin/claude-glm" "$PWD/bin/glm-smoke" ~/.local/bin/
```

Verify — no key needed (mock endpoint), then live:

```sh
python3 mock/mock_anthropic.py 8399 &
GLM_PROFILE=mock glm-smoke          # plumbing only; cache/subagent tests WARN — expected
kill %1
glm-smoke                           # live battery (~8 quota invocations)
```

Then: `glm-agent "task"` for headless agents (JSON: `--output-format json`),
`claude-glm` for the full interactive Claude Code UX on GLM-5.2.

Optional — teach your Claude Code sessions to drive GLM agents (skills):

```sh
cp -r skills/glm-agent skills/glm-review ~/.claude/skills/
```

Fully-open-source alternative harness on the same plan: [OpenCode](https://opencode.ai) —
`opencode run -m zai-coding-plan/glm-5.2 "task"`.

## Layout

- `docs/` — architecture and design docs (source of truth)
- `research/` — research findings (provider landscape, harness survey, economics)
- `bin/` — wrapper scripts / launchers (`glm-agent`, `claude-glm`, `glm-smoke`)
- `config/` — provider env profiles (`env.example` → `~/.config/glm-harness/env` on first
  setup — never overwrite an existing one; `profiles/*.env` for `GLM_PROFILE=<name>`)
- `mock/` — mock Anthropic API server for plumbing validation without a provider key

## Status

- 2026-07-04: project started. Mechanism validated against local mock (full tool loop, resume, JSON). Deep research completed (`research/`).
- 2026-07-05: **MISSION ACCOMPLISHED — both criteria live on GLM-5.2** via Z.ai coding plan (Lite):
  - **A**: `glm-agent` spawns headless GLM-5.2 Claude Code agents — smoke battery 6/6 PASS (tool loop, resume, prompt caching ✓, Task sub-subagents ✓, structured output ✓); real coding task independently verified (7/7 tests); WebSearch works (Z.ai server-side); browser use works (Playwright MCP); WebFetch absent (use curl/MCP).
  - **B**: `claude-glm` (full Claude Code UX on GLM-5.2) + OpenCode 1.17.13 (`opencode run -m zai-coding-plan/glm-5.2`, tool use verified).
  - Rollout: `glm-agent`/`claude-glm`/`glm-smoke` on PATH (`~/.local/bin`), global `/glm-agent` skill, CLAUDE.md pointer.
  - Quota: full validation night ≈ 3% of 5h window / 1% of weekly (Lite). GLM-5.2 costs 3× quota during peak 13:00–17:00 Bangkok.

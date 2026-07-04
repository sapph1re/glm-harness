# Architecture

## Core mechanism (validated 2026-07-04)

Claude Code (v2.1.201) is fully retargetable at any endpoint speaking the
Anthropic wire format (`/v1/messages`), via environment variables:

| Variable | Effect |
|---|---|
| `ANTHROPIC_BASE_URL` | All API traffic goes here instead of api.anthropic.com |
| `ANTHROPIC_AUTH_TOKEN` | Sent as `Authorization: Bearer <token>` |
| `ANTHROPIC_MODEL` | Arbitrary model ID passed through in requests |
| `ANTHROPIC_SMALL_FAST_MODEL` | Model for background/haiku-class calls |
| `CLAUDE_CONFIG_DIR` | Isolated config so main login/config is untouched |

Validated against a local mock server (`mock/mock_anthropic.py`), with zero
provider dependency:

1. **Text turn**: `claude -p` hit the mock at `/v1/messages?beta=true`,
   streamed SSE, passed arbitrary model ID through, sent its full 24-tool
   harness, returned clean JSON (`result`, `session_id`, `usage`).
2. **Full agentic loop**: mock scripted a `tool_use` (Bash) response;
   Claude Code executed the command (proof file written), returned the
   `tool_result` to the endpoint, and completed on the follow-up text turn.
   `num_turns: 2`, no errors.

Consequence: a GLM-class model behind an Anthropic-compatible endpoint gets
the ENTIRE Claude Code harness — tools, permission system, subagents, MCP,
skills, hooks — with no code changes.

## Components

- `bin/glm-agent` — headless GLM subagent (criterion A). Wraps
  `claude -p --dangerously-skip-permissions` with provider env injected and
  isolated config dir. Any Claude Code session (or script) can spawn it via
  Bash, get text or `--output-format json` (incl. `session_id` for
  `--resume` multi-turn), full tool set enabled.
- `bin/claude-glm` — interactive Claude Code TUI on GLM (criterion B).
  Identical env plumbing, no `-p`.
- `config/env.example` → `~/.config/glm-harness/env` — single source of
  provider truth (`GLM_BASE_URL`, `GLM_AUTH_TOKEN`, `GLM_MODEL`,
  `GLM_SMALL_MODEL`). Swap mock → real provider by editing this file only.
- `mock/mock_anthropic.py` — mock Anthropic API server (streaming + JSON +
  count_tokens; scripted tool-use scenario triggered by "TOOL-LOOP-TEST" in
  the prompt). Regression-test the plumbing without spending tokens.

## Isolation model

GLM sessions run with `CLAUDE_CONFIG_DIR=~/.config/glm-harness/claude-config`:
separate auth (provider token, not the Anthropic subscription), separate
history/sessions, seeded `hasCompletedOnboarding`. Project-level `.claude/`
(CLAUDE.md, agents, skills) still applies inside whatever repo the agent
works in. The user's global `~/.claude` is never touched.

## Test procedure (no key needed)

```sh
cd mock && python3 mock_anthropic.py 8399 &   # start mock
cd sandbox
../../bin/glm-agent "TOOL-LOOP-TEST"          # expect TOOL-LOOP-COMPLETE + tool-proof.txt
../../bin/glm-agent --output-format json "hi" # expect MOCK-OK JSON envelope
```

## Live validation (2026-07-05, Z.ai coding plan Lite, GLM-5.2)

All via `glm-agent` against `https://api.z.ai/api/anthropic`:

| Capability | Result |
|---|---|
| Text turn + JSON envelope | PASS (6.6 s first call) |
| Agentic tool loop (Write/Bash) | PASS |
| Multi-turn `--resume` | PASS (context retained) |
| Prompt caching | **PASS — real cache_read tokens (17.6k)** |
| Task-tool subagents (GLM spawning sub-subagents) | PASS |
| Structured output `--json-schema` | PASS |
| Real coding task (module + 7 tests, iterate) | PASS — 4 turns/61 s, tests independently re-run: 7/7 |
| WebSearch | PASS (Z.ai server-side substitute; live news retrieved) |
| Browser use (Playwright MCP via `--mcp-config`) | PASS — `npx -y` required, else MCP dies on install prompt |
| WebFetch | ABSENT on third-party endpoints — use `curl` or web-reader MCP |
| Thinking-block/beta-field 400s (top researched risk) | did not occur |

Criterion B additionally validated on OpenCode 1.17.13:
`opencode run -m zai-coding-plan/glm-5.2` with project `opencode.json`
`{"permission":{"edit":"allow","bash":"allow"}}` — tool use verified.
OpenCode auth is non-interactive via `~/.local/share/opencode/auth.json`
(`zai-coding-plan` provider, models.dev registry).

Quota observed: ~20 invocations ≈ 3% of the 5-hour window, 1% of weekly
(Lite tier). GLM-5.2 burns 3× quota during peak 13:00–17:00 Asia/Bangkok.
Separate monthly quota for Web-Search/Reader MCP calls.

## Global rollout

- `~/.local/bin/{glm-agent,claude-glm,glm-smoke}` → symlinks into this repo
- `~/.claude/skills/glm-agent/SKILL.md` — any Claude Code session can spawn
  GLM subagents (usage, browser recipe, limits, ops runbook)
- Global CLAUDE.md "External Models" entry points here
- Provider key: `~/.config/glm-harness/env` (mode 600; never committed)

## Open items

- Long-horizon orchestration quality on GLM-5.2 (benchmarks say weakest spot
  — SWE-Marathon 13 vs Opus 26): keep delegated tasks scoped; verify outputs.
- Anthropic doesn't support non-Claude models behind Claude Code: a CLI update
  can break retargeting. Mitigation: run `glm-smoke` after Claude Code updates;
  mock profile catches plumbing regressions free.
- Possible follow-ups: DeepSeek overflow profile live-test, ZCode (Zhipu's own
  harness) evaluation, `--bare` + inline `--settings` env precedence test.

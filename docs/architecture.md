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

## Open items

- Provider selection + real key (research workflow: providers, Anthropic-compat
  endpoints, economics) — see `research/` once written.
- Live end-to-end verification on real GLM (tool-call fidelity, subagents,
  long agentic sessions).
- Global rollout: symlinks in `~/.local/bin`, a global skill for spawning GLM
  subagents, CLAUDE.md pointer.

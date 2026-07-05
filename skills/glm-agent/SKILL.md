---
name: glm-agent
description: Spawn subagents running on GLM-5.2 (open-source frontier model via Z.ai) with the full Claude Code tool set — file ops, bash, subagents, WebSearch, MCP/browser. Use when the user asks to run something "on GLM", delegate work to a GLM agent, offload bulk/parallel work to the cheaper open model, get a non-Anthropic second opinion, or when Anthropic quota/availability is constrained. Also covers claude-glm (interactive Claude Code UX on GLM-5.2).
---

# GLM-5.2 subagents

`glm-agent` (on PATH; requires the Claude Code CLI `claude` on PATH) spawns a headless Claude Code agent whose LLM is GLM-5.2, via Z.ai's official Anthropic-compatible endpoint. Full tool set. It uses a separate `CLAUDE_CONFIG_DIR` — that isolates config/auth/history only, it is NOT a sandbox: the agent has this user's full privileges and bypasses permission prompts by default (`GLM_AGENT_SAFE=1` disables; `GLM_MAX_TURNS`, default 50, caps runaways). Project home: `your glm-harness clone`.

## Spawning

```sh
glm-agent "task prompt"                          # one-shot, prints result text
glm-agent --output-format json "task"            # JSON: result, session_id, usage, modelUsage
glm-agent --resume <session_id> "follow-up"      # continue that agent's session
glm-agent --json-schema '<schema>' "task"        # adds structured_output field
GLM_PROFILE=<name> glm-agent "task"              # alternate provider profile (see Ops)
```

- Run via Bash from the directory the agent should work in (it inherits cwd). Long tasks: `run_in_background`.
- **Want to resume later? Use `--output-format json` on the FIRST call** — the plain one-shot prints text only and discards the session_id.
- Browser use (validated): attach Playwright MCP — keep `-y` and the version pin (unpinned `@latest` is a supply-chain risk; 0.0.77 is the validated version):
  `glm-agent --mcp-config '{"mcpServers":{"playwright":{"command":"npx","args":["-y","@playwright/mcp@0.0.77","--browser","chrome","--headless"]}}}' --strict-mcp-config "task"`
- Interactive full-TUI variant for the user: `claude-glm` (don't run TUIs from an agent; suggest it to the user instead).

## Capabilities & limits (validated 2026-07-05)

- Works: full agentic tool loop, Task-tool sub-subagents, multi-turn resume, prompt caching (real cache_read tokens on Z.ai), WebSearch (Z.ai server-side substitute), structured output, MCP servers.
- Missing: WebFetch tool (absent on third-party endpoints) — have the agent use bash `curl` or an MCP web-reader instead.
- Quality: GLM-5.2 ≈ 1–4 pts behind Opus 4.8 on agentic coding; weaker on very-long-horizon orchestration — keep tasks scoped, verify results independently (e.g. run its tests yourself).
- **Concurrency: cap at ~3 parallel agents per key.** Observed on the Lite tier: 5 concurrent spawns → spurious `"Prompt is too long"` errors (looks like a token-shaped rate-limit response, not a real prompt-size problem). Space launches or reduce parallelism, then retry.

## Troubleshooting (symptom → action)

- `is_error: true` with "Prompt is too long" right after spawn, prompt is small → concurrency/TPM limit: drop to ≤3 parallel agents, retry serially.
- "API Error: Server error mid-response" → transient Z.ai fault: retry once; if persistent, check https://status.z.ai.
- Errors mentioning rate limit / quota / 429 → 5h-window or weekly quota exhausted: check usage at z.ai/manage-apikey/coding-plan/personal/usage; wait for the window reset, or switch profile (`GLM_PROFILE=deepseek` — needs its key filled in `~/.config/glm-harness/profiles/deepseek.env`).
- 401/403 → key revoked or wrong: check `~/.config/glm-harness/env`.
- Result quality degraded / agent loops → lower `GLM_MAX_TURNS`, split the task, or verify off-peak (GLM-5.2 burns 3× quota during peak 13:00–17:00 Bangkok = 06:00–10:00 UTC; check: `TZ=Asia/Bangkok date +%H` in 13..16 → peak).
- After a Claude Code CLI update, if retargeting breaks (unsupported officially by Anthropic) → run `glm-smoke` to characterize; the mock profile isolates plumbing from provider issues.

## Ops

- Config/key: `~/.config/glm-harness/env` (never overwrite — holds the live key). Alternate profiles: `~/.config/glm-harness/profiles/{mock,deepseek,kimi}.env` via `GLM_PROFILE=<name>` (deepseek/kimi are documented-but-untested until keys exist).
- Health check: `glm-smoke` (live, ~8 quota invocations). Free plumbing check: `python3 <your-clone>/mock/mock_anthropic.py 8399 &` then `GLM_PROFILE=mock glm-smoke` (cache/subagent tests WARN on mock — expected).
- OpenCode alternative (independent open-source harness, same plan): `opencode run -m zai-coding-plan/glm-5.2 "task"` (needs `{"permission":{"edit":"allow","bash":"allow"}}` in a project `opencode.json` for headless tool use).

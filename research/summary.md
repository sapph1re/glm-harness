# Research summary (2026-07-04)

Full structured findings with sources: `research-full.json` (5 agents + critique, 512K tokens of web research). This file is the actionable digest.

## The model

**GLM-5.2** (Z.ai/Zhipu, released 2026-06-16) is the current open-weights frontier: MoE 744B total / 40B active, 1M context, 128K max output, MIT-licensed weights (`zai-org/GLM-5.2` on HF). Model IDs: `glm-5.2` (Z.ai API), `glm-5.2[1m]` (Claude Code 1M-context routing), `z-ai/glm-5.2` (OpenRouter).

Vendor benchmarks (vs Claude Opus 4.8): SWE-bench Pro 62.1 vs 69.2 · Terminal-Bench 2.1 **82.7 with the Claude Code harness** vs 85.0 · FrontierSWE 74.4 vs 75.1 · MCP-Atlas 76.8 vs 77.8 · AIME-2026 99.2. Beats GPT-5.5 on several long-horizon suites at ~1/6 the price. Weakest spots vs Opus: SWE-Marathon (13.0 vs 26.0), Tool-Decathlon (48.2 vs 59.9) — i.e. very long unattended orchestration.

## Criterion B is officially supported by the provider

Z.ai ships a **first-party Claude Code integration**: `ANTHROPIC_BASE_URL=https://api.z.ai/api/anthropic`, `ANTHROPIC_AUTH_TOKEN=<z.ai key>`. Flagship config (their docs): `ANTHROPIC_DEFAULT_SONNET_MODEL=glm-5.2[1m]`, `ANTHROPIC_DEFAULT_OPUS_MODEL=glm-5.2[1m]`, `ANTHROPIC_DEFAULT_HAIKU_MODEL=glm-4.5-air`, `CLAUDE_CODE_AUTO_COMPACT_WINDOW=1000000`, `API_TIMEOUT_MS=3000000`. Claude Code `/effort` maps low/med/high→GLM "high", xhigh/max→GLM "max". Same official pattern exists at DeepSeek (`api.deepseek.com/anthropic`), Moonshot Kimi (`api.moonshot.ai/anthropic`), MiniMax (`api.minimax.io/anthropic`) — the config layer supports them as alternate profiles.

Notes: `ANTHROPIC_SMALL_FAST_MODEL` is deprecated → use `ANTHROPIC_DEFAULT_HAIKU_MODEL`. Built-in subagents hardcode Claude model names → pin `CLAUDE_CODE_SUBAGENT_MODEL`. Claude Code's native WebSearch is Anthropic-server-side → unavailable on third-party bases; Z.ai plans bundle a Web-Search MCP as replacement. Anthropic's stance: routing Claude Code to non-Claude models is "not supported" (works, but any update can break it → pin version, keep a daily smoke test).

## Criterion A pattern (mixed-model subagents)

Native per-subagent provider routing does NOT exist in Claude Code (open issue #38698). The canonical pattern is exactly what `bin/glm-agent` does: Bash-spawn `claude -p` with per-invocation env (`ANTHROPIC_BASE_URL` etc.). Verified: per-invocation env retargeting works; behind a custom base URL any model string passes through. `--output-format json` gives result/session_id/usage/modelUsage; `--resume <id>` continues sessions; `--json-schema` gives structured output; `--agents '<json>'` defines session subagents; `--bare` exists for stripped scripted calls (auth behavior with AUTH_TOKEN untested). Footgun: an `env` block in a settings FILE beats shell exports — our isolated `CLAUDE_CONFIG_DIR` controls this; keep its settings.json env-free.

## Harness alternatives (open-source, for independence from Claude Code)

1. **OpenCode** (sst/opencode, 182k★, MIT, daily releases) — best-in-class: native Z.ai/GLM Coding Plan auth, real subagents with per-agent models, headless `opencode run --format json` + HTTP server + SDK. Z.ai officially documents it.
2. **Qwen Code** (25.8k★, Apache-2.0) — runner-up; strongest headless budgets/structured output.
3. Watch: **ZCode** — Zhipu's own harness (shipped ~2026-07-01), uninvestigated.
Dead/dormant: Roo Code (archived), Aider (dormant), Codex CLI (Responses-only, no Z.ai direct), Crush (not OSI, no headless JSON).

## Economics (heavy agentic use)

- **GLM Coding Plan** (includes GLM-5.2 everywhere, official Claude Code support): list Lite $18/mo (~80 prompts/5h), Pro $72 (~400/5h), Max $160 (~1600/5h). **Checkout verified 2026-07-04**: billing-cycle discounts — monthly −10% ($16.20/$64.80/$144), quarterly −20%, yearly −30% ($12.60/$50.40/$112/mo). 1 prompt ≈ 15–20 model invocations. GLM-5.2 burns 3× quota during peak 14:00–18:00 UTC+8 (= 13:00–17:00 Bangkok), 1× off-peak during promo. Max quota ≈ $1.7–3.6k/mo of API-equivalent usage.
- Pay-per-token GLM-5.2: Z.ai direct $1.40/$4.40 ($0.26 cached); cheapest via OpenRouter ~$0.84/$2.64 (StreamLake). Heavy day ≈ $23–120.
- Cost-floor hedge: DeepSeek v4 API (no quota windows, ~$3–10/day) — weaker but genuinely 24/7.
- Self-hosting (8×H200, ~$12–25k/mo): never economical for individual use. Ruled out.

**Recommendation**: start GLM Coding Plan **Lite ($12.60 promo)** to validate everything end-to-end; upgrade to Pro/Max based on observed quota burn. Keep DeepSeek prepaid as overflow hedge later.

## Critique highlights (what's still unproven until a key exists)

- No end-to-end run against the real Z.ai endpoint yet — top breakage class is thinking-block/tool-call 400s (CCR #1378 style); positive signal: Z.ai's own Terminal-Bench run used the Claude Code harness.
- Prompt-caching behavior on the coding plan endpoint unknown (10× cost swing on per-token paths).
- Quota accounting for headless/subagent traffic unknown → measure with ~20 invocations against the dashboard.
- OpenRouter's Anthropic-compatible endpoint is guaranteed only for Anthropic models — GLM fallback there unverified; direct DeepInfra/Novita/Fireworks Anthropic endpoints are the researched fallbacks.
- Browser-use with GLM tool-calling: zero evidence either way — must be tested (it's part of the mission goal).

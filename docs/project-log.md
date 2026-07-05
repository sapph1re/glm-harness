# Project log

Origin: a mission to make access to frontier-grade intelligence more reliable and
versatile by enabling Claude-Code-grade agentic workflows (tools, subagents, browser
use, headless orchestration) on open-source models.

**Success criteria** (either suffices; both landed):

- **A — GLM subagents from Claude Code**: a running Claude Code session can spawn a
  subagent whose LLM is GLM-5.2, give it full tools, communicate with it, collect results.
- **B — Independent GLM-native harness**: a standalone Claude-Code-like harness with
  GLM-5.2 as the driving model.

**Constraints**: development machine (16 GB MacBook) must not run models locally —
inference via API providers, whichever is most economical (research: `../research/`).

## Timeline

- **2026-07-04**: project started. Core mechanism validated against a local mock
  Anthropic server before any provider spend: full tool loop, multi-turn resume, JSON
  envelopes. Deep research (5 web agents + critique): GLM-5.2 landscape, provider
  matrix, harness survey, economics. Z.ai coding plan chosen (Lite tier).
- **2026-07-05 (night)**: key acquired; both success criteria validated live — smoke
  battery 6/6, real coding task independently verified (7/7 tests), WebSearch, browser
  use via Playwright MCP, OpenCode as criterion-B alternative. Global rollout on the
  dev machine (PATH symlinks, Claude Code skills). Usage: the whole validation night ≈
  3% of one Lite weekly quota (~2.9M tokens).
- **2026-07-05 (later)**: fire test — 5 parallel GLM-5.2 reviewer agents reviewed this
  very harness (shell, security, docs-drift, protocol, usability lenses). Found a real
  high-severity bash-3.2 bug (and verified it by executing a repro), genuine doc drift,
  and usability traps; all high-severity findings confirmed and fixed. Discovered the
  Lite-tier ~3-concurrent-agent ceiling. Review workflow packaged as the `glm-review`
  skill.
- **2026-07-05 (release prep)**: pre-publication sweep (secrets/PII over full git
  history, fresh-clone quickstart walkthrough, outsider critique) → fixes → published.

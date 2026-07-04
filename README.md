# glm-harness

Mission: reliable, versatile access to frontier open-source models (GLM 5.x) with Claude-Code-grade agentic workflows — tools, subagents, browser use, headless orchestration.

## Success criteria

- **A — GLM subagents from Claude Code**: a running Claude Code session can spawn a subagent whose LLM is GLM 5.x, give it full tools, communicate with it, and collect results.
- **B — Independent GLM-native harness**: a standalone Claude-Code-like harness where GLM 5.x is the driving model (reusing/retargeting Claude Code itself or an open-source harness like OpenCode).

Either suffices; both are being pursued until one proves out end-to-end.

## Constraints

- This machine (16 GB RAM MacBook) must NOT run models locally — inference via API providers (Z.ai, OpenRouter, DeepInfra, …) or a rented server, whichever is more economical.
- Final deliverables must be globally available to any Claude Code session (global skills / `~/.local/bin` wrappers / global CLAUDE.md pointers), not confined to this directory. This directory holds the working artifacts.

## Layout

- `docs/` — architecture and design docs (source of truth)
- `research/` — research findings (provider landscape, harness survey, economics)
- `bin/` — wrapper scripts / launchers
- `mock/` — mock Anthropic API server for plumbing validation without a provider key

## Status

- 2026-07-04: project started. Research workflow running; mock-endpoint validation of `ANTHROPIC_BASE_URL` retargeting in progress.

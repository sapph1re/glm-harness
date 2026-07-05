# glm-harness

Run the full **Claude Code** agent harness on **GLM-5.2** — Z.ai's open-weights frontier model.

Claude Code can be retargeted at any endpoint speaking the Anthropic Messages wire format
(via `ANTHROPIC_BASE_URL` + friends). Z.ai ships exactly such an endpoint for GLM-5.2.
This repo wires it all up, giving you Claude Code's complete tool set — file ops, bash,
subagents, MCP, browser use — with an open model driving it:

- **`glm-agent "task"`** — headless GLM agent, full tools. `--output-format json` returns
  `result`, `session_id`, `usage` for programmatic orchestration; `--resume <session_id>`
  continues a session; `--json-schema` gives structured output.
- **`claude-glm`** — the full interactive Claude Code TUI running on GLM-5.2.
- **`glm-smoke`** — 6-test validation battery (tool loop, resume, caching, subagents, …).
- **`skills/`** — two Claude Code skills that teach an (Anthropic-powered) Claude Code
  session to spawn GLM subagents and run multi-perspective GLM review panels.

```console
$ glm-agent --output-format json "Create hello.txt containing 'hi', read it back"
{"result":"Done — hello.txt contains: hi","session_id":"9f2c…","usage":{…},…}
```

> ⚠️ `glm-agent` bypasses permission prompts by default and is **not a sandbox** — the
> agent runs with your user's full privileges, like any locally-run autonomous agent.
> Set `GLM_AGENT_SAFE=1` to keep permission prompts.

## Quickstart

Prereqs: the Claude Code CLI (`claude`, v2.1.x+) on PATH; Python 3; a [Z.ai](https://z.ai/subscribe)
account with a GLM Coding Plan (Lite is enough) or API credit — create an API key at
z.ai → API Keys. The block below is safe to re-run (it won't clobber an existing config).

```sh
git clone https://github.com/sapph1re/glm-harness && cd glm-harness
mkdir -p ~/.config/glm-harness/profiles ~/.local/bin
[ -f ~/.config/glm-harness/env ] || cp config/env.example ~/.config/glm-harness/env
cp config/profiles/*.env ~/.config/glm-harness/profiles/
chmod 600 ~/.config/glm-harness/env ~/.config/glm-harness/profiles/*
ln -sf "$PWD/bin/glm-agent" "$PWD/bin/claude-glm" "$PWD/bin/glm-smoke" ~/.local/bin/
```

Paste your Z.ai key into `~/.config/glm-harness/env`, and make sure `~/.local/bin` is on
your PATH (`export PATH="$HOME/.local/bin:$PATH"` in your shell rc if it isn't — or just
call the tools as `bin/glm-agent` from the repo).

Verify — first without a key (local mock endpoint), then live:

```sh
python3 mock/mock_anthropic.py 8399 &
GLM_PROFILE=mock glm-smoke          # plumbing only; cache/subagent tests WARN — expected
kill %1
glm-smoke                           # live battery (~8 quota invocations)
```

Optional — teach your Claude Code sessions to drive GLM agents:

```sh
mkdir -p ~/.claude/skills && cp -r skills/glm-agent skills/glm-review ~/.claude/skills/
```

Fully-open-source alternative harness on the same plan: [OpenCode](https://opencode.ai) —
`opencode run -m zai-coding-plan/glm-5.2 "task"`.

## Validated capabilities (2026-07-05, GLM-5.2 on Z.ai coding plan)

Full agentic tool loop · Task-tool subagents (GLM spawning sub-subagents) · multi-turn
resume · prompt caching (real `cache_read` tokens) · structured output · WebSearch
(Z.ai server-side substitute) · browser use via Playwright MCP. Not available on
third-party endpoints: WebFetch (agents use `curl` or an MCP reader instead).
Full validation matrix and protocol notes: [docs/architecture.md](docs/architecture.md).

## Ops notes

- **Quota** (coding plan): 5-hour + weekly windows. GLM-5.2 burns 3× quota during peak
  (14:00–18:00 UTC+8 = 06:00–10:00 UTC). On the Lite tier keep **≤3 concurrent agents** —
  more triggers spurious "Prompt is too long" errors.
- **Compatibility**: Anthropic doesn't officially support non-Claude models behind Claude
  Code; a CLI update may break retargeting. After updates run `glm-smoke`; the mock
  profile (`GLM_PROFILE=mock`) isolates plumbing from provider issues.
- Alternate providers (same wire pattern): `config/profiles/` ships DeepSeek and Kimi
  templates (documented, untested) — select with `GLM_PROFILE=<name>`.

## Layout

- `bin/` — `glm-agent`, `claude-glm`, `glm-smoke`
- `config/` — provider env profiles (`env.example` → `~/.config/glm-harness/env`;
  `profiles/*.env` for `GLM_PROFILE=<name>`)
- `skills/` — Claude Code skills (GLM subagents, GLM review panels)
- `mock/` — mock Anthropic API server (validate plumbing with zero API spend;
  scripted tool-use + error injection)
- `docs/` — [architecture & validation](docs/architecture.md), [project log](docs/project-log.md)
- `research/` — provider landscape, harness survey, economics (July 2026, with sources)

## License

MIT

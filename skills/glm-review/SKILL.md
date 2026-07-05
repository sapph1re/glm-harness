---
name: glm-review
description: Multi-perspective code review by parallel GLM-5.2 reviewer agents (independent open-model perspective with full tool access — they read code, run reproes, grep git history). Use when the user asks for a GLM review, external/multi-model review, review panel, or an independent second-opinion review of a diff, repo, or files. Findings are hypotheses — verify each against the code before reporting or applying.
---

# GLM review panel

Orchestrate 2–5 GLM-5.2 reviewer agents (via `glm-agent`, see the glm-agent skill), each with a distinct lens, then **verify every finding yourself before accepting it**. Validated pattern: GLM reviewers find real bugs (they execute reproes, not just pattern-match), but individual findings can still be plausible-and-wrong or conflict with design intent — the verify gate is what makes the panel trustworthy.

## 1. Scope

Determine the review target: uncommitted diff (`git status && git diff`), a branch diff, named files/dirs, or the whole repo (only if small). Record the repo root: `REPO=$(git rev-parse --show-toplevel)`.

## 2. Pick lenses (2–5, only those with surface in the change)

correctness/logic · security & secret-hygiene (give it git-history access) · docs-vs-code drift · tests & coverage gaps · shell/portability (macOS bash 3.2!) · API/protocol fidelity · fresh-eyes usability (docs/skills/configs). Skip lenses with nothing to review.

## 3. Spawn reviewers

**Max 3 concurrent per key** (Lite tier chokes above that with spurious "Prompt is too long" — that error right after spawn means concurrency, not prompt size). Run waves if you have more lenses. Template per reviewer (note: `cd` must be in the SAME Bash command — tool calls don't share cwd reliably; verify child cwd with `lsof -a -p <pid> -d cwd` if in doubt):

```sh
OUT=$(mktemp -d /tmp/glm-review.XXXXXX)   # once, before the wave
SCHEMA='{"type":"object","required":["findings","overall"],"properties":{"overall":{"type":"string"},"findings":{"type":"array","maxItems":8,"items":{"type":"object","required":["file","severity","issue","fix"],"properties":{"file":{"type":"string"},"line":{"type":"integer"},"severity":{"type":"string","enum":["high","medium","low"]},"issue":{"type":"string"},"fix":{"type":"string"}}}}}}'
cd "$REPO" && glm-agent --output-format json --json-schema "$SCHEMA" \
  "You are a <LENS> reviewer. Review <TARGET — name exact files or 'the diff of ...'> (cwd is the repo root). Hunt for: <lens-specific list>. Read the files fully before judging; TEST anything cheap to test (repros, bash -n, actually running commands docs claim work). Up to 8 findings, most severe first, cite file:line, concrete fixes." \
  > "$OUT/<lens>.json" 2>&1
```

Run each via Bash `run_in_background`; collect on task notifications. Keep prompts under ~2k chars.

## 4. Verify (the hard rule)

For each finding: read the cited code yourself; run the repro if cheap. Verdict each as **confirmed** (then fix if the user asked for fixes), **rejected** (say why — design intent, factually wrong, stale), or **uncertain** (say what would settle it). Never apply an unverified finding; never present reviewer output as your own conclusion.

## 5. Report

Confirmed findings ranked by severity with fixes applied/proposed; rejected findings with one-line reasons; reviewer stats (turns/duration) if notable. For high-stakes changes, also run `/codex-review` and adjudicate the two external panels.

## Failure handling

- "Prompt is too long" instantly after spawn → concurrency: drop to ≤3, rerun serially.
- "Server error mid-response" → transient provider fault: retry that reviewer once.
- rate limit / quota / 429 → 5h or weekly window: retry off-peak (peak = 13:00–17:00 Bangkok = 06:00–10:00 UTC) or switch profile (see glm-agent skill).

## Cost

One 5-lens panel ≈ 2% of Lite-tier weekly quota (≈ $0.07 of subscription value; ≈ $1–1.5 at pay-per-token API prices). Effectively free — don't ration it; do skip trivial diffs where verification overhead exceeds value.

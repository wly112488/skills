---
name: swarm
description: "Fan out N parallel workers, drain them, and return one report. Use for /swarm, 'swarm this', parallel coverage, races, gauntlets, and exploration, and when a data set is too big for one pass, such as hundreds of rows, accounts or items to research, match, classify or enrich in batches."
disable-model-invocation: true
---

# Swarm

## Start

Open a todolist with one entry per phase before launching anything.

1. Frame
2. Fan out
3. Aggregate
4. Report

## Phase A: Frame

1. State the done predicate and the artifact or report the swarm must return.
2. Choose the shape. Partition into slices, race N workers on identical briefs, or mix both. For a race or mixed shape, declare `first pass`, `rank all`, or `best-of` before spawning.
3. Pick the worker model from the `swarm workers` line in `~/.config/pstack/models.md`. Resolve and apply it per [harnesses.md](../poteto-mode/references/harnesses.md) (Models), which holds the default and covers `auto`, `inherit-parent`, and a rejected model. For a model race, name each arm's model up front. Pick each subagent's reasoning level for the job, per the Subagents section of the **poteto-mode** skill.
4. Give each worker a distinct acceptance lane and its own writable output when it writes. Name the frozen candidate and valid existing evidence. For local AOCI work, verify the worker's checkout and delegate evidence, not index maintenance, per [AOCI in Codex](../poteto-mode/references/harnesses.md#aoci-in-codex). When workers verify or measure commits, each brief names the exact SHAs. A measurement brief also names the method (sample count, what one sample is, order). The worker records both in its result.
   When the task requires visual review, name the reference and the visual criteria in the brief. When visual and functional acceptance are both in scope, have the same verifier report separate verdicts and evidence for each on the frozen candidate.

## Phase B: Fan out

Spawn all N workers in one message as general-purpose remote cloud workers in the background, per [harnesses.md](../poteto-mode/references/harnesses.md) (Cloud and isolated work), with the step 3 model. Use a local background worker, on its own worktree when it writes, only when the worker needs access to something on the user's computer.

When a worker must start from a non-default pushed branch, give it that base. A Codex cloud task takes `--branch <base>`, a manual worktree takes `<base>` in `git worktree add`, and any other worker's brief starts by checking out `origin/<base>`.

Every brief stands alone. Include the goal, scope, exact slice or race arm, how to verify, and what to report. For an independent review or fix recheck, use [Independent review context](../poteto-mode/references/harnesses.md#independent-review-context). Reports use `PASS`, `ISSUES`, or `BLOCKED` with evidence. A worker that can prove a defect reports `ISSUES` and lists every issue it can prove, not only the first.

If a worker drops out, proceed with N-1 and note it.

## Phase C: Aggregate

Read the terminal results. Drop a result that does not record the SHAs and method its brief names, and respawn that worker once. After a second miss, record a gap. A gap does not count as a pass. For coverage, every required slice needs a result. For a race, apply the selection rule declared up front. Use first pass, rank all, or best-of. Do not paste raw worker dumps.

## Phase D: Report

Return one consolidated in-chat report with a result table, issue one-liners, gaps or dropouts, and the race rule when used.

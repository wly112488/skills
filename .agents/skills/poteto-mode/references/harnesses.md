# Harnesses

pstack runs in Claude Code and in Codex. This file maps every harness-specific term the skills use to the tool or path that does that job in each harness. A skill that names a role, a subagent type, a store, or a transcript path resolves it here.

Tell the harnesses apart by your tools. Claude Code has `Agent`, `Skill`, and `TodoWrite`. Codex has `spawn_agent`, `wait_agent`, and `update_plan`.

## Subagents

A "spawn" or "Task call" in any skill means the harness's subagent tool.

| Need | Claude Code | Codex |
|---|---|---|
| Spawn | `Agent` tool | `spawn_agent`, then `wait_agent` to collect. `interrupt_agent` stops one. Use `close_agent` when done if the tool exists. |
| General-purpose agent | `subagent_type: "general-purpose"` | omit `agent_type` (built-in `default`) |
| pstack delegate | `subagent_type: "pstack:poteto-agent"` | `agent_type: "poteto-agent"` |
| Comment cleanup agent | `subagent_type: "pstack:comment-sicko"` | `agent_type: "comment-sicko"` |
| Read-only agent that locates code or gathers facts | `subagent_type: "Explore"` (no edit tools, but keeps `Bash`) | `agent_type: "explorer"`, and put "Do not edit files." in the prompt |
| Read-only agent that reviews, judges, explains, or needs MCP | `general-purpose`, and put "Do not edit files." in the prompt | omit `agent_type` (built-in `default`), and put "Do not edit files." in the prompt |
| Background | `run_in_background: true`, then wait for the agent's notification. In a T3 Code session, T3's own rule governs instead: a native `Agent` runs with `run_in_background: false`, and a background agent goes through `delegate_task`. | always asynchronous; collect with `wait_agent` |
| Fresh context | default for a new `Agent` call | `fork_turns: "none"` |
| Resume an agent | `SendMessage` to its id | `followup_task` to its id |

The Codex custom agents (`poteto-agent`, `comment-sicko`) are installed into `~/.codex/agents/` from this plugin's `agents/codex/` folder, by `/setup-pstack` or, where a tool such as a dotfiles repository manages the Codex home, by that tool's install. An `unknown agent_type` response means the current host did not recognize that role. Check the definition and the roles the host has actually loaded before diagnosing installation. If the user named the role, report the original error and affected step before any fallback allowed by the task. Where fallback is allowed for a pstack role, spawn without `agent_type` and identify the actual role used. Start the message with the matching instruction: for `poteto-agent`, "Read the pstack plugin's `agents/poteto-agent.md` and follow it"; for `comment-sicko`, "Read the pstack plugin's `agents/comment-sicko.md` and follow it".

No read-only row is enforced, so the "Do not edit files." line in the prompt is what keeps the agent read-only. Codex's built-in `explorer` differs from `default` only in the description its parent sees. A spawned agent runs in its parent's sandbox, and Codex drops sandbox settings from an agent file, per `codex-rs/core/src/agent/role.rs` and its tests at Codex 0.169.0-alpha.6. On 14 November 2026 an `explorer` child and a `default` child received the same system prompt, developer messages and tools in their saved session files. That day a test agent whose file set `sandbox_mode = "read-only"` wrote a file under a `workspace-write` parent, and the same agent under a `read-only` parent got `Read-only file system`. When read-only work must not be able to write, such as a review of a tree that tests will run on, run it as its own `codex exec -s read-only` process, launched as Cross-harness seats describes. Otherwise check `git status` after the agent finishes.

A skill parameter named `readonly: true` means a read-only row. Pick the row by what the agent does. `readonly: false` or "agent mode" means the general-purpose row, which keeps MCP access. Neither harness has a `readonly` parameter. Never pass one.

Ask a Claude Code subagent for its report as its final message, and save the file yourself, because Claude Code can refuse a subagent's write of a report file. A T3 or cross-harness delegate can write its own.

Use the active host's delegation rules and limits. A T3 child's brief must explicitly authorize nested work.

Both harnesses cap concurrent agents. Claude Code allows 20 background agents by default. Codex caps the open agent threads in a session and refuses the next spawn with `agent thread limit reached`. Run a larger fan-out in waves, spawning the next agent as an earlier one finishes.

### Independent review context

Start the first independent review of a deliverable with a fresh reviewer context. In Codex use `spawn_agent` with `fork_turns: "none"` or a fresh CLI run. Keep the project's required role and the existing dispatch route. For a fix recheck, resume the same reviewer when its history concerns that deliverable and send the new candidate and changed evidence.

Use the normal Worker kickoff and name the exact candidate, checkout, review scope, relevant contract and source locations, and acceptance criteria. Pass pointers to evidence the reviewer can inspect directly. Leave coordinator playbooks, unrelated review history and implementation verdicts out of the brief. The reviewer's own project rules apply, including the live AOCI contract when enabled for its checkout.

For agent handoffs, send the decision, candidate, Finding or check result, and a pointer to primary evidence. Keep raw logs and full reports on demand. Use the existing task trail for any decision-changing Finding and its recheck; record each once with the reviewed candidate. A Codex rollout notification may contain only a header. Confirm that the decisive text is present in the final response or task trail, and recover only the missing passage from the sender transcript or host when it is available. A header is evidence that a message arrived, not evidence of what it said.

## Models

A role is a named seat such as `bug-fix` or `interrogate reviewers`. Resolve each role to a model before you spawn.

### Configuration

`/setup-pstack` writes `~/.config/pstack/models.md`. Read it when a skill names a role. It has one section per harness, `## claude-code` and `## codex`, and one line per role, for example `bug-fix: opus@xhigh`. Use the section for the harness you run in. A missing file, section, or line means the default below. If the user's own rules forbid the model a role resolves to, run the role on a model they allow. Never skip the step over its model.

Each value is `<model>@<effort>` or a comma list of them for a panel role. The effort ladder is `max` > `xhigh` > `high` > `medium` > `low`.

- A plain model runs in this harness. In Claude Code it is an alias the `Agent` tool accepts (`opus`, `sonnet`, `haiku`, `fable`). Some Claude Code versions also accept full IDs such as `claude-opus-5-5`. Use one only when the tool lists it. In Codex it is a model slug such as `gpt-6.1-sol`.
- `inherit-parent` runs the role on the parent chat's model. `auto` means the same.
- `codex:<model>` (from Claude Code) or `claude:<model>` (from Codex) runs the seat in the other harness's CLI. This is how a panel gets a second vendor. See Cross-harness seats.

### Defaults

| Role | Claude Code | Codex | What it runs |
|---|---|---|---|
| `feature, refactoring` | `opus@xhigh` | `inherit-parent@xhigh` | The code-writing subagent of poteto-mode's Feature and Refactoring playbooks |
| `bug-fix` | `opus@xhigh` | `inherit-parent@xhigh` | The code-writing subagent of the Bug fix playbook |
| `perf-issue` | `opus@xhigh` | `inherit-parent@xhigh` | The subagent that implements a fix in the Perf issue playbook |
| `hillclimb` | `opus@xhigh` | `inherit-parent@xhigh` | One subagent per attempt in the Hillclimb loop, often several in parallel |
| `judgment and prose` | `opus@xhigh` | `inherit-parent@xhigh` | poteto-mode subagents that write prose or make a judgment call |
| `recall readers` | `haiku@medium` | `inherit-parent@medium` | `recall`'s parallel transcript readers, which search and summarize |
| `arena runners` | `fable@high, opus@high, codex:gpt-6.1-sol@high` | `inherit-parent@high, claude:fable@high, claude:opus@high` | One `arena` candidate per entry, all given the same task |
| `arena cross-judge pool` | `opus@high, codex:gpt-6.1-sol@high` | `inherit-parent@high, claude:opus@high` | `arena`'s one judge: the first entry from a vendor other than the parent's |
| `trail review` | `opus@high, codex:gpt-6.1-sol@high` | `inherit-parent@high, claude:opus@high` | `show-me-your-work`'s one trail reviewer: the first entry from a vendor other than the parent's |
| `swarm workers` | `opus@high` | `inherit-parent@high` | Every `swarm` worker, poteto-mode's verification lanes, and trivial mechanical edits |
| `interrogate reviewers` | `fable@high, opus@high, codex:gpt-6.1-sol@high` | `inherit-parent@high, claude:fable@high, claude:opus@high` | One `interrogate` adversary per entry, each trying to break the change |
| `fable escalation` | `fable@high` | `claude:fable@high` | A run on Fable outside a panel, as "Fable outside a panel" below allows |

A role with no row here is retired. `/setup-pstack` drops its line, and no skill reads it.

The code and judgment roles map to Opus in Claude Code. Panel roles mix families through the other harness's CLI, so "two models agree" still means two model families agree. Fable is its own family, and Fable and the other Claude models are one vendor, as the **arena** skill's Phases A and C say. A single judge comes from a vendor other than the parent's, so the cross-judge pool and trail review list no Fable entry, because Fable could judge only where the Opus entry also could.

**Fable outside a panel.** Outside the `arena runners` and `interrogate reviewers` panels, a role runs on Fable only when the user named Fable for this task, or when two Opus `xhigh` runs of the same brief failed its check. In Codex, read the second condition as two runs of the same brief on the role's own model. Say which. Difficulty alone never qualifies. The `fable escalation` line only sets the model and effort of a run that one of these two conditions already allows: in Claude Code an `Agent` call with `model: "fable"`, in Codex a `claude:fable@<effort>` cross-harness seat. A line in `models.md` that names Fable for any other role counts as the user naming it for that role.

A skill's own text may still describe a role by its old meaning ("the fast code model", "the strongest judgment model"), or by a Cursor default slug such as `claude-opus-5-5-xhigh-fast`. Those phrases name the role, and this table names the model.

### Applying a value

| Value | Claude Code | Codex |
|---|---|---|
| `<model>@<effort>` | `Agent` with `model: "<model>"` and `effort: "<effort>"` | `spawn_agent` with `model` and `reasoning_effort` when the tool exposes them. They appear only with `features.multi_agent_v2.expose_spawn_agent_model_overrides = true`. Otherwise the agent inherits the parent session's model and effort, or `[agents] default_subagent_model` and `default_subagent_reasoning_effort` when set in `config.toml`. Say so once. |
| `inherit-parent@<effort>` | omit `model`, pass `effort` | omit `model`. Pass `reasoning_effort` when the tool exposes it. |
| `codex:<model>@<effort>` | Cross-harness seat, below | not used |
| `claude:<model>@<effort>` | not used | Cross-harness seat, below |

If a tool rejects a model or effort, retry once with the default for that role and say so. If it rejects the default too, use `inherit-parent` and say so.

### Cross-harness seats

In T3 Code, take the seat's model and effort from its role in `models.md`, then follow the host's current delegation instructions and tool descriptions. They own provider discovery, routing, isolation, runtime modes, completion, and waits. A supervised or isolated child is not thereby read-only. Give a read-only brief and verify that its target did not change.

Outside T3 Code, a cross-harness seat is a headless run of the other CLI, launched from the shell as below. Write the full brief to a file first. The seat gets no chat context, so the brief carries everything, exactly like a fresh subagent.

From Claude Code, run Codex:

```bash
codex exec -m <model> -c model_reasoning_effort=<effort> -s <sandbox> -C <repo> --skip-git-repo-check --ephemeral -o <out.md> - < <brief.md>
```

From Codex, check the Claude seat first, as a command of its own:

```bash
node "<poteto-mode>/scripts/claude-seat-check.mjs" <model>
```

`<poteto-mode>` is the poteto-mode skill's installed directory, the folder that holds this `references/` folder. The check sends the seat's model one short prompt with tools, MCP servers and skills off (about 3k input tokens), and prints one line. Run it in the foreground once for each Claude model in the panel or second opinion, before dispatching any seat. Exit 1 means the seat cannot run, and the line gives the reason in the CLI's own words, for example `You've hit your weekly limit · resets 1pm (UTC)`. Then, before dispatching anything, put that line in your next message to the user, record it with the fallback wherever the run records its decisions, and follow the fallback in the last bullet below.

Only after exit 0, run Claude Code:

```bash
claude -p --model <model> --effort <effort> --permission-mode <mode> --output-format text < <brief.md> > <out.md>
```

- `codex exec` appends piped stdin to its prompt and waits for end of input. Give it the brief on stdin (`- < brief.md`), or pass the prompt as an argument with `< /dev/null`. From a script or server with an open stdin pipe it otherwise hangs.
- A read-only seat uses `-s read-only` (Codex) or `--permission-mode plan` (Claude Code). A read-only Codex seat can still run read-only commands. A plan-mode Claude seat cannot run commands at all, so put the evidence it needs (diffs, test output, logs) in its brief.
- A writing seat works in its own git worktree. Create it with `git worktree add`, then pass `-s workspace-write -C <worktree>` (Codex) or run `claude` from inside the worktree with `--permission-mode bypassPermissions`, because the worktree already keeps the seat's edits apart and `acceptEdits` refuses the seat's test commands.
- Launch panel seats in the background with the harness's background shell (Claude Code `Bash` with `run_in_background: true`; Codex a backgrounded command plus a `wait` loop), and read each `<out.md>` when it finishes.
- The CLI needs network access. In a sandboxed session, request the escalation the harness offers for that command.
- A seat that needs MCP gets the other CLI's servers, not yours. List them (`codex mcp list` or `claude mcp list`) and name the ones the seat should use in its brief.
- When a later step reads the seat's transcript (Eval), drop `--ephemeral` so Codex keeps the rollout. Its `session_meta` cwd is the `-C` directory. A `claude -p` run keeps its transcript by default.
- When the check exits 1, a Claude seat that did start fails the same way, or the `codex` CLI is missing or not signed in, run the seat in this harness on the strongest native model, say so, and mark the panel as single-vendor in the reply. Agreement between same-vendor seats is weaker evidence.

When the user names the model for a seat, a label such as `gpt-6-astra-max` is usually a model name plus an effort. Look the model up by its base name, pass the effort as a setting, and say how you read the label so the user can correct it. When that model or provider is unavailable, say so and do not switch to another one unasked.

### Checkpoint dispatch

For a local Codex CLI Worker with an existing candidate checkpoint, use this wrapper in the existing dispatch call.

```bash
python3 "<poteto-mode>/scripts/checkpoint-dispatch.py" run --checkout "$worktree" \
  --checkpoint "$checkpoint" -- -m "$model" -s workspace-write <"$brief" >"$events"
```

It accepts the existing candidate checkpoint text with an absolute Git root, a full HEAD, SHA-256 rows, and optional source anchors. It checks the actual checkout, uses matching paths and verified line numbers in the Worker prompt, and writes a `pstack.checkpoint.intake` event before starting Codex. Across linked worktrees it reads scoped status in the target and accepts only matching candidate bytes and anchors. Recorded test outcomes are outside this intake. Reuse, partial reuse, and fallback are visible in the same JSONL as the child tool calls. Use `--resume "$thread_id"` before `--` when resuming an existing CLI Worker.

For a skipped or disputed intake, run `python3 "<poteto-mode>/scripts/checkpoint-dispatch.py" audit "$events" --expected-checkpoint "$checkpoint"`. On a historical log, add `--brief "$original_brief"` to distinguish a checkpoint that was never sent. A structured intake event and subsequent Worker start verify dispatch order. They make no claim about whether a model reasoned from a specific anchor. Keep the regular route when there is no applicable checkpoint. A direct native spawn or a remote seat has no launcher receipt. If the task requires that route, report that its automatic intake is unavailable and pass the bounded source facts through the existing brief.

Run the local regression with `python3 -B "<poteto-mode>/scripts/checkpoint-dispatch.test.py"`.

### Speed

Cursor's `-fast` model variants, which its defaults use for every Opus role, have no per-subagent equivalent. Claude Code's fast mode (`/fast`) is a session setting, and Codex's spawn tool takes only a model and a reasoning effort. Run every subagent at standard speed on the role's model, and never change a session setting for one subagent. A `-fast` slug in a skill means the same model and effort at standard speed.

### Budget

`/setup-pstack` stores a `# budget:` line. `large` keeps each default's effort, `unlimited` raises it one step, `medium` lowers it one step, and `small` lowers it two, so the `xhigh` defaults land on `max`, `xhigh`, `high`, and `medium`. Its step 3(b) says which roles a preset changes. A model that cannot run at that effort uses its highest effort below it.

No default runs above `xhigh`. Cursor's `pstack-models.mdc` rule also caps every role at `xhigh` and has no `unlimited` budget. That cap belongs to Cursor's rule. In Claude Code and Codex, the value in `models.md` wins, `max` included, and `unlimited` stays a preset.

## Cloud and isolated work

A Cursor cloud agent is a worker in its own VM on its own branch. The equivalents follow.

| Need | Claude Code | Codex |
|---|---|---|
| Isolated writer on its own branch | `Agent` with `isolation: "worktree"` and `run_in_background: true` | `git worktree add -b <branch> <path> <base>`, then `spawn_agent` told to work only in `<path>` |
| Start from a non-default base branch | the brief's first step checks out `origin/<base>` (in a worktree agent) | `<base>` as the start point in `git worktree add`, or `--branch <base>` for `codex cloud exec` |
| Remote cloud worker | `Agent` with `isolation: "remote"` when the tool offers it and the account has a cloud environment. Where the only environments are Remote Control bridges, a remote agent runs on this same machine in the same directory, so it isolates nothing. Probe with `pwd` and `uname -n` first, and use the worktree row for any writer. | `codex cloud exec --env <env-id> --branch <base> "<brief>"`, then `codex cloud status`, `diff`, `apply`. Needs a configured Codex Cloud environment. Otherwise the worktree row. |
| Project worker (an agent that a Cursor Project's coordinator starts, often in the cloud) | the remote cloud worker row where it isolates, else the isolated writer row. In a T3 Code session, `delegate_task` with `isolation: "worktree"`. | the remote cloud worker row where configured, else the isolated writer row. In a T3 Code session, the same `delegate_task` route. |
| Liveness of running workers | the `ListAgents` tool for background agents, or `claude.ai/code` for remote sessions | `list_agents`, and `codex cloud list` for cloud tasks |
| A cloud agent's URL to resume from | a `claude.ai/code` session link | a Codex Cloud task id or link |

In a T3 Code session, give a writer its own checkout with `delegate_task` and `isolation: "worktree"`, which prepares a checkout from the parent commit. Commit first, because uncommitted edits stay out of it. A checkout made in the shell for a child breaks T3's rules. Read the evidence in the child's message before you accept its branch.

Local background agents end when the session ends. Cloud and remote work survives it. Plan resumes around that.

Parallel local workers share one machine where Cursor gave each its own VM. Give each worker that starts a server its own ports and browser profile directory.

### Local integration preflight

When delivery requires changing an existing local checkout, record its root and current HEAD and the known incoming commit in the existing checkpoint. Probe an eligible fast-forward without writing:

```bash
git -C "$destination" merge-base --is-ancestor "$destination_head" "$incoming" &&
  git -C "$destination" read-tree -n -m -u "$destination_head" "$incoming"
```

Use the known integration base at planning time and the fixed candidate before an authorized local fast-forward. Reuse a result only for the same inputs and unchanged destination state. If the probe fails, keep the checkout intact, record Git's reason and continue independent work in its isolated candidate. A divergent history needs an isolated merge candidate and its own verification.

A passing probe can miss ignored paths. For an authorized local fast-forward use `git merge --ff-only --no-overwrite-ignore "$incoming"` after rechecking the destination and fixed commit. Keep any conflicting files and report the candidate separately. Remote-only delivery does not need a local checkout probe.

## AOCI in Codex

Apply this when the checkout has AOCI initialization assets and is configured for AOCI. At kickoff and after a checkout or service change, compare its Git top level with the MCP `runtime_repository_root` using the project's identity check. When that check uses the v0.2.0-rc2 checkpoint response, read `assessment.cognition_receipt.runtime_repository_root`; it is nested under the assessment. Read only identity and readiness fields for this check, and do not fetch a full Overview to look up the root. A missing identity or different root cannot authorize using that server for the checkout. An inherited server rooted in another checkout provides no evidence for this candidate. In an unbound worktree use the candidate's actual files and tests. If that checkout needs its own AOCI, connect a session bound to it and follow its live Guide. An ordinary linked worktree needs neither copied runtime state nor a second server by default.

The coordinator uses its current, reliable Whole-Index for design and routing. Reuse stays in the same run, repository, index and service identity under the live contract. Once established, use Search or Get Entries for specific unknowns, then read the relevant source and tests. Apply the live Rules for new eligible runs, compaction, continuous Overview delivery, and attestation. A brief can cite paths, object identities, contracts and evidence. Whole-Index bodies, chunks and receipts stay in their owning run. Delta is for the same eligible Host Session under AOCI's probe, scope, and change limits. In Social, `code` and `all` deliver the same content.

When calling Overview through a generic tool wrapper, retain the raw reply in the current run before formatting it, then forward each required body intact. Read the cursor from the chunk's JSON receipt line. The following body and the final attestation reply can be plain text. Recover a formatting failure from the retained reply before considering another MCP call. Follow the live Rules for a missing or truncated chunk and a submitted attestation.

Appoint one writer for each official index. Owners and Verifiers work on the candidate and return its identity, changed paths, results and pointers. Local commits and PR checks may proceed while the index is pending. At stable integration, the named writer reconciles managed changes through Maintain, complete candidate Apply, Verify and Check using the live Guide. Any later managed input change invalidates that result. Keep formal index and runtime state out of prose cleanup, broad staging, and parallel owner patches. When index cost itself is the issue, use the available `cognition_optimization` intent and Managed Scope through the live Guide. Scope changes need their own justification and actual authority.

For measured work use the existing [benchmark checklist](../../benchmark-checklist/SKILL.md) and task trail. Record role, thread IDs, candidate, model and effort, check and tool counts, and elapsed interval. Deduplicate distinct `TokenUsageRecord.response_id` values when present. Treat `last_token_usage` as an increment and `total_token_usage` as a cumulative snapshot. If the host exposes no response ID, report thread or turn aggregates from observed counter boundaries, without assuming response completeness. Count one live or rollout observation of an event. At acceptance, project outstanding facts and usage once from the current candidate, verdicts, and existing trail. Use that bounded result for the final report. Reopen an original only for a missing or conflicting fact. Mark missing fields or children unknown. Keep AOCI delivery estimates separate from model usage. Per-tool model cost is an inference.

## The agent store

Some playbooks keep durable state in "the agent store". Use `${PSTACK_STORE:-$HOME/.pstack}/<project-slug>/`, where `<project-slug>` is the repository directory name. Create it on first use. Both harnesses can read it, and it survives session restarts. Remote and cloud workers cannot read it, so their briefs inline what they need or point at repo paths.

## Transcripts

| Harness | Location | Shape |
|---|---|---|
| Claude Code | `~/.claude/projects/<slug>/<session-id>.jsonl`, where `<slug>` is the working directory with every character that is not a letter or digit replaced by `-` (`/Users/me/app` becomes `-Users-me-app`). Subagent transcripts sit in `<session-id>/subagents/`. | One JSON record per line. Chat turns have `type` `user` or `assistant`. The text is in `message.content`, a string or a list of blocks whose `type` is `text`. Other `type` values are metadata. |
| Codex | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` | Line 1 is `session_meta`. Its `payload.cwd` is the workspace. Current rollouts carry chat turns as `event_msg` records whose `payload.type` is `item_completed`, with `payload.item.type` `UserMessage` or `AgentMessage` and text in `payload.item.content[].text`. An `AgentMessage` also has a `phase`, `commentary` or `final_answer`. Older rollouts use `event_msg` records whose `payload.type` is `user_message` or `agent_message`, with text in `payload.message`. `response_item` records whose `payload.role` is `user` mostly hold injected context such as AGENTS.md, not what the user typed. |

Identify the current thread from the host's thread or session ID (for example, Codex's `CODEX_THREAD_ID` when present) or the existing task trail. Use the recorded role IDs or spawn metadata to resolve other participants. Match the transcript's ID, workspace, and relevant turn or time range before opening excerpts. Main and child threads can share a workspace, so modification time can narrow a search but cannot select a thread by itself. Stay within the authorized workspace and task.

Some hosts archive idle transcripts and delete the plaintext, so a dated folder that is missing does not mean the session never existed. Search through the host's archive tool or skill before you report a transcript as unavailable. Where the `agent-logs` skill is installed, use it for any session idle for more than a day, which it says the host has archived and `recall`'s plaintext search misses.

## Skills

| Need | Claude Code | Codex |
|---|---|---|
| Install the plugin | `/plugin install pstack@<marketplace>` | `codex plugin add pstack@<marketplace>` |
| Installed plugin files | `~/.claude/plugins/cache/<marketplace>/pstack/<version>/` | `~/.codex/plugins/cache/<marketplace>/pstack/<version>/` |
| Invoke a pstack skill | `/name`, or `/pstack:name` when another plugin has the same name (for example `tdd`, `teach`) | `$name` |
| Load a skill from inside another | `Read` its `SKILL.md` and follow it. The `Skill` tool refuses explicit-only skills. | open the skill's `SKILL.md` and follow it |
| Project skill location | `.claude/skills/<name>/` | `.agents/skills/<name>/` |
| User skill location | `~/.claude/skills/<name>/` | `~/.agents/skills/<name>/`, or `~/.codex/skills/<name>/` |
| Explicit-only skill | frontmatter `disable-model-invocation: true` | `agents/openai.yaml` with `policy: allow_implicit_invocation: false` |
| Author or edit a skill | the available `skill-creator` in the current catalog, with the authoring route below | the authoring route below |
| A path a skill names (`scripts/...`, `playbooks/...`, `references/...`) | relative to that skill's installed directory, printed as its base directory when the skill loads | relative to that skill's installed directory, the folder of the `SKILL.md` path in the skills list |

To make one project skill serve both harnesses, write it to `.agents/skills/<name>/` and symlink `.claude/skills/<name>` to `../../.agents/skills/<name>`. Do the same for user skills between `~/.agents/skills/` and `~/.claude/skills/`.

### Skill authoring and description tuning

Use the current skill catalog to locate authoring material. Claude Code uses its available `skill-creator`. Codex uses `writing-for-agents` and its `SKILL-MECHANICS.md`. Keep disabled skills disabled. Edit the reviewed source and follow the project's release workflow before installing it.

For a behavioral change, use the authoring skill's draft, test, and iterate procedure, or the [Eval playbook](../playbooks/eval.md) when that procedure is unavailable. For a description tune, retain should-trigger and should-not-trigger queries, the missed incident among them. Compare the old and new descriptions through the actual harness, inspect invocation in the transcripts, then revise and rerun affected cases. Use the creator's description-optimization loop when available. A frontmatter check alone does not test triggering. Subjective prose follows the caller's user-review procedure.

## Standing instructions and modes

| Need | Claude Code | Codex |
|---|---|---|
| Always-on rule | `CLAUDE.md` (project or `~/.claude/CLAUDE.md`) | `AGENTS.md` (project or `~/.codex/AGENTS.md`) |
| Keep `/poteto-mode` on across turns | add the line `New task? Playbook match or rigor needed -> apply /poteto-mode. Casual turn or user opts out -> don't.` to `CLAUDE.md` | add the same line, with `$poteto-mode`, to `AGENTS.md` |

Neither harness has Cursor's sticky custom modes. The standing-instruction line is the equivalent. Remove the line to turn the mode off.

## Tools

For deferred tools in Codex, reuse names already confirmed in the current run. If discovery is needed, filter to the capability and return tool names first (for example, map matching `ALL_TOOLS` entries to `name`). Show the schema for the selected tool only when its arguments are still unknown. Keep tool catalogs and completed-phase raw output in the existing evidence trail, and return only the field or excerpt needed for the next decision.

| Cursor term | Claude Code | Codex |
|---|---|---|
| `AskQuestion`, or "a tool that shows a person a question" | `AskUserQuestion`. A headless `claude -p` run has none, so decide per the Autonomy rules and report the call. | `request_user_input`. If it is unavailable, decide per the Autonomy rules and report the call; ask in chat and end the turn only for a decision those rules leave to the user. |
| todolist | `TaskCreate` and `TaskUpdate`, which `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` in the settings `env` turns on, or `TodoWrite` where a build has it. Otherwise a Markdown checklist (`- [ ]`, `- [x]`, `skip: <reason>`) at the top of each progress reply, mirrored to `todo.md` in the agent store for long runs. | `update_plan` when enabled (`[tools.update_plan] enabled = false` turns it off). Otherwise the same Markdown checklist. |
| `/loop` (self-paced) | `/loop <prompt>` with no interval | no command. Keep working in the turn. Wait between checks with one blocking call that has a time limit, not a `sleep` followed by a status read. Use `wait_agent` for agents. For anything else, start a shell loop with `exec_command` that exits when the condition holds or its own deadline passes, such as `for i in $(seq 60); do test -e done.flag && break; sleep 5; done; test -e done.flag`, whose exit status says which happened. Collect it with `write_stdin` with empty input and a `yield_time_ms` of 300000, the most it allows, which still returns as soon as the command exits. If it returns while the command still runs, the poll ended before the loop did, so poll again. In code mode, put `// @exec: {"yield_time_ms": 300000}` on the first line of the `exec` cell that waits, with a yield at least as long as the whole wait. Without that line, the cell returns after about 30 s. In the Codex app, a heartbeat automation on the thread repeats the prompt. |
| `/loop <interval>` | `/loop 1h <prompt>` | a heartbeat automation on the thread at that interval, or the blocking wait above |
| Restart of a loop | a `/loop` ends with its session. Re-arm it after a restart. | a shell loop or wait ends with its turn. Re-arm it after a restart. |
| Wait inside a T3 Code session | Follow the current T3 instructions and the relevant wait tool's description. The standalone loops above do not apply. | the same |
| Wait on a pull request's checks and reviews | In T3 Code, the parent's persistent host watch, with one-shot readiness reads under the Babysit playbook. Outside T3 Code, the Babysit watcher under `/loop`. | In T3 Code, the same host route. Outside it, the blocking wait above. |
| Watch a process or log | the `Monitor` tool, or `Bash` with `run_in_background: true` | a backgrounded `exec_command`, then `write_stdin` with empty input and a long `yield_time_ms` on its session. For a log line, a shell loop with its own deadline that exits when the line appears. |
| List available MCPs | the `mcp__<server>__*` tools in your tool list, including deferred ones found with `ToolSearch`. `claude mcp list` from the shell. | the MCP tools in your tool list. `codex mcp list` from the shell. |
| Image generation | the `imagegen` skill when installed. Otherwise draw SVG or Mermaid and render it to a file. | `$imagegen` |
| `/visualize` | the `visualize` tools (`show_widget`) in the Claude desktop app. Otherwise draw SVG or Mermaid, or a chart following the `dataviz` skill, and render it to a file. | `$visualize` |
| Built-in PR tool | `gh pr create` | `gh pr create` |
| Restart | a new session, or context compaction | a new session, or context compaction |
| Plan mode | Plan Mode (Shift+Tab cycles to it) | Plan mode, from the composer's collaboration-mode switch |
| Question with several choices allowed | `AskUserQuestion` with `multiSelect: true`. It caps options per question, so split long lists across questions. | `request_user_input`, or a numbered list in chat |
| App state to reclaim disk from | `~/Library/Application Support/Claude` (`Cache`, `vm_bundles`) and old transcripts | `~/.codex/worktrees/` and old rollouts under `~/.codex/sessions/` |
| A T3 Code thread's checkout | under `~/.t3/worktrees/<repository>/`, one per thread. `t3_thread_list` and `t3_thread_read` give each thread's `worktreePath`. In the Worktree cleanup playbook, match each candidate path to its thread there, and keep it while that thread is not settled. | the same |

## Skills from other Cursor plugins

| Cursor skill | Claude Code | Codex |
|---|---|---|
| `create-skill` (built-in) | Skill authoring and description tuning, above | the same |
| `deslop` (`cursor-team-kit`) | `/deslop` from the installed `cursor-team-kit` plugin (`/cursor-team-kit:deslop` if another plugin uses the name). It is explicit-only, so from a playbook `Read` its `SKILL.md` and follow it, as the Skills table says. Not `/simplify`, which spawns its own reviewers. Without the plugin, a self-review of the diff for dead code, needless abstraction, and defensive noise. Spawn no subagent for either. | `$deslop` from the installed `cursor-team-kit` plugin. When it is explicit-only, open its `SKILL.md` and follow it. Without the plugin, the same self-review, with no subagent. |
| `control-ui` (`cursor-team-kit`) | `/control-ui` from the installed `cursor-team-kit` plugin. Its harness can drive the built-in browser pane, the Chrome DevTools MCP (CDP, also for Electron), or the `agent-browser` skill. | `$control-ui` from the installed `cursor-team-kit` plugin, driving the `playwright` or `agent-browser` skill, or computer use |
| `control-cli` (`cursor-team-kit`) | `/control-cli` from the installed `cursor-team-kit` plugin. Without it, `tmux`: `new-session -d`, `send-keys`, `capture-pane -p` | `$control-cli` from the installed `cursor-team-kit` plugin. Without it, the same `tmux` commands |
| Cursor's built-in babysit skill | none. pstack's Babysit playbook takes these requests. In a T3 Code session it waits through `watch_pull_request`, per Tools. | none. The same in a T3 Code session. |

## Automations and webhooks

A Cursor routine is an agent woken by a schedule or a webhook.

| Need | Claude Code | Codex |
|---|---|---|
| Scheduled agent | a routine (`/schedule`, or the `RemoteTrigger` tool) | a Codex app automation |
| Agent woken by an HTTP POST | a routine with an API trigger. The user adds it at claude.ai/code/routines (routine, Edit, Add another trigger, API) and generates its token there. | a local server that runs `codex exec "<prompt>"`, or `codex exec resume <session-id> "<prompt>"` to wake one thread |
| Skills inside a run | a routine loads only skills committed to the cloned repository's `.claude/skills/`. Installed plugins, and plugins a repository's `.claude/settings.json` turns on, do not load. Team and Enterprise orgs can enable plugins through server-managed settings. | an automation runs on this machine with the installed plugins |
| Wake payload | the fire returns HTTP 200 with the run's session id. The POST body `{"text": "..."}` arrives as a separate message after the routine prompt, in a `<routine-fire-payload>` block. The prompt must say to wait for that block. A run always ends with a visible reply, so a no-op replies with one short line. | the prompt argument the local server builds |

In a T3 Code session, T3's `schedule_task` is the scheduler in both harnesses. It runs a prompt at an interval, at a fixed time, once, or on a webhook, on this machine with the installed plugins and skills, in a new thread per run or bound to one thread. `list_scheduled_tasks` shows what exists. Use it in place of a routine or a Codex app automation.

Neither harness has Cursor's secret-request card. A host such as T3 Code may offer one, such as its `request_secret` tool, so use that where the session has it. Otherwise, when the user must supply a key, give them a command to run in their own terminal that writes it to a file with mode `600` (for example `read -rs KEY && printf %s "$KEY" > ~/.config/<app>/key && chmod 600 ~/.config/<app>/key`). Read the file from code. Never ask for the value in chat, and never print it.

---
name: plan-organization
description: Create, adopt, or advance repository plans with stable feature IDs, explicit prerequisites, and a generated index. Use when turning a roadmap into executable plans or changing tracked plan status or dependencies.
---

# Plan Organization

Use the project's Plan directory and template. In Social, start with `plan/README.md` in the current repository. Place plans the user designates for adoption in that directory and regenerate its index.

## Structure

- Split by responsibility and deliverable. A Plan groups related features. Split a large roadmap across responsibilities and keep related features together.
- Name files `P01-short-slug.md`. Match the filename prefix to YAML `id` and use `P01-F01` for feature IDs. Keep IDs when renaming or reordering. Check existing plans and Git history before issuing IDs. Never reuse a retired ID.
- Put `id`, `research`, and `features` in YAML frontmatter. Each feature has `id`, `name`, `status`, and `depends_on`. Research paths are repository-relative references and carry no execution dependency.
- Use the Markdown body for the Plan goal and sections headed by feature ID and name. Each section states the goal, requirements, deliverable, and completion criteria. Keep state and dependencies in YAML. When adopting an agreed plan, preserve its substantive text and limit changes to naming, headings, and metadata needed by the format.
- Add an edge only when a feature needs a specific predecessor's output. Use feature IDs even across Plans. Independent features can proceed in parallel. Remove an edge only when the output is no longer needed or an effective replacement exists. When cancelling a feature, remove its definition and resolve all inbound references.

## State

Every written Plan enters the execution queue. The index computes Plan `status` as `COMPLETE` when every listed feature is `COMPLETE`, and `INCOMPLETE` otherwise. Record decisions and prerequisites at feature level.

| Feature status | Transition |
| --- | --- |
| `PENDING_DECISION` | Move to `APPROVED` when the user confirms the design or to `DEFERRED` when they choose to postpone it. |
| `APPROVED` | Move to `BLOCKED` when a required predecessor is unfinished, `DEFERRED` when postponed, or `COMPLETE` after acceptance. |
| `BLOCKED` | Move to `APPROVED` once every required predecessor is `COMPLETE`. |
| `DEFERRED` | Move to `APPROVED` when reinstated and its dependencies are satisfied. |
| `COMPLETE` | Satisfies downstream dependencies. Use only when deliverables meet completion criteria and required checks pass for the delivered candidate. |

Keep an approved code feature `APPROVED` while repairing failed CI. For required CI, check that it passed on the delivered commit before marking `COMPLETE`. Leave an unresolved decision in `PENDING_DECISION` and ask the user the concrete question. Preserve any separate product, owner, and execution approvals.

## Create, update, advance

1. Read the current project contracts and applicable AOCI context before splitting work. Define the intended outcomes and actual prerequisites. Record any open decisions before returning the Plan.
2. After creating, renaming, removing, or changing a Plan, regenerate `index.json` with the project command. In Social use `npm run plan:index`. Resolve validation errors in the source. Include the generated index with Plan changes.
3. Read `runnable` from the current index and open the bodies relevant to the requested, authorized work. A runnable feature requires `APPROVED` and zero unmet dependencies. Plan-level edges are for navigation.
4. Once a feature meets completion criteria, mark it `COMPLETE` and regenerate. Inspect its `dependents`. Promote eligible `BLOCKED` features when all their dependencies are complete, regenerate again, and continue authorized runnable work.
5. Run the project's read-only index check before handing off. In Social use `npm run plan:index -- --check`. The generator reads YAML and computes the graph. Plans own work intent, AOCI describes actual code, and CI supplies verification evidence.

---
name: principle-guard-the-context-window
description: "Apply when context is filling up: large outputs, long files, repeated reads, fan-out planning. Keep decision evidence bounded across phases and delegate work that needs separate judgment."
disable-model-invocation: true
---

# Guard the Context Window

**Why:** Context overflow degrades reasoning quality, creates compression artifacts, and halts progress.

**Pattern:**
- **Bound what enters the thread.** Extract needed fields from structured outputs with existing tools. Send material for separate judgment to the owner or reviewer who needs it and count their work in the task's cost. Read their verdict and evidence once. Reread an excerpt when its inputs change or a decision needs it.
- **Hand renders to a helper.** Page renders and screenshots are bulk. Give them to a helper that reads them, tiled as the next bullet says, and returns what it found, because a thread that read them itself compacted again and again.
- **Tile many images into contact sheets.** To read many rendered pages or screenshots, combine them into a few grid images and open a single image at full size only where a judgement needs it.
- **Choose a context boundary at a stable phase.** Keep active contracts, unresolved findings and pending actions in view. For completed work, carry evidence pointers in the existing trail and use Session Pickup when taking over. Continue the current thread while its context is reliable and useful. Session Pickup restores task state from the existing trail; its cost depends on whether it runs in the same live context or a new one. At a stable boundary compare the remaining work in the current context with a fresh run: count cached and uncached input, output, tool work and all participating agents, plus the cost of rules, handoff, evidence revalidation and any required AOCI delivery and attestation. Do not choose a boundary from context size alone or treat a pickup as restoring an AOCI proof. If the costs are uncertain and the current context remains usable, continue. Offer a fresh thread at a stable boundary when it is justified. Start it only when the user asks.

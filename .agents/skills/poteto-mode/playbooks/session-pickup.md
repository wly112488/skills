### Session pickup

**You own the resume point. Read the prior trail, don't redo it.**

1. Locate the prior trail. Start with the existing handoff, decision log, or receipts. If a required fact is missing, use the affected branch, cloud task, or active workspace transcript ([harnesses.md](../references/harnesses.md#transcripts)). For a transcript, filter by known run, turn or time range and relevant event type before returning output. Open only the excerpts needed to resolve the missing fact. Use the same evidence pointers for the next phase.
2. Reconstruct operational state. The branch and worktree, what already landed (`git log`, `git diff` against the base), the open todos, the decisions made. Before you report uncommitted work, confirm it is content and not line endings, for example with `git diff --ignore-cr-at-eol --stat` on a Windows checkout read from WSL. The prior trail is authoritative input. Resist the bias to re-derive it.
   For an ongoing development preview, bind the debugger or Hot Reload to the editable task worktree. Hand off its existing run or reload command so the next session can keep updating the preview.
   Recheck AOCI identity when taking over a checkout. Recover the pending plan or receipt identity from the trail. Apply the live rules for a new run or compaction. A historical trail carries no Whole-Index content or proof.
3. Diff done vs pending. Compare what shipped against what was planned, name the resume point, do not re-run the prior repro or redo completed work. A "let me verify from scratch" pass means you're treating the trail as untrustworthy when it's authoritative.
4. Route the remaining work to the matching playbook and pick the verdict: continue the execution, ship a finished recommendation, ratify or override a prior conclusion, or postmortem a failed run. The pickup playbook ends here. The routed playbook owns the rest.
5. Match the inherited proof to the current candidate, inputs, and original goal. Run the missing real-artifact check when the evidence is absent, stale, or insufficient for acceptance.

**Reply:** where the prior agent stopped, what you inherited vs redid (ideally nothing redone), the resume point, and the outcome.

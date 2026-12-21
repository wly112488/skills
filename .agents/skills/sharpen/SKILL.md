---
name: sharpen
description: "Make a task deeper, not bigger, then rewrite the prompt. Use for /sharpen."
disable-model-invocation: true
---

I want a deeper version of this task, not a bigger one. Before rewriting it, do five things:

1. Say what a top professional in this field would do here that I'm not asking for, what they would stop doing, and who else must touch the work.
2. Name the rawest material they would start from instead of what has already been digested for me. A person who can still be asked counts. Before you cut a step, name everything else that step does.
3. Name the specific methods and tools they would use.
4. Say what, other than you or me, would show the result is right. Any agent you spawn counts as you, so name a person, a source, or a run beyond that, and call agents agents when you report them.
5. Look up what you can read, then ask me in one question for the people and logistics facts the plan rests on.

Then rewrite my prompt around the outcome and the evidence that would show it is complete. For tasks that require the agent to keep going, state what triggers action and what the agent must confirm before stopping with work unresolved. Specify a method only when the user requires it or when the outcome or its verification depends on it.

Mark any example or claim you did not check against raw material as "to check".

Have the rewritten prompt ask the agent to prototype any choice an experiment can settle and recommend an option based on what it observed. Leave product or preference choices that no experiment can settle for me to make.

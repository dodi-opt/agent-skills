---
name: plan-driven-implementation
description: Implement an approved plan task-by-task with verification and commits after each task, consuming tasks/todo.md and tasks/plan.md. Use whenever the user says "구현해줘", "implement the plan", "build it", "진행해", "Task N부터 계속", or asks to continue/resume implementation work — including resuming in a fresh session. If no plan exists yet for a multi-file change, run the codebase-planning skill first instead of improvising. This is stage 3 of the research → plan → implement workflow.
---

# Plan-Driven Implementation

Execute `tasks/todo.md` one task at a time: implement → verify with the project's real commands → mark done → commit → next. The discipline that matters here is that "done" means *proven* done — the verify step of each task actually ran and passed. "It should work" is not a completion state.

Stack-agnostic: all commands come from the plan's Toolchain section (which was extracted from the project's own configuration), never from assumptions about what projects "usually" use.

## Setup (every session)

1. Read `tasks/plan.md` — especially Toolchain, Code map, and Design decisions.
2. Read `tasks/todo.md` — find the first unchecked task whose dependencies are all done. That is the current task. This makes work resumable across sessions: a fresh session with these two files has everything it needs.
3. If the files don't exist or the plan doesn't cover what the user is asking for → stop and run the **codebase-planning** skill first (a one-file trivial fix is the exception).
4. Sanity-check the toolchain: run the test command once before changing anything. If the suite is already red, report it and agree with the user on how to proceed — don't silently build on a broken baseline.

## Per-task loop

For the current task:

1. **Re-read the task**: its acceptance criteria and verify command are the contract. If reality has diverged from the plan (files moved, an assumption was wrong), update `tasks/plan.md` / `todo.md` *first*, note the change, then proceed. The plan is a living document, but it must stay true.
2. **Write or update tests first when the task changes behavior.** A failing test that encodes the acceptance criteria, then code to make it pass, is the cheapest proof available. For tasks where tests are genuinely impractical (e.g., config plumbing), the manual check in Verify must be actually performed, not assumed.
3. **Implement the smallest change that satisfies the criteria**, following the conventions recorded in the plan's Code map. Resist scope creep: improvements outside the task go into `tasks/todo.md` as new entries, not into this change.
4. **Verify**: run the task's verify command(s) and confirm they pass. On failure, debug now — reproduce, localize to the smallest failing case, fix, and re-run — rather than moving on. If stuck after roughly three distinct fix attempts, stop, write down what was tried in the task entry, and ask the user rather than thrashing.
5. **Record**: check the task off in `tasks/todo.md` with a one-line note of anything future tasks should know (deviations, discovered constraints).
6. **Commit** (if the project uses git): one commit per task, message referencing the task, e.g. `feat: user can reset password (task 3)`. Small, atomic commits make every task a save point that can be reverted independently.

Then move to the next eligible task.

## Checkpoints

When the loop reaches a checkpoint entry in `tasks/todo.md`:

- Run the full test suite and build using the Toolchain commands, and perform the checkpoint's end-to-end check.
- Report status to the user: tasks completed, evidence (test/build output summary), deviations from plan, what's next.
- Wait for the user's go-ahead before continuing past a checkpoint that calls for human review — unless the user has explicitly authorized running through checkpoints autonomously.

## Completing the work

After the last task and final checkpoint:

- Full suite + build green, shown, not claimed.
- Summarize: what was built, plan deviations, follow-ups added to `tasks/todo.md`, anything left open.

## Common rationalizations

| Excuse | Reality |
|---|---|
| "I'll run all the tests at the end" | Then a failure could come from any of ten changes. Verify per task while the cause is one commit wide. |
| "The tests probably pass, the change was small" | Probably is not evidence. Run the command; it costs seconds. |
| "While I'm here I'll also refactor this" | That's a new task. Add it to todo.md; keep this change revertable and reviewable. |
| "The plan is outdated so I'll just wing it" | An outdated plan gets updated, not abandoned — otherwise the next session inherits fiction. |
| "I'll batch several tasks into one commit" | One task per commit is what makes rollback and review tractable. |

## Red flags

- A task marked done whose verify command was never actually executed this session.
- Diffs touching files no current task lists, with no plan update explaining why.
- Continuing to a new task while the previous task's tests are red.
- The same failing approach retried more than ~3 times without stepping back.
- Working from memory of the plan instead of the files (memory doesn't survive compaction; the files do).

## Verification

- [ ] Every completed task's verify command was run and passed (evidence in the conversation)
- [ ] `tasks/todo.md` reflects true current status, with notes on deviations
- [ ] One commit per task (where git is in use)
- [ ] Checkpoints executed, and human review requested where the plan calls for it
- [ ] Final full-suite/build results shown to the user

---
name: codebase-planning
description: Analyze the relevant code and produce an implementation plan (tasks/plan.md) plus an ordered task checklist (tasks/todo.md) before writing any code. Use whenever the user asks to "계획 세워줘", "plan this", "how should we implement", "분석하고 계획", or asks to implement any feature that touches more than one file — run this BEFORE implementing, even if the user only said "구현해줘/implement" for non-trivial work. Consumes tasks/research.md when present. This is stage 2 of the research → plan → implement workflow; its output feeds the plan-driven-implementation skill.
---

# Codebase Analysis and Planning

Turn a goal (or a research report) into a written, verifiable implementation plan. This stage is **read-only with respect to source code**: the only files created or modified are `tasks/plan.md` and `tasks/todo.md`. Writing code here defeats the purpose — the plan is what lets implementation run fast and safely later, and what lets a human veto a bad direction before it costs hours.

Stack-agnostic by design: never assume a language or framework. Everything the plan asserts about the project must come from files actually read in Step 1–2.

## Inputs

- `tasks/research.md` if it exists (read it first — its Recommendation and Constraints sections seed this plan).
- Otherwise, the user's request directly. If the request is ambiguous on a point that changes the architecture, ask before planning, not after.

## Process

### Step 1: Detect the project toolchain

Do this before anything else, and record the results in the plan — every task's verification step depends on it.

1. Identify the stack from manifest files (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle(.kts)`, `*.csproj`, `Gemfile`, `Makefile`, `CMakeLists.txt`, `mix.exs`, `pubspec.yaml`, ...).
2. Extract the project's real commands, in priority order:
   - explicit script/task definitions (npm scripts, Makefile targets, gradle tasks, poe/tox/just/cargo aliases...)
   - CI configuration (`.github/workflows/`, `.gitlab-ci.yml`, ...) — CI shows what the project actually runs to validate itself
   - README / CONTRIBUTING instructions
3. Record a **Toolchain** block: build command, test command (and how to run a subset), lint/format command, run command. If any of these genuinely doesn't exist, write "none — verification for this project is X" rather than inventing a command.

Never write `npm test` (or any command) into a plan for a project where you haven't confirmed it works or appears in the project's own configuration.

### Step 2: Map the relevant code

Read — don't skim — the parts of the codebase the change will touch:

- Locate the modules/files involved and the entry points into them.
- Identify the existing conventions: error handling style, naming, test layout, dependency injection patterns, how similar features are already structured. New code must look like it belongs.
- Map dependencies between the affected components (what calls what, what owns which data).
- Note risks and unknowns: fragile areas, missing tests around code you'll modify, concurrency, migrations, public interfaces others may depend on.

This map goes into the plan as its own section (see template). "I read it" without a written map is a red flag — the map is what survives context resets and session boundaries.

### Step 3: Design the approach

- State the key design decisions and *why* — including at least one alternative considered and rejected.
- Slice the work **vertically**: each task should deliver a thin, testable end-to-end increment, not a layer. Bad: "Task 1: all data models, Task 2: all logic, Task 3: all UI". Good: "Task 1: [smallest complete path through the feature], Task 2: [next path]".
- Order tasks bottom-up along the dependency graph, with high-risk/high-uncertainty tasks as early as possible (fail fast).
- Keep tasks small: a task that touches more than ~5 files, needs more than 3 acceptance-criteria bullets, or has "and" in its title should be split.

### Step 4: Write the two output files

Write both documents in the language the user is conversing in; keep commands, paths, and identifiers verbatim. Create `tasks/` if it doesn't exist.

**`tasks/plan.md`:**

```markdown
# Plan: [feature name]

## Goal
[One paragraph. Link to tasks/research.md if it exists.]

## Toolchain
- Stack: [detected language/framework + versions]
- Build: `[command]`   Test: `[command]` (subset: `[command]`)
- Lint: `[command]`    Run: `[command]`
- Source: [where these were confirmed — e.g., CI workflow file, Makefile]

## Code map
| Path | Role | Change needed |
|---|---|---|
| src/... | [what it does today] | [modify / extend / none, reference only] |
[Include the conventions observed that new code must follow.]

## Design decisions
- [Decision] — because [...]. Rejected alternative: [...] because [...].

## Risks and unknowns
| Risk | Impact | Mitigation |
|---|---|---|

## Task overview
[Phases with task titles and checkpoints — details live in todo.md]

## Open questions
[Anything needing a human answer before or during implementation]
```

**`tasks/todo.md`** — one entry per task:

```markdown
## Task N: [title]
- [ ] Status
**Does:** [one paragraph]
**Acceptance criteria:**
- [ ] [specific, testable]
**Verify:** `[project's real test/build command for this task]` + [manual check if any]
**Depends on:** [task numbers or "none"]
**Files:** [expected paths]
**Size:** [S / M — if L or larger, split it]

## Checkpoint (after tasks N–M)
- [ ] Full test suite passes: `[command]`
- [ ] Build clean: `[command]`
- [ ] [End-to-end behavior to confirm]
- [ ] Human review before continuing
```

Place a checkpoint after every 2–3 tasks.

### Step 5: Get approval

Present a short summary of the plan (goal, task count, main risks, open questions) and ask the user to approve or adjust before implementation begins. Then point to the **plan-driven-implementation** skill as the next stage. Do not start implementing in the same breath unless the user explicitly asks for it.

## Common rationalizations

| Excuse | Reality |
|---|---|
| "The change is obvious, planning is overhead" | If it touches multiple files, hidden coupling is likely. Ten minutes of mapping beats hours of rework. |
| "I can hold the code map in my head" | Context windows compact and sessions end. The written map is the only durable memory. |
| "I'll use the standard test command" | There is no standard. Use the command found in this project's own config, or the plan's verification steps are fiction. |
| "I'll plan and implement together to save time" | Then nothing gets vetoed until after it's built. Separate the plan so a human can redirect cheaply. |

## Red flags

- Any source file was modified during this stage.
- The Toolchain section contains a command not found in the project's own files.
- The code map lists files you never opened.
- A task's acceptance criteria say "implement the feature".
- All tasks are large, or there are no checkpoints.

## Verification

- [ ] `tasks/plan.md` and `tasks/todo.md` exist and follow the templates
- [ ] Toolchain commands were confirmed from project files (source cited)
- [ ] Every task has acceptance criteria, a verify command, dependencies, and size ≤ M
- [ ] Checkpoints appear at least every 3 tasks
- [ ] The user approved the plan (or was explicitly asked to)

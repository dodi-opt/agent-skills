---
name: dev
description: Entry point for any development task — routes work through the research → plan → implement pipeline with minimal questions. Use when the user invokes /dev, starts describing a new feature or change to build, or gives a development request without specifying a stage. Also use to resume in-progress work (checks tasks/ state first). This orchestrates the feature-research, codebase-planning, and plan-driven-implementation skills; prefer it over improvising when a dev request arrives.
---

# Dev Workflow Orchestrator

Route any incoming development request through the three-stage pipeline with as few questions as possible, then drive it to completion. This skill doesn't do the work itself — it decides which stage applies, gathers the minimum input that stage needs, and hands off to the corresponding skill.

Pipeline: **feature-research** → **codebase-planning** → **plan-driven-implementation**, connected through files in `tasks/`.

## Step 0: Check for in-progress work

Before asking anything, look at `tasks/`:

- `tasks/todo.md` exists with unchecked tasks → tell the user where things stand (which task is next) and ask whether to resume. If yes → hand off to **plan-driven-implementation**.
- `tasks/research.md` exists but no plan → offer to continue to planning.
- Nothing in `tasks/`, or the user's request is clearly about something new → proceed to Step 1. If old task files exist for a *different* feature, ask whether to archive them (e.g., move to `tasks/archive/<feature>/`) before starting fresh.

## Step 1: One routing question

If the user's message already makes the answer obvious, don't ask — route directly. Otherwise ask exactly one question:

> "이 작업, 조사가 필요한가요? (어떤 방식/라이브러리로 할지 아직 안 정해짐 → 조사 / 뭘 어떻게 만들지 이미 정해짐 → 바로 계획)"

Phrase it in the user's language. Signals that make asking unnecessary:

- "조사해줘", "비교해줘", "가능한지 알아봐줘", "which library", "how could we..." → research needed
- "구현해줘", "만들어줘", "고쳐줘" with a concrete target and method → skip research
- "이어서 해", "계속" → resume (Step 0)

## Step 2a: Research path

Gather only what feature-research's Step 1 needs (goal, context, constraints, decision needed) — ask for whichever of these the user hasn't already said, in a single message, not a drip of questions. Then hand off to the **feature-research** skill.

When research completes: present the recommendation in 2–3 sentences and ask one question — "이 추천안으로 계획 진행할까요?" On yes, continue to Step 2b with `tasks/research.md` as input.

## Step 2b: Planning path

If arriving here without research, collect the planning inputs in **one** message (skip anything already known from the conversation):

1. **무엇을**: what feature/change, and what does "done" look like?
2. **어디를**: which repo/directory, and any files, docs, or examples to look at?
3. **제약**: anything fixed — approach, library, deadline, must-not-touch areas?

Wait for the user's answer, then hand off to the **codebase-planning** skill. That skill ends by presenting the plan summary and requesting approval — make sure that approval request actually reaches the user as a direct question, not a buried mention.

## Step 3: Approval gate → implementation

- User approves → hand off to **plan-driven-implementation**. Ask once whether checkpoints should pause for review (default) or run through autonomously; record the answer at the top of `tasks/todo.md` so later sessions honor it.
- User requests changes → revise the plan (stay in codebase-planning), re-request approval.
- User rejects the direction → back to Step 1 or 2a as appropriate.

Never start implementation without an explicit go-ahead on the plan. The whole point of the pipeline is that direction gets corrected while it's still cheap.

## Step 4: Completion

When implementation finishes (or hits a checkpoint requiring review), relay the stage's report and, at true completion, summarize the whole run: what was researched (if anything), what was planned, what shipped, and what follow-ups landed in `tasks/todo.md`.

## Rules

- Minimum questions: never ask for information already present in the conversation or in `tasks/` files. One consolidated question-message per step, not an interview.
- Every stage transition is explicit: name the stage you're entering so the user always knows where in the pipeline they are.
- The `tasks/` files are the source of truth for state — update them, don't rely on conversation memory.
- If the request is trivial (single-file, obvious fix), say so and offer to just do it directly instead of running the pipeline. The pipeline serves the work, not the other way around.

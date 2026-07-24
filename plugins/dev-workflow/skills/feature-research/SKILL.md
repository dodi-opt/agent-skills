---
name: feature-research
description: Investigate a feature, technology, library, or approach before any planning or coding, and produce a cited research report at tasks/research.md. Use whenever the user asks to "조사해줘", "research", "investigate", "find out how to", "compare options for", or asks whether/how a feature can be built — even if they don't say the word "research". Also use when a request is vague enough that building it immediately would require guessing. This is stage 1 of the research → plan → implement workflow; its output feeds the codebase-planning skill.
---

# Feature Research

Produce a decision-ready research report before any planning or implementation. The output is a written document, never code. The goal is that a person (or the planning stage) can read `tasks/research.md` and make an informed decision without re-doing the investigation.

This skill is deliberately language- and framework-agnostic: never assume a particular stack. Ground every statement in one of three evidence sources: (1) the actual codebase, (2) official documentation, or (3) explicitly-labeled reasoning.

## When NOT to use

- The user already knows exactly what to build and how (skip to the codebase-planning skill).
- Pure factual one-liners answerable in a sentence.

## Process

### Step 1: Frame the question

Before searching anything, write down (and confirm with the user if uncertain):

- **Goal**: What capability does the user actually want? (One sentence.)
- **Context**: New project or existing codebase? If existing, which repo/directory?
- **Constraints**: Language/runtime, versions, licensing, offline/online, performance, deadlines — only those actually stated or discoverable. Do not invent constraints.
- **Decision needed**: What question must this research answer? ("Which library?", "Is this feasible?", "How does X currently work?")

If the request is too vague to frame, ask the user 1–3 targeted questions first — one at a time, most important first. Do not start broad research on a vague target; that wastes tokens and produces generic reports.

### Step 2: Investigate the existing codebase (if one exists)

Detect the stack from the repository itself rather than assuming:

- Look for manifest/build files at the root and one level down: `package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle(.kts)`, `*.csproj`, `Gemfile`, `composer.json`, `CMakeLists.txt`, `Makefile`, `mix.exs`, `pubspec.yaml`, etc.
- Read CI configuration (`.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, etc.) to learn the *actual* build/test commands the project uses.
- Search the code for anything already related to the feature: existing similar features, half-finished attempts, relevant modules, existing dependencies that already cover part of the need.

Record findings as "what already exists" — this frequently changes the recommendation (e.g., a dependency already in the lockfile beats adding a new one).

### Step 3: Investigate externally

- Prefer official documentation, release notes, and source repositories over blog posts and forums.
- Check version compatibility against the versions found in Step 2, not against "latest".
- For each candidate approach/library, capture: what it does, maturity/maintenance signals, license, integration cost with this codebase, and known limitations.
- Every external claim gets a source (URL or doc reference). If something could not be verified, say so explicitly — an honest "unverified" is more useful than confident guessing.

### Step 4: Compare and recommend

- Evaluate 2–4 realistic options (one of which may be "build it ourselves" or "do nothing").
- Compare on the criteria from Step 1, not on generic criteria.
- Make a single clear recommendation with reasoning. A report that ends with "it depends" has failed; if it genuinely depends, state on *what* it depends and list the open questions the user must answer.

### Step 5: Write the report

Write the report in the same language the user is conversing in (e.g., Korean if the conversation is in Korean), keeping code identifiers, commands, and quoted API names verbatim.

Save to `tasks/research.md` (create `tasks/` if needed). Use this exact structure:

```markdown
# Research: [topic]

## Question
[The decision this research answers, from Step 1]

## Constraints
[Bulleted, only real ones. Include detected stack + versions.]

## Current state of the codebase
[What already exists that is relevant: files, modules, dependencies, patterns.
Write "N/A — new project" if there is no codebase.]

## Options considered
### Option A: [name]
- What it is / how it works
- Fit with our constraints and codebase
- Risks / limitations
- Sources: [links or doc references]
### Option B: ...

## Recommendation
[One option, with reasoning tied to the constraints. Note integration points
in the codebase where this will land.]

## Open questions
[Anything requiring a human decision before planning can start.]

## Unverified claims
[Anything asserted without a source, listed honestly. Write "None" if none.]
```

End by telling the user the report is ready and that the next stage is the **codebase-planning** skill, which will turn the recommendation into a concrete plan.

## Common rationalizations

| Excuse | Reality |
|---|---|
| "I already know the answer, no need to check the codebase" | The codebase regularly contains an existing dependency or pattern that changes the answer. Check anyway. |
| "The docs are probably still the same as I remember" | Verify against the project's pinned versions. APIs change; your memory has a cutoff. |
| "I'll just list all the options and let the user decide" | The user asked for research, not a link dump. Commit to a recommendation. |
| "This is simple, I'll skip the report and start coding" | The report *is* the deliverable of this stage. Code comes two stages later. |

## Red flags

- The report recommends a library without checking whether something equivalent is already in the project's dependencies.
- No source cited for an external claim, and it isn't listed under Unverified claims.
- Constraints section contains assumptions the user never stated.
- The report was written without opening a single file of the existing codebase.

## Verification

Before declaring this stage done, confirm:

- [ ] `tasks/research.md` exists and follows the template
- [ ] Every external claim has a source or appears in Unverified claims
- [ ] The Current state section reflects files actually read, not guesses
- [ ] There is exactly one recommendation
- [ ] Open questions (if any) were surfaced to the user

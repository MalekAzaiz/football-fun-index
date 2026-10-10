---
name: next-task
description: Start the next roadmap task - read ROADMAP and PROGRESS, pick the task, propose a plan and wait for approval before coding, then implement on a task branch. Triggers on /next-task, "next task", "what's next", "start T1.1".
---

# /next-task

Start one ROADMAP task in a controlled way. The user is the lead engineer: nothing is
coded before they approve the plan.

## 1. Get context
1. Read `docs/ROADMAP.md` and the latest entry of `docs/PROGRESS.md`.
2. Run `git status` and `git branch --show-current`.
   - Uncommitted changes, or still on a previous `task/*` branch: stop and tell the user
     (suggest `/wrap-up` first). Do not discard anything.
3. Pick the task: the ID the user named (e.g. `/next-task T2.1`), otherwise the first
   unchecked task. If its prerequisites (earlier tasks in the same phase) are unchecked,
   say so and ask.

## 2. Propose the plan (then STOP)
Present, briefly:
- **Task:** ID, title, and the *Done when* criterion quoted from ROADMAP.
- **Plan:** files to create/change, per layer; functions or dbt models with one line each.
- **Tests:** what proves it works, including how the *Done when* will be verified.
- **New dependencies or tools:** list them (each needs the user's OK).
- **Decision needed:** any choice the user should make (ask it as a question), and
  whether an ADR is required.
- **Out of scope:** what you will deliberately not do.

Wait for explicit approval. If the user changes the plan, restate the final version.

## 3. Implement
1. `git switch -c task/<id>-<short-slug>` from `main`.
2. Build in small steps; run `uv run poe check` (and the task's pipeline command) as you go.
3. Stay in scope. New ideas go to the ROADMAP Backlog, with the user's agreement.
4. Respect CLAUDE.md rules (layer boundaries, no leakage, idempotent ingestion, dbt tests).

## 4. Verify and hand over
1. Run `uv run poe check` plus the commands that prove *Done when*. Show the real output.
2. Report as a checklist: Done-when ✅/❌, checks ✅/❌, anything left or skipped and why.
3. If *Done when* needs the user's judgement (e.g. "the user approves"), ask for it.
4. Suggest `/wrap-up`. Do not commit.

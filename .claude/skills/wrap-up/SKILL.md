---
name: wrap-up
description: Close the current task or session - run all checks, update PROGRESS and ROADMAP, write an ADR if a design decision was made, and propose a commit for the user to approve. Triggers on /wrap-up, "wrap up", "close the task", "end of session".
---

# /wrap-up

Leave the repo in a clean, documented state so the next session (or a recruiter reading
the history) understands what happened.

## 1. Check
1. Run `uv run poe check` and the current task's pipeline command(s) if any.
2. If something fails: report it and ask whether to fix now or record it as an open issue.
   Never mark a task done with failing checks.

## 2. Review the change
1. `git status` and `git diff --stat` against `main`.
2. Summarise for the user in 3-6 bullets: what changed, per layer.
3. Flag anything unexpected: files outside the task's scope, new dependencies, TODOs,
   secrets or data files about to be committed.

## 3. Update the docs
1. `docs/PROGRESS.md`: add a new entry **on top**, following the template in the file.
   The *Verified* line lists the commands actually run and their result.
2. `docs/ROADMAP.md`: tick the task **only if** its *Done when* is verified (and, when it
   says so, approved by the user). Otherwise leave it unchecked and say why in PROGRESS.
3. If a design choice was made (tool, data model, metric, trade-off): write
   `docs/decisions/NNNN-<slug>.md` (Context / Decision / Consequences, short).
4. If commands or conventions changed, update `CLAUDE.md` (commands list) and README.

## 4. Commit (with approval)
1. Propose a Conventional Commit message, e.g. `feat(ingestion): StatsBomb loader (T1.1)`.
2. Wait for the user's OK, then commit on the task branch.
3. Ask whether to merge into `main` (`git switch main && git merge --no-ff task/...`).
   Never push unless the user asks.

## 5. Hand over
End with one line: what the next task is (`/next-task` to start it).

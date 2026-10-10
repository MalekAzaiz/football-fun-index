# Progress log

Newest entry on top. One entry per session, written by `/wrap-up`.

Template:
```
## YYYY-MM-DD - <task id> <title>
- Done: ...
- Verified: <commands run and their result>
- Next: ...
- Issues / open questions: ...
```

---

## 2026-10-10 - Project scaffold
- Done: repo initialised; CLAUDE.md, ROADMAP, ADR 0001; layer folders; uv + poethepoet
  tasks; ruff hook after every edit; `/next-task` and `/wrap-up` skills; CI (lint +
  tests).
- Verified: `uv sync` and `uv run poe check` pass locally.
- Next: T1.1 StatsBomb ingestion (run `/next-task`).
- Issues / open questions: no GitHub remote yet (CI runs once the repo is pushed).
  `docker-compose.yml` deliberately deferred to T4.4: nothing to containerise yet.

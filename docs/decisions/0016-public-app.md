# 0016 - Serve the public app on Cloud Run

- Date: 2026-12-31
- Status: accepted

## Context
Anyone should be able to open the dashboard with a link (T5.5b). There will be few visitors, and
the project has no income: the cost matters more than speed.

## Decision
- **Two Cloud Run services**, `api` and `dashboard`, run the same Docker image as the pipeline
  (ADR 0015). The dashboard calls the API, as on a computer (ADR 0010).
- **They stop when nobody uses them.** The first visit after a quiet time is slower: the API took
  about 10 seconds to answer. Keeping them always on would cost money every month.
- **One copy of each at most**, to limit the cost of a traffic spike.
- **They read the bucket directly**, as a read-only folder. New data appears without a restart.
- **The API is public too**, so that anyone can try it on its `/docs` page.
- **The account `app-reader` can only read the bucket.** A fault in the public app cannot change
  the data.
- **Messages are for visitors.** The commands to run are in the logs.

## Monthly cost
Google's prices for Belgium on this date. Google bills the time when a request or a page is open.

| | Cost |
|---|---|
| Up to about 50 hours of use, both services together | free |
| Each extra hour with the dashboard open | about $0.10 |
| Worst case: both services busy day and night | about $130 |

## Consequences
- A page left open in a browser counts as use.
- The budget alert sends an email but stops nothing. The Terraform guide says how to take the app
  offline at once.
- `cpu_idle = true` must stay in the Terraform file: without it, the quiet minutes after each visit
  are billed too.

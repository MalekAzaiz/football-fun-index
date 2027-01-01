# 0017 - Deploy from GitHub Actions, without a key

- Date: 2027-01-01
- Status: accepted

## Context
Putting a new version online took four steps by hand: build the image, send it, change the
version, run `terraform apply` (ADR 0016). A forgotten step leaves old code online.

## Decision
- **Each push to `main` deploys**, in a job that waits for the tests, the Docker build and the
  Terraform check. Pull requests never deploy.
- **No key in GitHub.** GitHub signs a proof for each run, and Google exchanges it for a short
  access (Workload Identity Federation). Google accepts only this repository and its `main` branch.
- **The account `deployer` has few rights:** send images, and update the two services and the two
  jobs. It cannot create or delete other resources, nor change who has access.
- **GitHub chooses the version, Terraform everything else.** Terraform ignores the image version.
  Running `terraform apply` from GitHub would need an account that can change almost everything.
- **Images are named after the Git commit**, so the code online is always known.
- **After each deployment, the job calls both public links** and fails if one does not answer.

## Consequences
- If a new version cannot start, Cloud Run keeps the old one online. If it starts but answers
  badly, the job fails and the old version is put back by hand: see the Terraform guide.
- Only the last two images are kept, so only the previous version can be put back at once.
- The scheduled jobs are updated, not started. If new code needs new tables, start `refresh` by
  hand after the deployment.
- A change in the Terraform files is checked by GitHub, but applied by hand.

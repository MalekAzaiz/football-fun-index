# 0014 - Describe the cloud resources with Terraform

- Date: 2026-12-31
- Status: accepted

## Context
The app will run on Google Cloud (T5.5). Resources created by clicking are hard to review, to
repeat and to explain. The two BigQuery datasets already existed (ADR 0013), with their tables.

## Decision
- **Terraform owns** the BigQuery datasets, the bucket for raw files and models, the service
  account of the pipeline, its rights, and the Google services they need. dbt still owns the tables.
- **The datasets were imported**, not created again, so no table was lost. Terraform refuses to
  delete them (`prevent_destroy`).
- **A service account with few rights.** It can run queries, write in these two datasets and write
  in this bucket. It cannot create datasets or buckets, nor read the state.
- **No key file.** A key can leak and does not expire by itself. Services and people act as this
  account through Google's sign-in.
- **The state is in a private bucket** with versions, not on one computer. This bucket is created
  by hand, because Terraform needs it before it can create anything.
- **Bucket in `europe-west1`**, the region planned for Cloud Run.
- **CI checks the format and the validity** of the files, without access to Google. `apply` stays
  a manual step.

## Consequences
- A change in the cloud is a change in the code: it can be read in a pull request.
- Resources changed by clicking are seen as differences by the next `terraform plan`.
- The bucket is not used yet: T5.5 will move the raw files and the models there.
- Storage in Europe is not in the free offer, but a few MB cost less than one cent a month.

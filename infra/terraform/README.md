# Google Cloud resources

What Terraform creates, and why: [ADR 0014](../../docs/decisions/0014-terraform.md).

## First time
1. Create a Google Cloud project with billing, set a budget alert, then sign in:
   ```bash
   gcloud auth application-default login
   ```
2. By hand, once: switch on the service Terraform needs to manage the others, and create the
   private bucket for its state. Then wait two minutes.
   ```bash
   gcloud services enable cloudresourcemanager.googleapis.com --project=<project>
   gcloud storage buckets create gs://<project>-tfstate --project=<project> --location=europe-west1 --uniform-bucket-level-access --public-access-prevention
   gcloud storage buckets update gs://<project>-tfstate --versioning
   ```
3. In this folder, create two files. Git ignores them.
   - `terraform.tfvars`, with `project_id = "<project>"`
   - `backend.hcl`, with `bucket = "<project>-tfstate"`
4. Prepare Terraform:
   ```bash
   terraform init "-backend-config=backend.hcl"
   ```

If the datasets already exist, import them before the first `apply`, for example
`terraform import 'google_bigquery_dataset.datasets["raw"]' projects/<project>/datasets/raw`.

## Every change
```bash
terraform plan    # read it: nothing should be destroyed by surprise
terraform apply
```

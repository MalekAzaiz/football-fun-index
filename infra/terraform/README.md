# Google Cloud resources

What Terraform creates, and why: [ADR 0014](../../docs/decisions/0014-terraform.md) for the
storage and the accounts, [ADR 0015](../../docs/decisions/0015-cloud-pipeline.md) for the scheduled
runs, [ADR 0016](../../docs/decisions/0016-public-app.md) for the public app and its cost.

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
   - `terraform.tfvars`, with `project_id = "<project>"` and `image_tag = "v1"`
   - `backend.hcl`, with `bucket = "<project>-tfstate"`
4. Prepare Terraform:
   ```bash
   terraform init "-backend-config=backend.hcl"
   ```

If the datasets already exist, import them before the first `apply`, for example
`terraform import 'google_bigquery_dataset.datasets["raw"]' projects/<project>/datasets/raw`.

5. The jobs need an image, and the image needs a place to be stored. Create that place first:
   ```bash
   terraform apply "-target=google_artifact_registry_repository.images"
   gcloud auth configure-docker europe-west1-docker.pkg.dev
   ```
   Then send the image (next section), run `terraform apply`, and fill the bucket:
   ```bash
   gcloud run jobs execute refresh --region=europe-west1 --project=<project> --wait
   ```

## Send the first image
From the root of the project:
```bash
docker build --provenance=false --target app -t europe-west1-docker.pkg.dev/<project>/football-fun-index/app:v1 .
docker push europe-west1-docker.pkg.dev/<project>/football-fun-index/app:v1
```

## Deployment from GitHub
Each push to `main` with green checks deploys the new version
([ADR 0017](../../docs/decisions/0017-deployment.md)). To switch it on, run
`terraform output github_variables` and add the three values to the GitHub repository, in
*Settings > Secrets and variables > Actions > Variables*. They are not secrets.

## Put the previous version back
```bash
gcloud run revisions list --service=dashboard --region=europe-west1 --project=<project>
gcloud run services update-traffic dashboard --to-revisions=<revision>=100 --region=europe-west1 --project=<project>
```
Do the same for `api`. The next deployments stay hidden until visitors are sent to the newest
version again, with `--to-latest` in place of `--to-revisions`.

## Take the app offline at once
If the cost or the traffic is a problem, close the public access:
```bash
gcloud run services remove-iam-policy-binding dashboard --region=europe-west1 --project=<project> --member=allUsers --role=roles/run.invoker
gcloud run services remove-iam-policy-binding api --region=europe-west1 --project=<project> --member=allUsers --role=roles/run.invoker
```
`terraform apply` opens it again.

## Every change
```bash
terraform plan    # read it: nothing should be destroyed by surprise
terraform apply
```

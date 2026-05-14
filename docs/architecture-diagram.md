# Architecture Diagram

```mermaid
flowchart LR
  user[Browser user]
  cf[CloudFront distribution<br/>dj1mrofzovj02.cloudfront.net]
  s3[S3 website bucket<br/>coding-workshop-website-000197724633]
  lambda_url[Lambda Function URL<br/>public HTTPS origin]
  lambda[Lambda<br/>performance-service<br/>FastAPI + Mangum]
  rds[(Aurora PostgreSQL Serverless v2<br/>coding-workshop-rds-000197724633)]
  logs[CloudWatch Logs<br/>7 day retention]
  dlq[SQS dead-letter queue]
  tfstate[S3 Terraform state<br/>coding-workshop-tfstate-000197724633]

  user -->|HTTPS| cf
  cf -->|Static assets / index.html| s3
  cf -->|/api/performance-service/*| lambda_url
  lambda_url --> lambda
  lambda -->|PostgreSQL 5432| rds
  lambda --> logs
  lambda --> dlq
  terraform[Terraform CLI] --> tfstate
  terraform --> cf
  terraform --> s3
  terraform --> lambda
  terraform --> rds
```

## Request Flow

1. Browser loads the React/Vite frontend through CloudFront.
2. CloudFront reads static files from the private S3 website bucket using Origin Access Control.
3. Frontend API calls go to `/api/performance-service/*` on the same CloudFront domain.
4. CloudFront routes API requests to the Lambda Function URL origin.
5. FastAPI runs inside Lambda through Mangum and connects to Aurora PostgreSQL.
6. Lambda logs go to CloudWatch Logs and failed async events can land in SQS DLQ.

## Deployment Flow

1. Terraform stores remote state in the S3 state bucket.
2. Terraform packages the backend Lambda and uploads the artifact under the `lambda/` S3 prefix.
3. Terraform creates/updates Lambda, RDS, SQS, CloudFront, IAM, and S3 policies.
4. `bin/deploy-frontend.sh` builds the frontend and syncs `frontend/dist` to S3 while excluding `lambda/*`.
5. CloudFront invalidation refreshes cached frontend/API responses.

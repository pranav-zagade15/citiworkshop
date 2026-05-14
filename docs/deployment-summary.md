# Deployment Summary

Generated: 2026-05-14
Region: `ap-south-1`
AWS account: `000197724633`
Terraform workspace: `default`

## Live Endpoints

| Item | Value |
| --- | --- |
| Frontend URL | `https://dj1mrofzovj02.cloudfront.net` |
| CloudFront URL | `https://dj1mrofzovj02.cloudfront.net` |
| Backend API base URL | `https://dj1mrofzovj02.cloudfront.net/api/performance-service` |
| Backend health URL | `https://dj1mrofzovj02.cloudfront.net/api/performance-service/health` |
| Direct Lambda Function URL | `https://fsaqdvnmnmh2eorb7kv5fzxg5i0jdxqb.lambda-url.ap-south-1.on.aws/` |

## Verification

| Check | Result |
| --- | --- |
| AWS auth | `aws sts get-caller-identity` succeeded for account `000197724633` |
| Required tools | Terraform `1.15.2`, AWS CLI `2.34.45`, Node `22.22.2`, npm `10.9.7`, Python `3.11.0rc1`, pip `26.1.1` |
| Terraform init | Succeeded with S3 backend `coding-workshop-tfstate-000197724633` |
| Terraform validate | Succeeded |
| Terraform apply | Succeeded |
| Frontend build/deploy | Succeeded and uploaded to S3 |
| Frontend HTTP check | CloudFront returned HTTP 200 |
| Backend health check | Returned `database: ok` with seeded data counts |

## AWS Resources

| Service | Resource |
| --- | --- |
| S3 | Terraform state bucket `coding-workshop-tfstate-000197724633` |
| S3 | Website/artifact bucket `coding-workshop-website-000197724633` |
| CloudFront | Distribution `E1LBU93WHACHE5`, domain `dj1mrofzovj02.cloudfront.net` |
| CloudFront | Origin Access Control `EUIKJR2OK87XA` for private S3 reads |
| Lambda | `coding-workshop-performance-service-000197724633`, runtime `python3.11`, memory `128 MB`, timeout `300s` |
| Lambda URL | Public function URL with CORS enabled |
| IAM | Lambda execution role and inline policies |
| CloudWatch Logs | `/aws/lambda/coding-workshop-performance-service-000197724633`, 7 day retention |
| SQS | Dead-letter queue `coding-workshop-performance-service-dlq-000197724633` |
| RDS | Aurora PostgreSQL Serverless v2 cluster `coding-workshop-rds-000197724633` |
| RDS | DB instance `coding-workshop-rds-000197724633` |
| RDS | DB subnet group spanning default subnets in `ap-south-1a/b/c` |

DocumentDB is disabled by default and was not created.

## Database

| Item | Value |
| --- | --- |
| Engine | Aurora PostgreSQL `17.7` |
| Status | `available` |
| Writer endpoint | `coding-workshop-rds-000197724633.cluster-c3geiwyg2r47.ap-south-1.rds.amazonaws.com` |
| Reader endpoint | `coding-workshop-rds-000197724633.cluster-ro-c3geiwyg2r47.ap-south-1.rds.amazonaws.com` |
| Port | `5432` |
| Database | `codingworkshop` |
| Username | `superadmin` |
| Password | Managed by Terraform state and injected into Lambda; do not commit or publish it |

## Fixes Applied

- Set AWS deployment defaults to `ap-south-1`.
- Added Terraform `aws_region` variable and explicit provider region.
- Made AppRegistry tagging lookup opt-in to avoid failing fresh accounts.
- Added subnet fallback to use all VPC subnets when public route table association discovery returns none.
- Added default security group fallback.
- Fixed deployment scripts so existing `ENVIRONMENT.config` is honored.
- Fixed frontend env generation to avoid brittle `grep` parsing.
- Fixed AWS-vs-LocalStack detection so AWS config takes precedence during cloud deployment.
- Protected the Terraform-owned `lambda/*` S3 prefix from frontend `aws s3 sync --delete`.
- Updated FastAPI to serve both direct Lambda paths and CloudFront-prefixed `/api/performance-service` paths.

## Estimated Cost

Primary cost driver is Aurora PostgreSQL Serverless v2. It can incur compute charges while active or paused/waking, plus storage, backup, and I/O charges. The Terraform config uses min capacity `0` and max capacity `4`.

Lower-cost resources include Lambda invocations/duration, CloudWatch Logs ingestion/storage, S3 storage/requests, CloudFront requests/data transfer, SQS requests, and S3 state storage. For workshop traffic these are usually small, but they are still billable.

To avoid ongoing charges after the workshop, run the documented cleanup flow when you are done.

## Production Best Practices

- Environment variables: keep secrets out of source; use AWS Secrets Manager or SSM Parameter Store for DB credentials and JWT/application secrets.
- Security: replace public Lambda Function URL auth mode `NONE` with API Gateway, IAM auth, Cognito, or signed requests for production.
- Networking: use private subnets for Lambda/RDS and least-privilege security groups instead of the default VPC/default security group.
- CORS: replace wildcard CORS with the exact CloudFront/frontend domain.
- Logging: use JSON application logs, request IDs, and structured error logging.
- Monitoring: add CloudWatch alarms for Lambda errors/throttles/duration, RDS ACU/CPU/connections, DLQ depth, and CloudFront 4xx/5xx rates.
- Reliability: add DB deletion protection/final snapshots outside ephemeral workshop environments.
- Delivery: keep Lambda artifacts and frontend assets in separate buckets or prefixes, and exclude Terraform-owned prefixes from frontend sync deletes.

# Cruddur: a full-stack social app I rebuilt and run on AWS

Cruddur is a micro-blogging web app with posts, threaded replies, likes, direct messages and profile photos. It started as the starter code for the free **AWS Cloud Project Bootcamp** (2023 cohort). That code did not work end to end: several features were mock data or never saved to the database, and many paths broke once deployed to AWS. I debugged and rebuilt the app in Python, SQL and React, added features, and moved the whole AWS environment into CloudFormation.

The environment is deployed on demand and torn down between work sessions, which keeps the cost to about $0.13 an hour while running and about $3 a month while idle.

![Cruddur architecture on AWS](docs/architecture.svg)

## Application work (Python, SQL, React)

**Fixed what was broken**
- **Replies:** the reply endpoint returned made-up data and never wrote to PostgreSQL, so replies disappeared on refresh. I rebuilt it to save replies, verify the user's Cognito token and return replies in the feed.
- **Signups:** new users created in Cognito silently failed to reach the database while health checks still passed. I fixed the path from Cognito through the signup Lambda and Secrets Manager to RDS; a signup now completes in about 1.2 seconds.
- **Database writes:** writes failed with a 30-second connection-pool timeout. They now complete in about 42 ms.
- **CORS errors:** traced them to a missing load balancer routing rule, not the application code, and fixed the rule.
- **Direct messages:** got messaging working in production and added a membership check, so users can only read and post in their own conversations.
- **Migrations:** the migration runner could silently skip migrations. I fixed its ordering and its rollback.
- **Profile photos:** uploads failed for images that Windows saved as `.jfif`. Fixed the file extension handling.
- **Logging:** stopped writing access tokens and post text to the logs.

**Added features**
- Threaded replies with "View N more replies", and one level of nesting enforced in the API.
- Likes with per-user state, plus a "Most liked this week" sidebar.
- Suggested users from real data, replacing hard-coded sample data.
- Profile photo uploads through a serverless pipeline: API Gateway with a Lambda authorizer, a presigned S3 upload, a resize Lambda and CloudFront.
- Profile bio editing, backed by a schema migration.
- Clickable links, larger emoji, reply context on profile pages, a scrolling feed, and animated page banners with sticky headers.

## Infrastructure and operations

- **Infrastructure as code:** six CloudFormation stacks: networking across three Availability Zones with public and private subnets (CrdNet), an ECS Fargate cluster behind an HTTPS Application Load Balancer with host-based routing (CrdCluster), a private PostgreSQL database on RDS (CrdDb), the backend and frontend services (CrdService, CrdFrontend), and the signup Lambda (CrdAuth).
- **Reviewed deploys:** `bin/cfn/deploy-all` creates each change set in dependency order and pauses for review before anything runs. `bin/cfn/teardown-all` refuses to start without a fresh database snapshot, then removes the stacks in reverse order.
- **Post-deploy checks:** `bin/smoke-test` runs 12 checks that reach past HTTP into the database and the sign-in wiring, so a silent failure like the signup bug can't hide behind a passing health check.
- **Safe releases:** container images are pinned by digest, with the previous digest kept for rollback. ECR repositories use immutable tags and scan images on push.
- **DNS in code:** Route 53 records for `fentoncruddur.com` and `api.fentoncruddur.com` live in the cluster stack and repoint on every deploy.
- **Secrets:** RDS manages the database password in Secrets Manager and ECS injects it at start-up, so no person sees or stores it. I removed leftover SSM parameters and static AWS keys, rotated the password, and rewrote the repository history across 343 commits with `git filter-repo` to remove committed secrets.
- **Observability:** an X-Ray daemon runs beside the backend, with logs in CloudWatch. Earlier I also traced requests with OpenTelemetry and Honeycomb.
- **CI/CD:** I built a CodePipeline and CodeBuild pipeline during the bootcamp, then retired it in October 2026 because it built the development image. Images are now built by script and deployed through reviewed change sets. GitHub Actions CI is next on the roadmap.

**Tested with real users:** in October 2026 I ran a pilot with a small group of colleagues, deploying each morning and tearing down each evening, and shipped fixes and features during the pilot.

## How I work

I write a spec for each release with pass/fail checks, use Kiro (an AI coding IDE) to draft the code from it, and review every change. I run each AWS command myself and verify the result before moving on. Specs live in `_docs/specs/`.

## Tech stack

| Area | Services and tools |
| --- | --- |
| App | React, Python Flask on gunicorn, PostgreSQL, Docker |
| Compute | Amazon ECS on Fargate, Application Load Balancer, AWS Lambda (Python, Ruby, Node.js) |
| Data | Amazon RDS for PostgreSQL, Amazon DynamoDB with Streams, Amazon S3 |
| Security | Amazon Cognito, AWS Secrets Manager, IAM task roles, private subnets |
| Networking | VPC (3 AZs), NAT Gateway, Route 53, ACM, API Gateway, CloudFront |
| Delivery | AWS CloudFormation, AWS CDK, Amazon ECR, Bash |
| Observability | CloudWatch Logs, AWS X-Ray, OpenTelemetry, Honeycomb |

## Repository layout

```
aws/cfn/                  CloudFormation templates and config, one folder per stack
aws/lambdas/              Lambda code (avatar upload, image processing and others)
bin/                      build, deploy, teardown, database and smoke-test scripts
backend-flask/            Flask API, SQL queries and Dockerfile
frontend-react-js/        React frontend and Dockerfile
thumbnail-serverless-cdk/ CDK app for the image resize pipeline
_docs/specs/              release specs with their checks
journal/                  weekly notes from the bootcamp
```

## Deploying

You need an AWS account, the AWS CLI, `cfn-lint` and `cfn-toml`, an S3 bucket for CloudFormation artifacts, and a Route 53 hosted zone with an ACM certificate for your domain. Each stack reads its settings from `aws/cfn/<stack>/config.toml`.

```bash
./bin/cfn/deploy-all      # creates each change set in order and pauses for review
./bin/cfn/auth-deploy     # signup Lambda stack
./bin/smoke-test          # checks the deployed environment
./bin/cfn/teardown-all    # snapshots first, then deletes the stacks in reverse order
```

## Credits

The starting code came from the free AWS Cloud Project Bootcamp (2023) template repository. The fixes, features, infrastructure and tooling described above are my own work.

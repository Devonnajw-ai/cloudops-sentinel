# Cost protections, AWS Free Plan, and teardown

AWS usage can incur charges. **Free Plan, trial credits, and service free-tier eligibility vary by account and period; there is no guaranteed $0 price.** In particular, custom CloudWatch metrics, standard CloudWatch alarms, Lambda requests/runtime, CloudWatch Logs, SNS email, and EventBridge invocations can be metered. This project intentionally uses one bucket, one Lambda, one custom metric, one alarm, one hourly rule, one email subscription, and 7-day log retention to limit scope.

## Before deployment

1. AWS Console → **Billing and Cost Management → Budgets → Create budget**. Create a small **$5/month** cost alert (and optionally $1 alert if supported). The budget is **not a hard stop**.
2. Review your account's actual AWS Free Plan and promotional credits, and current AWS pricing for CloudWatch, Lambda, SNS and EventBridge before creating resources.
3. Do **not** enable optional paid support plans or enable expensive services (RDS, Bedrock) for this project.
4. Do not run a load test. An hourly scheduled audit and a handful of manual invocations are enough to demonstrate the workflow.

## Full cleanup (when finished)

1. CloudFormation Console → **Stacks → `cloudops-sentinel` → Delete**. Confirm deletion and wait for `DELETE_COMPLETE`.
2. Check the following regional consoles for leftovers: Lambda Functions, EventBridge Rules, CloudWatch Alarms, SNS Topics/Subscriptions, CloudWatch Log Groups, IAM Roles and CloudFormation Stacks.
3. The existing **S3 bucket is intentionally left alone**. Do not delete it unless you separately choose to retire that portfolio resource.
4. Confirm Billing → Bills/Cost Explorer after the demonstration, remembering that charge reporting may be delayed.
5. Never commit access keys, secret tokens, account IDs, or private email addresses into GitHub. Redact screenshots of account identifiers and private details.

Official pricing and documentation to consult:
- https://aws.amazon.com/cloudwatch/pricing/
- https://aws.amazon.com/lambda/pricing/
- https://aws.amazon.com/sns/pricing/
- https://aws.amazon.com/eventbridge/pricing/
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html

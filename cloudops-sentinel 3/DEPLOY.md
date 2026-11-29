# Deployment — AWS Console (no Terminal setup required)

> **Do not start until you are ready to incur any applicable AWS service charges.** Read `COSTS_AND_CLEANUP.md`. This project is not a promise of $0 cost.

## Prerequisites

- An active AWS account with access to CloudFormation, IAM, Lambda, EventBridge, CloudWatch and SNS.
- A **known existing private S3 bucket**. You can use the portfolio bucket you already created. You need its **exact name** (not its S3 URL). The stack does not create or change that bucket.
- An email address you can access to confirm SNS notification subscription.
- Prefer region **US East (Ohio), us-east-2** to match your existing bucket and prior AWS work. CloudFront itself is a global service, but this stack is regional.
- If a $5 AWS Budget is not already configured, consider creating a cost alert first. It notifies you, but does not prevent charges.

## Deploy in CloudFormation Console

1. Open https://console.aws.amazon.com/cloudformation/home?region=us-east-2 and confirm the region says **US East (Ohio)**.
2. Select **Create stack → With new resources (standard)**. On the template page select **Choose an existing template → Upload a template file**.
3. Upload the **`cloudformation.yaml`** file from this ZIP. Click **Next**.
4. Set stack name to **`cloudops-sentinel`** (short to keep generated Lambda resource names valid).
5. Enter **TargetBucketName** = exact name of your existing S3 bucket. Enter **AlertEmail** = your preferred email address. **Do not upload an `.env` file or credentials.**
6. On **Configure stack options**, leave defaults unless your account requires organization tags. Click Next.
7. On **Review and create**, acknowledge that CloudFormation will create an **IAM role**. This is required for the Lambda security audit. Review the resource list and click **Submit**.
8. Wait for **CREATE_COMPLETE**, then open the stack's **Outputs** tab. Capture the Lambda function name, AlarmName, SNS topic ARN, and CloudWatch log group.
9. Check your email for an **AWS Notifications — Subscription Confirmation** message; click **Confirm subscription**. **Without confirmation, the alarm cannot email you.**

## Validate actual service behavior

Open `TEST_PLAN.md` and complete both normal and synthetic-alarm tests. Do not send a cloud-deployed-project claim to an employer/coach before verifying the live AWS outputs.

## Infrastructure code updates

Python source and inline CloudFormation deployment code are kept synchronized using:

```bash
python3 scripts/build_template.py
python3 -m unittest discover -s tests -v
```

Changes to `src/index.py` **must** be followed by a regenerated `cloudformation.yaml` and committed tests. To update a deployed function, use CloudFormation **Update stack → Replace current template** and upload the regenerated template. Editing Lambda code directly in the console creates configuration drift.

## What the template does *not* do

- Does not change existing bucket encryption, public access, policies, ACLs, or data.
- Does not register domains, enable WAF, use Trusted Advisor Business-tier checks, or create EC2/RDS.
- Does not automatically create a cost budget or remove your existing bucket on deletion.

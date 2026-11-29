# CloudOps Sentinel — AWS S3 Security Monitoring & Incident Alerts

> **Deployment status:** Source code, infrastructure template, and local tests are ready. **AWS deployment and end-to-end alert delivery have NOT yet been verified.** Update this line only after you personally complete the AWS acceptance tests in `TEST_PLAN.md`.

## Business problem

A cloud operations team needs to know when an important S3 bucket's security posture changes or when its security checks cannot be completed. Reviewing settings manually does not scale, and an unnoticed exception can leave risks unresolved.

## Implemented solution

A **read-only security posture monitor** that audits one existing S3 bucket. An EventBridge schedule runs a Python Lambda function every hour. The function checks **all four bucket-level Block Public Access flags**, verifies default encryption configuration, and queries S3's bucket-policy public-access status. It writes a structured JSON log and publishes a CloudWatch `FindingCount` metric. A CloudWatch alarm raises an SNS email notification on findings and failures to complete the audit.

A **safe incident drill** invokes the same Lambda with `{"mode":"simulate_alert"}`. It injects a clearly labeled *synthetic finding into the metric only*; the S3 bucket's permissions and encryption settings are never modified.

### Architecture

![Architecture showing scheduled EventBridge Lambda S3 security audit CloudWatch alarm SNS email](docs/architecture.svg)

### AWS resources deployed by the template

| Component | Responsibility |
| --- | --- |
| AWS CloudFormation | Repeatable Infrastructure-as-Code deployment / deletion |
| Amazon EventBridge rule | Hourly scheduler |
| AWS Lambda (Python 3.12) | Read-only bucket security checks and metric publication |
| Amazon S3 (existing bucket) | Monitored asset; **not created, edited, or deleted** by this stack |
| Amazon CloudWatch Logs | JSON audit evidence, 7-day retention |
| Amazon CloudWatch custom metric | `CloudOpsSentinel/S3Security / FindingCount` |
| Amazon CloudWatch alarm | Alerts on one or more findings or audit errors |
| Amazon SNS | Email incident notification after subscription confirmation |
| AWS IAM | Restricts Lambda S3 permissions to three read-only actions on one specified bucket |

## Reproduce it

**Fastest AWS Console path (no AWS CLI required):** Follow [DEPLOY.md](DEPLOY.md), upload the self-contained **`cloudformation.yaml`** to AWS CloudFormation in `us-east-2`, enter your existing private bucket name and alert email, acknowledge the creation of an IAM role, and create the stack. Confirm the SNS subscription email.

**Mandatory live demonstration:** Follow [TEST_PLAN.md](TEST_PLAN.md). An actual successful run requires Lambda invocation, a `FindingCount` CloudWatch metric, an `ALARM` state transition, and a real SNS email. A local green checkmark alone **does not count**.

**Cost precautions:** Read [COSTS_AND_CLEANUP.md](COSTS_AND_CLEANUP.md). This creates billable-capable resources, although modest test use may be covered by an applicable AWS Free Tier/credits. AWS Budgets alerts are not spending caps.

## Local automated tests

Python 3.10+; no third-party packages required for the local tests:

```bash
python3 -m unittest discover -s tests -v
```

20 tests cover successful and failed security checks, a missing policy, permission errors, JSON logging, CloudWatch metrics, non-destructive simulated incidents, Lambda entry validation, and whether the CloudFormation inline code matches the source. Test evidence is checked in at `docs/local-test-results.txt`.

The GitHub Actions workflow (`.github/workflows/tests.yml`) reruns the suite on every push and pull request. **Do not mark AWS integration as passed based solely on these local tests.**

## Repository contents

- `src/index.py` — readable Python Lambda source
- `cloudformation.yaml` — ready-to-upload, **self-contained** CloudFormation template with the same Python code inlined
- `cloudformation.yaml.in` + `scripts/build_template.py` — template generator to prevent source/template drift
- `tests/test_index.py` — 20 offline unit and contract checks
- `DEPLOY.md` — CloudFormation Console deployment instructions
- `TEST_PLAN.md` — acceptance criteria and evidence checklist
- `RUNBOOK.md` — responding to monitoring failures, missing email, IAM errors
- `COSTS_AND_CLEANUP.md` — cost risks, budgets, and full teardown
- `docs/architecture.svg` — architecture diagram

## Engineering limitations / next improvements

- This version monitors **one S3 bucket**, not an entire AWS organization.
- A missing default-encryption configuration is reported as unverified; because S3 encrypts new objects automatically, **absence of a configuration is not proof of plaintext data**.
- It uses standard CloudWatch metrics and a single alarm, not an advanced commercial observability platform.
- To support production operations at scale: use AWS Config, Security Hub, multi-account deployment, alarm routing and deduplication, dashboards, integration testing, and runbook automation as appropriate.
- The synthetic alert **does not demonstrate a real bucket compromise**. It's an end-to-end *notification-path test*.

## Interview-ready summary — only after live deployment

> "I deployed an S3 security monitoring workflow with CloudFormation, EventBridge, Python Lambda, CloudWatch, IAM, and SNS. I implemented read-only posture checks, least-privilege access, structured logging, metric alarms, and a safe synthetic incident drill. I verified delivery from Lambda through CloudWatch to an email notification, then documented troubleshooting and resource cleanup."

Before deployment, say: **"I built and locally tested the infrastructure-as-code and monitoring application; AWS deployment verification is in progress."**

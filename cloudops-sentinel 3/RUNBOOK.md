# CloudOps Sentinel — Incident response runbook

## Alert received: `FindingCount > 0`

**First distinguish `SIMULATED_INCIDENT` from a real security finding.** A simulated event exists only to prove the alert pipeline works, and must not be described as a compromise.

1. Open CloudWatch → Alarms → alarm from stack Outputs. Note alarm time and BucketName dimension.
2. Open CloudWatch Logs → `/aws/lambda/cloudops-sentinel-s3-auditor`. Read the recent JSON `findings` array. This is the authoritative classification of the event.
3. For `PUBLIC_ACCESS_BLOCK_INCOMPLETE` or `BUCKET_POLICY_PUBLIC`, review the S3 console's Permissions tab. Do **not** disable security controls or create public bucket policies as a debugging shortcut. Validate any correction with an approved change process.
4. For `ENCRYPTION_CONFIGURATION_UNEXPECTED` or `ENCRYPTION_CHECK_ERROR`, review bucket Properties → Default encryption. **Do not assume unencrypted object contents** based on missing configuration alone; S3 encrypts new objects by default.
5. For `*_CHECK_ERROR`, the scanner is **not claiming noncompliance or compliance**; it could not verify the control. Check Lambda IAM role, S3 bucket name, and service/API errors.
6. Re-run Lambda with `{}` after any authorized fix, inspect `FindingCount`, and verify alarm recovery.
7. Document alert timestamp, findings, root cause, correction, and verification result. Save a redacted excerpt in `docs/evidence/`.

## SNS email doesn't arrive

- Confirm the SNS subscription for AlertEmail. Messages cannot reach an unconfirmed endpoint.
- CloudWatch alarm actions occur on **state changes**; repeatedly publishing `1` while already in `ALARM` may not generate another notification.
- Check SNS topic policy permits the CloudWatch service principal to publish from your AWS account.
- Confirm the alarm and SNS topic are both in **us-east-2**.

## Recover after a drill

- Wait until a new 60-second CloudWatch period, then invoke Lambda with `{}`.
- If the real bucket is compliant, metric value `0` should return the alarm to `OK` after evaluation.
- If not compliant, it correctly remains in alarm. Do not hide actual findings.

## Access boundaries

- Lambda role can **read three bucket security settings only** for one named bucket, write metric data only to the project namespace, and write its own CloudWatch logs.
- The scheduler can only invoke the monitoring Lambda.
- The monitor never writes S3 objects, edits public access settings, or remediates findings automatically.

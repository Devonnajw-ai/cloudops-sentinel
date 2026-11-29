# Acceptance tests — working AWS infrastructure, not a mockup

Every test below is **UNVERIFIED in the user's AWS account** until screenshots/logs demonstrate its outcome. Local unit tests have been run successfully, but they are a separate kind of evidence.

## Record these five items

| Test | Live AWS acceptance criterion | Evidence to capture |
| --- | --- | --- |
| T1: Stack | CloudFormation shows `CREATE_COMPLETE` | Stack resources + Outputs; redact account IDs |
| T2: Healthy read-only audit | Invoke Lambda with `{}` and get `PASS` / zero findings for a correctly configured bucket | Lambda test result and CloudWatch Logs JSON |
| T3: Monitoring metric | CloudWatch finds `CloudOpsSentinel/S3Security → FindingCount` with BucketName dimension | Metric plot or data point |
| T4: Safe simulated incident | Invoke Lambda with `{"mode":"simulate_alert"}`; report says `simulation:true`, has `SIMULATED_INCIDENT`, and `FindingCount >= 1` | Lambda output + CloudWatch alarm `ALARM` history |
| T5: Email delivery and recovery | Confirm SNS subscription, receive real CloudWatch `ALARM` email; invoke `{}` again after at least one minute to publish 0, verify alarm returns `OK` | Redacted email + CloudWatch alarm history |

If the existing bucket is already noncompliant, T2 should report a real finding and `ATTENTION`; **do not misrepresent that as failure of the monitoring system.** Never turn off S3 security settings just to force an alarm.

## Manual end-to-end test, using the AWS Console

1. After `CREATE_COMPLETE`, check **SNS → Subscriptions** in `us-east-2`. Your email subscription must show **Confirmed**, not **Pending confirmation**.
2. Open **AWS Lambda → Functions → `cloudops-sentinel-s3-auditor`** (or the actual name in CloudFormation Outputs).
3. Use the **Test** tab, create a test event named `healthy-audit` with exactly `{}`. Click **Test**. Review response and CloudWatch log. A private bucket configured with all four Block Public Access flags, encryption, and nonpublic policy should show `status: PASS`.
4. Open **CloudWatch → Metrics → All metrics → Custom namespaces → `CloudOpsSentinel/S3Security`**. Locate `FindingCount` for your bucket. Confirm an actual data point.
5. Back in Lambda, create test event named `safe-incident-drill` with:

```json
{"mode":"simulate_alert"}
```

6. Click **Test**. Review the result for `simulation: true` and `SIMULATED_INCIDENT`. The function does not alter S3 security.
7. Open **CloudWatch → Alarms → All alarms**. Locate the alarm name from the stack Outputs. Inspect metric and **History** for transition to `ALARM`. CloudWatch evaluates 60-second periods, so the state transition need not be immediate.
8. Confirm the actual **AWS CloudWatch Alarm** email arrived via SNS. Check spam if needed.
9. After the simulated metric’s **60-second CloudWatch period has ended**, invoke the Lambda again with `{}`. Inspect the latest metric (0 when bucket checks pass) and allow for alarm-evaluation delay before verifying it returns to `OK`. If the bucket has actual findings, it may legitimately stay in `ALARM`.
10. Capture redacted screenshots only after verifying the actual outputs. Replace the status line in `README.md` with the date and exact verified steps.

## Diagnostic tests

- **Missing SNS confirmation:** An alarm may activate but no email arrives; confirm the subscription and inspect topic policy.
- **S3 `AccessDenied`:** The audit returns `UNKNOWN` and issues a finding instead of claiming the bucket is secure. Check IAM actions and target bucket name.
- **CloudWatch metric not present:** Inspect Lambda CloudWatch Logs for a `PutMetricData` error. Verify `cloudwatch:namespace` and account region.
- **Alarm `INSUFFICIENT_DATA`:** Invoke Lambda and inspect the metric's most recent timestamp; new custom metrics need data points.
- **Synthetic alarm didn't change state:** If the alarm was already `ALARM` it won't send another transition email until reset; ensure a healthy result and an `OK` transition first. Check CloudWatch period/window.

### Pass/fail rule

The project earns **AWS end-to-end verified** only after **T1 through T5** succeed with actual AWS resources. Local unit tests and a screenshot of a README badge are *not* substitutes.

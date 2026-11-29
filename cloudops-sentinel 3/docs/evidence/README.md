# Live AWS deployment evidence — pending

Do not store credentials or sensitive account details in this directory. When the actual AWS account accepts deployment, add redacted evidence for:

1. CloudFormation `CREATE_COMPLETE` plus 9 resources.
2. Lambda `{}` invocation and JSON security findings.
3. CloudWatch `FindingCount` metric.
4. Lambda `{ "mode": "simulate_alert" }` invocation.
5. CloudWatch `ALARM` state and real SNS notification email.
6. Alarm recovery to `OK` after a healthy event.

No evidence has been uploaded yet. Do not describe these as completed until they are.

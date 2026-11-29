# CloudOps Sentinel

CloudOps Sentinel is an AWS monitoring project deployed with CloudFormation in
US East (Ohio). It uses Python and AWS Lambda to run hourly, read-only security
checks on an S3 bucket.

## Live audit results

A live AWS audit returned `PASS` with `finding_count: 0`.

| Check | Result |
| --- | --- |
| S3 Block Public Access | Passed |
| Bucket policy | No bucket policy was present |
| Default encryption | Passed |

## Alert and recovery test

1. I simulated a finding without changing the S3 bucket.
2. CloudWatch changed from `OK` to `ALARM`, and I received the SNS alert email.
3. I reran the normal audit, confirmed zero findings, and verified in
   CloudWatch history that the alarm returned to `OK`.

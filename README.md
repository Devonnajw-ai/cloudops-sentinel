AWS monitoring project that runs hourly, read-only S3 security checks with Python and Lambda. Deployed with CloudFormation and verified end to end through a simulated finding, a CloudWatch alarm, SNS email delivery, and alarm recovery.
{
    "bucket": "devonna-cloud-portfolio-2026",
    "checked_at_utc": "2026-11-29T02:35:57.771129+00:00",
    "checks": {
        "block_public_access": "PASS",
        "bucket_policy_not_public": "PASS_NO_POLICY",
        "default_encryption": "PASS"
    },
    "finding_count": 0,
    "findings": [],
    "simulation": false,
    "status": "PASS"
}
The bucket’s public-access and encryption settings and found zero issues in the checks it ran. I also tested the alert separately and verified that the email arrived and the alarm recovered.”

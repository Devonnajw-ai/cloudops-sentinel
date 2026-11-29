AWS monitoring project that runs hourly, read-only S3 security checks with Python and Lambda. Deployed with CloudFormation and verified end to end through a simulated finding, a CloudWatch alarm, SNS email delivery, and alarm recovery.

The bucket’s public-access and encryption settings and found zero issues in the checks it ran. I also tested the alert separately and verified that the email arrived and the alarm recovered.”

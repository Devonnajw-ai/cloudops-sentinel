"""CloudOps Sentinel: read-only S3 posture audit and operational telemetry.

This module intentionally never changes the target bucket. A simulated alert
changes the emitted METRIC ONLY, allowing a safe incident demonstration.
"""
import json
import os
from datetime import datetime, timezone

NAMESPACE = "CloudOpsSentinel/S3Security"
METRIC = "FindingCount"
PUBLIC_ACCESS_FLAGS = (
    "BlockPublicAcls",
    "IgnorePublicAcls",
    "BlockPublicPolicy",
    "RestrictPublicBuckets",
)
ALLOWED_ENCRYPTION = {"AES256", "aws:kms", "aws:kms:dsse"}


def error_code(exception):
    """Retrieve an AWS-style error code without requiring botocore locally."""
    response = getattr(exception, "response", {})
    if isinstance(response, dict):
        return response.get("Error", {}).get("Code", type(exception).__name__)
    return type(exception).__name__


def finding(code, severity, message):
    return {"code": code, "severity": severity, "message": message}


def audit_bucket(s3, bucket_name):
    """Audit three bucket controls; mark failed checks as unknown, never pass."""
    findings = []
    checks = {}

    # Control 1: all four bucket-level Block Public Access switches.
    try:
        config = s3.get_public_access_block(Bucket=bucket_name)["PublicAccessBlockConfiguration"]
        disabled_flags = [name for name in PUBLIC_ACCESS_FLAGS if config.get(name) is not True]
        if disabled_flags:
            checks["block_public_access"] = "FAIL"
            findings.append(finding(
                "PUBLIC_ACCESS_BLOCK_INCOMPLETE", "HIGH",
                "Bucket-level Block Public Access flags not enabled: " + ", ".join(disabled_flags),
            ))
        else:
            checks["block_public_access"] = "PASS"
    except Exception as exc:
        code = error_code(exc)
        checks["block_public_access"] = "UNKNOWN" if code != "NoSuchPublicAccessBlockConfiguration" else "FAIL"
        findings.append(finding(
            "PUBLIC_ACCESS_BLOCK_MISSING" if code == "NoSuchPublicAccessBlockConfiguration" else "PUBLIC_ACCESS_CHECK_ERROR",
            "HIGH" if code == "NoSuchPublicAccessBlockConfiguration" else "UNKNOWN",
            "Unable to confirm Block Public Access; AWS response: " + code,
        ))

    # Control 2: bucket default-encryption configuration (S3 also encrypts
    # objects by default; no rule alone does not prove objects are plaintext).
    try:
        data = s3.get_bucket_encryption(Bucket=bucket_name)
        rules = data.get("ServerSideEncryptionConfiguration", {}).get("Rules", [])
        algorithms = [r.get("ApplyServerSideEncryptionByDefault", {}).get("SSEAlgorithm") for r in rules]
        if any(a in ALLOWED_ENCRYPTION for a in algorithms):
            checks["default_encryption"] = "PASS"
        else:
            checks["default_encryption"] = "FAIL"
            findings.append(finding(
                "ENCRYPTION_CONFIGURATION_UNEXPECTED", "MEDIUM",
                "The bucket's default encryption configuration could not be validated.",
            ))
    except Exception as exc:
        code = error_code(exc)
        checks["default_encryption"] = "UNKNOWN"
        findings.append(finding(
            "ENCRYPTION_CHECK_ERROR", "UNKNOWN",
            "Cannot confirm default encryption configuration; AWS response: " + code,
        ))

    # Control 3: S3's assessment of bucket policy public exposure.
    try:
        status = s3.get_bucket_policy_status(Bucket=bucket_name).get("PolicyStatus", {})
        if status.get("IsPublic") is True:
            checks["bucket_policy_not_public"] = "FAIL"
            findings.append(finding(
                "BUCKET_POLICY_PUBLIC", "HIGH",
                "S3 reports the bucket policy as public. Review it without loosening restrictions.",
            ))
        elif status.get("IsPublic") is False:
            checks["bucket_policy_not_public"] = "PASS"
        else:
            checks["bucket_policy_not_public"] = "UNKNOWN"
            findings.append(finding("POLICY_STATUS_UNKNOWN", "UNKNOWN", "S3 policy status was not explicit."))
    except Exception as exc:
        code = error_code(exc)
        if code == "NoSuchBucketPolicy":
            # An absent bucket policy does not, by itself, grant public access.
            checks["bucket_policy_not_public"] = "PASS_NO_POLICY"
        else:
            checks["bucket_policy_not_public"] = "UNKNOWN"
            findings.append(finding(
                "BUCKET_POLICY_CHECK_ERROR", "UNKNOWN",
                "Cannot assess bucket policy; AWS response: " + code,
            ))

    return {"bucket": bucket_name, "checks": checks, "findings": findings}


def run_monitor(s3, cloudwatch, bucket_name, simulate_alert=False):
    report = audit_bucket(s3, bucket_name)
    if simulate_alert:
        report["findings"].append(finding(
            "SIMULATED_INCIDENT", "SIMULATED",
            "Synthetic finding for alert-pipeline testing; the bucket was not modified.",
        ))
    report["finding_count"] = len(report["findings"])
    report["simulation"] = bool(simulate_alert)
    report["status"] = "ATTENTION" if report["finding_count"] else "PASS"
    report["checked_at_utc"] = datetime.now(timezone.utc).isoformat()

    # Emit an actual CloudWatch custom metric; CloudWatch evaluates the alarm.
    cloudwatch.put_metric_data(
        Namespace=NAMESPACE,
        MetricData=[{
            "MetricName": METRIC,
            "Dimensions": [{"Name": "BucketName", "Value": bucket_name}],
            "Value": report["finding_count"],
            "Unit": "Count",
        }],
    )
    print(json.dumps(report, sort_keys=True))  # Structured CloudWatch Logs record.
    return report


def lambda_handler(event, context):
    """Lambda entry point. Events: {} or {'mode': 'simulate_alert'}."""
    import boto3  # bundled into AWS Python Lambda runtime; not needed for local unit tests

    bucket_name = os.environ["TARGET_BUCKET_NAME"]
    if not isinstance(event, dict):
        raise ValueError("Expected an event object")
    mode = event.get("mode", "audit")
    if mode not in ("audit", "simulate_alert"):
        raise ValueError("Unsupported mode; use audit or simulate_alert")
    return run_monitor(
        boto3.client("s3"), boto3.client("cloudwatch"), bucket_name,
        simulate_alert=(mode == "simulate_alert"),
    )

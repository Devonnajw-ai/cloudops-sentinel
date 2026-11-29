import contextlib
import io
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import index as app


class AwsFailure(Exception):
    def __init__(self, code):
        self.response = {'Error': {'Code': code}}
        super().__init__(code)


class FakeS3:
    def __init__(self, flags=None, encryption='AES256', policy_public=False, failures=None):
        self.flags = flags if flags is not None else dict.fromkeys(app.PUBLIC_ACCESS_FLAGS, True)
        self.encryption = encryption
        self.policy_public = policy_public
        self.failures = failures or {}
        self.calls = []

    def _check(self, operation, kwargs):
        self.calls.append((operation, kwargs))
        if operation in self.failures:
            raise AwsFailure(self.failures[operation])

    def get_public_access_block(self, **kwargs):
        self._check('block', kwargs)
        return {'PublicAccessBlockConfiguration': self.flags}

    def get_bucket_encryption(self, **kwargs):
        self._check('encryption', kwargs)
        return {'ServerSideEncryptionConfiguration': {'Rules': [
            {'ApplyServerSideEncryptionByDefault': {'SSEAlgorithm': self.encryption}}
        ]}}

    def get_bucket_policy_status(self, **kwargs):
        self._check('policy', kwargs)
        return {'PolicyStatus': {'IsPublic': self.policy_public}}


class FakeCloudWatch:
    def __init__(self):
        self.calls = []

    def put_metric_data(self, **kwargs):
        self.calls.append(kwargs)


class BucketAuditTests(unittest.TestCase):
    def setUp(self):
        self.bucket = 'private-example-bucket'

    def audit(self, s3=None):
        return app.audit_bucket(s3 or FakeS3(), self.bucket)

    def test_healthy_bucket_has_no_findings(self):
        report = self.audit()
        self.assertEqual(report['findings'], [])
        self.assertTrue(all(s == 'PASS' for s in report['checks'].values()))

    def test_one_public_access_flag_disabled(self):
        flags = dict.fromkeys(app.PUBLIC_ACCESS_FLAGS, True)
        flags['BlockPublicPolicy'] = False
        report = self.audit(FakeS3(flags=flags))
        self.assertIn('PUBLIC_ACCESS_BLOCK_INCOMPLETE', [f['code'] for f in report['findings']])

    def test_all_four_public_access_flags_checked(self):
        for flag in app.PUBLIC_ACCESS_FLAGS:
            with self.subTest(flag=flag):
                flags = dict.fromkeys(app.PUBLIC_ACCESS_FLAGS, True)
                flags[flag] = False
                self.assertEqual(self.audit(FakeS3(flags=flags))['checks']['block_public_access'], 'FAIL')

    def test_missing_block_configuration_is_finding(self):
        report = self.audit(FakeS3(failures={'block': 'NoSuchPublicAccessBlockConfiguration'}))
        self.assertEqual(report['checks']['block_public_access'], 'FAIL')

    def test_access_denied_does_not_claim_compliance(self):
        report = self.audit(FakeS3(failures={'block': 'AccessDenied'}))
        self.assertEqual(report['checks']['block_public_access'], 'UNKNOWN')
        self.assertEqual(len(report['findings']), 1)

    def test_sse_s3_accepted(self):
        self.assertEqual(self.audit(FakeS3(encryption='AES256'))['checks']['default_encryption'], 'PASS')

    def test_kms_accepted(self):
        self.assertEqual(self.audit(FakeS3(encryption='aws:kms'))['checks']['default_encryption'], 'PASS')

    def test_unexpected_encryption_configuration_reported(self):
        report = self.audit(FakeS3(encryption='something-else'))
        self.assertEqual(report['checks']['default_encryption'], 'FAIL')

    def test_encryption_access_error_reported(self):
        report = self.audit(FakeS3(failures={'encryption': 'AccessDenied'}))
        self.assertEqual(report['checks']['default_encryption'], 'UNKNOWN')

    def test_public_policy_reported(self):
        report = self.audit(FakeS3(policy_public=True))
        self.assertIn('BUCKET_POLICY_PUBLIC', [f['code'] for f in report['findings']])

    def test_no_bucket_policy_is_safe_not_unknown(self):
        report = self.audit(FakeS3(failures={'policy': 'NoSuchBucketPolicy'}))
        self.assertEqual(report['checks']['bucket_policy_not_public'], 'PASS_NO_POLICY')
        self.assertEqual(report['findings'], [])

    def test_policy_read_failure_is_a_finding(self):
        report = self.audit(FakeS3(failures={'policy': 'AccessDenied'}))
        self.assertEqual(report['checks']['bucket_policy_not_public'], 'UNKNOWN')

    def test_calls_target_only_configured_bucket(self):
        s3 = FakeS3()
        self.audit(s3)
        self.assertEqual(len(s3.calls), 3)
        for _, params in s3.calls:
            self.assertEqual(params['Bucket'], self.bucket)

    def test_safe_audit_emits_zero_metric(self):
        watch = FakeCloudWatch()
        with contextlib.redirect_stdout(io.StringIO()):
            report = app.run_monitor(FakeS3(), watch, self.bucket)
        self.assertEqual(report['finding_count'], 0)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(watch.calls[0]['MetricData'][0]['Value'], 0)
        self.assertEqual(watch.calls[0]['Namespace'], app.NAMESPACE)

    def test_simulation_emits_positive_metric_without_modifying_bucket(self):
        s3 = FakeS3()
        watch = FakeCloudWatch()
        with contextlib.redirect_stdout(io.StringIO()):
            report = app.run_monitor(s3, watch, self.bucket, simulate_alert=True)
        self.assertEqual(report['finding_count'], 1)
        self.assertTrue(report['simulation'])
        self.assertEqual(watch.calls[0]['MetricData'][0]['Value'], 1)
        self.assertIn('SIMULATED_INCIDENT', [f['code'] for f in report['findings']])
        self.assertFalse(any(name.startswith('put_') for name, _ in s3.calls))

    def test_log_is_json_with_structured_finding(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            app.run_monitor(FakeS3(policy_public=True), FakeCloudWatch(), self.bucket)
        import json
        record = json.loads(out.getvalue())
        self.assertEqual(record['status'], 'ATTENTION')
        self.assertTrue(record['checked_at_utc'].endswith('+00:00'))

    def test_invalid_handler_mode_rejected(self):
        with patch.dict('os.environ', {'TARGET_BUCKET_NAME': self.bucket}):
            fake_boto3 = types.SimpleNamespace(client=lambda name: None)
            with patch.dict(sys.modules, {'boto3': fake_boto3}):
                with self.assertRaises(ValueError):
                    app.lambda_handler({'mode': 'delete_bucket'}, None)

    def test_handler_uses_env_and_publishes_metric(self):
        s3, watch = FakeS3(), FakeCloudWatch()
        fake_boto3 = types.SimpleNamespace(client=lambda name: s3 if name == 's3' else watch)
        with patch.dict('os.environ', {'TARGET_BUCKET_NAME': self.bucket}):
            with patch.dict(sys.modules, {'boto3': fake_boto3}):
                with contextlib.redirect_stdout(io.StringIO()):
                    result = app.lambda_handler({'mode': 'audit'}, None)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(watch.calls[0]['MetricData'][0]['Dimensions'][0]['Value'], self.bucket)

    def test_bad_event_type_rejected(self):
        with patch.dict('os.environ', {'TARGET_BUCKET_NAME': self.bucket}):
            with patch.dict(sys.modules, {'boto3': types.SimpleNamespace(client=lambda name: None)}):
                with self.assertRaises(ValueError):
                    app.lambda_handler('hello', None)

    def test_template_matches_checked_in_source(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        from build_template import render
        self.assertEqual((ROOT / 'cloudformation.yaml').read_text(encoding='utf-8'), render())


if __name__ == '__main__':
    unittest.main()

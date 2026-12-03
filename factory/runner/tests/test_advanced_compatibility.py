"""Named pre-advanced characterization gate; reuse the maintained legacy fixtures.

Run this module explicitly before advanced changes. References are deliberate:
legacy evidence and fixture definitions remain in their original locations.
"""
import subprocess
import unittest
from pathlib import Path


LEGACY_CASES = (
    'test_adapters.GitHubContract.test_nonowner_and_ambiguous_approval',
    'test_questions.Questions.test_answer_cannot_be_initial_approval',
    'test_questions.Questions.test_concurrent_consumption_and_immutable_continuation',
    'test_recovery.Recovery.test_retry_failure_comment_must_match_durable_body_and_identity',
    'test_cancellation.Cancellation.test_cancellation_observed_after_agent_prevents_push',
    'test_recovery.Recovery.test_unknown_push_outage_cannot_release',
    'test_recovery.Recovery.test_api_restart_lost_acceptance_and_result_remain_stable',
)


class HistoricalMarkers(unittest.TestCase):
    def test_v1_and_v2_tracking_interpretation(self):
        root = Path(__file__).resolve().parents[3]
        for script in ('check-tracking.cjs', 'check-runner-review.cjs'):
            with self.subTest(script=script):
                result = subprocess.run(
                    ['node', str(root / 'factory/tests' / script)], cwd=root,
                    capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


def load_tests(loader, tests, pattern):
    suite = unittest.TestSuite(loader.loadTestsFromName(name) for name in LEGACY_CASES)
    suite.addTests(loader.loadTestsFromTestCase(HistoricalMarkers))
    return suite

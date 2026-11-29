import sys
import unittest
from pathlib import Path
from unittest.mock import patch

# Make the project root importable when running the tests from any folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import diagnostics  # noqa: E402


class NormalizeHostTests(unittest.TestCase):
    def test_strips_scheme_path_and_port(self):
        self.assertEqual(
            diagnostics.normalize_host("https://Amazon.com/path"), "amazon.com"
        )
        self.assertEqual(diagnostics.normalize_host("amazon.com:443"), "amazon.com")

    def test_empty_input_uses_default(self):
        self.assertEqual(
            diagnostics.normalize_host("", default="google.com"), "google.com"
        )

    def test_rejects_invalid_hostname(self):
        with self.assertRaises(ValueError):
            diagnostics.normalize_host("bad host!")


class SmartDiagnosisTests(unittest.TestCase):
    def diagnose(self, reachable, resolved, https_open):
        with patch("diagnostics.ping_test", return_value={"Reachable": reachable}), \
             patch("diagnostics.dns_test", return_value={"Resolved": resolved}), \
             patch("diagnostics.port_test", return_value={"Open": https_open}):
            return diagnostics.smart_network_diagnosis("example.com")

    def test_dns_failure(self):
        result = self.diagnose(reachable=True, resolved=False, https_open=True)
        self.assertIn("DNS resolution failed", result["Diagnosis"])

    def test_ping_blocked_but_https_open(self):
        result = self.diagnose(reachable=False, resolved=True, https_open=True)
        self.assertIn("blocks ICMP", result["Recommended Action"])

    def test_ping_ok_but_https_closed(self):
        result = self.diagnose(reachable=True, resolved=True, https_open=False)
        self.assertIn("port 443 is closed", result["Diagnosis"])

    def test_everything_working(self):
        result = self.diagnose(reachable=True, resolved=True, https_open=True)
        self.assertIn("No immediate network issue", result["Recommended Action"])

    def test_nothing_responds(self):
        result = self.diagnose(reachable=False, resolved=True, https_open=False)
        self.assertIn("connectivity checks were unsuccessful", result["Diagnosis"])


if __name__ == "__main__":
    unittest.main()
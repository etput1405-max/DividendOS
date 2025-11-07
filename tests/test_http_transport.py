import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError

from dividendos.data import http_transport


class WindowsTransportSourceTests(unittest.TestCase):
    def test_windows_transport_preserves_response_bytes(self):
        script = http_transport._POWERSHELL_SCRIPT
        self.assertIn("GetResponseStream", script)
        self.assertIn("CopyTo($memory)", script)
        self.assertIn("$memory.ToArray()", script)
        self.assertIn("DIVIDENDOS_HTTP_STATUS:", script)
        self.assertNotIn("GetBytes([string]$response.Content)", script)

    def test_windows_http_status_is_preserved_without_secret_url(self):
        completed = SimpleNamespace(
            returncode=23,
            stdout=b"",
            stderr=b"DIVIDENDOS_HTTP_STATUS:403",
        )
        with (
            patch.object(http_transport.os, "name", "nt"),
            patch.object(http_transport.subprocess, "run", return_value=completed),
            self.assertRaises(HTTPError) as raised,
        ):
            http_transport.windows_trust_https_transport(
                "https://example.invalid/?Subscription-Key=secret",
                {},
                1,
            )

        self.assertEqual(raised.exception.code, 403)
        self.assertNotIn("secret", str(raised.exception))


if __name__ == "__main__":
    unittest.main()

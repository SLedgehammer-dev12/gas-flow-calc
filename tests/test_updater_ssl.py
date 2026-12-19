import os
import ssl
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError

import updater
from updater import Updater


class _FakeDownloadResp:
    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class TestUpdaterSSLErrorHandling(unittest.TestCase):
    def test_ssl_certificate_error_is_formatted_clearly(self):
        instance = Updater()
        error = URLError(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))
        message = instance._format_request_error(error)

        self.assertIn("SSL", message)
        self.assertIn("Python/OpenSSL", message)

    def test_missing_ssl_runtime_is_reported_cleanly(self):
        updater.ssl = None
        try:
            instance = Updater()
            message = instance._format_request_error(RuntimeError("No module named '_ssl'"))
            self.assertIn("Python SSL", message)
            self.assertTrue(instance._is_ssl_verification_error(URLError(RuntimeError("No module named '_ssl'"))))
        finally:
            import ssl as ssl_module
            updater.ssl = ssl_module

    def test_urlopen_download_verifies_sha256_and_deletes_tampered_file(self):
        instance = Updater()
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "update.zip")
            asset_info = {
                "name": "update.zip",
                "browser_download_url": "https://github.com/org/repo/releases/download/v1.0/update.zip",
                "expected_sha256": "0" * 64,
            }
            with patch.object(instance, "get_latest_asset_info", return_value=asset_info), \
                 patch("updater.urlopen", return_value=_FakeDownloadResp(b"tampered-bytes")):
                with self.assertRaises(RuntimeError):
                    instance.download_latest_asset(destination_path=dest)
            self.assertFalse(os.path.exists(dest))

    def test_validate_github_url_rejects_unsafe_urls(self):
        for bad_url in [
            "http://github.com/org/repo/releases/download/v1/a.zip",
            "file:///etc/passwd",
            "https://evil.example.com/a.zip",
            "-o /tmp/pwn",
        ]:
            with self.assertRaises(RuntimeError):
                Updater._validate_github_url(bad_url)

    def test_curl_fetch_uses_hardened_flags_and_stdin_headers(self):
        instance = Updater()
        instance.github_token = "secret-token-value"
        mock_res = MagicMock(stdout="{}")
        with patch("updater.subprocess.run", return_value=mock_res) as mock_run:
            instance._curl_fetch_text("https://api.github.com/repos/org/repo/releases/latest", timeout=10)
        cmd = mock_run.call_args[0][0]
        kwargs = mock_run.call_args[1]
        self.assertIn("--fail", cmd)
        self.assertIn("--proto", cmd)
        self.assertIn("=https", cmd)
        self.assertIn("--", cmd)
        self.assertNotIn("secret-token-value", " ".join(cmd))
        self.assertIn("secret-token-value", kwargs.get("input", ""))

    def test_token_obfuscation_round_trip_and_legacy_xor(self):
        self.assertEqual(updater._obfuscate_token(""), "")
        self.assertEqual(updater._deobfuscate_token(""), "")

        token = "ghp_testToken123456789"
        obf = updater._obfuscate_token(token)
        self.assertNotEqual(obf, token)
        self.assertEqual(updater._deobfuscate_token(obf), token)

        # Legacy single-byte XOR fallback compatibility
        xor_hex = bytes(b ^ updater.TOKEN_OBFUSCATION_KEY for b in token.encode("utf-8")).hex()
        self.assertEqual(updater._deobfuscate_token(xor_hex), token)

    def test_get_selected_release_asset_priority_and_empty(self):
        instance = Updater()
        self.assertIsNone(instance._get_selected_release_asset([]))

        assets = [
            {"name": "GasFlowCalc-v6.7.zip"},
            {"name": "GasFlowCalc-v6.7.exe"},
            {"name": "GasFlowCalc-v6.7.dmg"},
            {"name": "notes.txt"},
        ]
        with patch("updater.sys.platform", "win32"):
            chosen_win = instance._get_selected_release_asset(assets)
            self.assertEqual(chosen_win["name"], "GasFlowCalc-v6.7.exe")

        with patch("updater.sys.platform", "darwin"):
            chosen_mac = instance._get_selected_release_asset(assets)
            self.assertEqual(chosen_mac["name"], "GasFlowCalc-v6.7.dmg")

        zip_only = [{"name": "GasFlowCalc-v6.7.zip"}, {"name": "notes.txt"}]
        self.assertEqual(instance._get_selected_release_asset(zip_only)["name"], "GasFlowCalc-v6.7.zip")

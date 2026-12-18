"""Tests for OmaDeck local CA and TLS certificate generation."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_voice.mobile_bridge import (
    _ensure_tls,
    _ca_valid,
    _cert_valid,
)


class TlsCertificateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which("openssl"):
            raise unittest.SkipTest("openssl command not available")

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.temp_dir)
        # The leaf names this machine's own addresses too; keep the runner's
        # out of it so every test sees the same certificate.
        patcher = mock.patch("omarchy_voice.mobile_bridge._local_ipv4s",
                             return_value=[], create=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_ca_and_leaf_generation_with_name_constraints_verifies_ok(self):
        with mock.patch("omarchy_voice.mobile_bridge.CONFIG_DIR", self.config_dir), \
             mock.patch("omarchy_voice.mobile_bridge.CA_CERT_FILE", self.config_dir / "ca.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_KEY_FILE", self.config_dir / "ca.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_DER_FILE", self.config_dir / "ca.der"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_FILE", self.config_dir / "mobile.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.KEY_FILE", self.config_dir / "mobile.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_HOST_FILE", self.config_dir / "mobile.host"):

            # Issue for private IPv4
            tls = _ensure_tls("192.168.1.50")
            self.assertIsNotNone(tls)
            cert_file, key_file = tls
            self.assertTrue(cert_file.exists())
            self.assertTrue(key_file.exists())

            ca_file = self.config_dir / "ca.pem"
            self.assertTrue(ca_file.exists())
            self.assertTrue(_ca_valid(ca_file))

            # Verify leaf against CA using OpenSSL
            res = subprocess.run(
                ["openssl", "verify", "-CAfile", str(ca_file), str(cert_file)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, f"OpenSSL verify failed: {res.stderr}")
            self.assertIn("OK", res.stdout)

            # Check SAN contents
            res_text = subprocess.run(
                ["openssl", "x509", "-text", "-noout", "-in", str(cert_file)],
                capture_output=True,
                text=True,
            )
            self.assertIn("DNS:localhost", res_text.stdout)
            self.assertIn("IP Address:127.0.0.1", res_text.stdout)
            self.assertIn("IP Address:192.168.1.50", res_text.stdout)

    def test_leaf_generation_for_tailscale_dns_and_ipv6(self):
        with mock.patch("omarchy_voice.mobile_bridge.CONFIG_DIR", self.config_dir), \
             mock.patch("omarchy_voice.mobile_bridge.CA_CERT_FILE", self.config_dir / "ca.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_KEY_FILE", self.config_dir / "ca.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_DER_FILE", self.config_dir / "ca.der"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_FILE", self.config_dir / "mobile.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.KEY_FILE", self.config_dir / "mobile.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_HOST_FILE", self.config_dir / "mobile.host"):

            ca_file = self.config_dir / "ca.pem"

            # Issue for tailscale host
            tls_ts = _ensure_tls("mydevice.ts.net")
            self.assertIsNotNone(tls_ts)
            res_ts = subprocess.run(
                ["openssl", "verify", "-CAfile", str(ca_file), str(tls_ts[0])],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ts.returncode, 0)
            self.assertIn("OK", res_ts.stdout)

            # Issue for IPv6 loopback
            tls_v6 = _ensure_tls("::1")
            self.assertIsNotNone(tls_v6)
            res_v6 = subprocess.run(
                ["openssl", "verify", "-CAfile", str(ca_file), str(tls_v6[0])],
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_v6.returncode, 0)
            self.assertIn("OK", res_v6.stdout)

    def test_a_start_before_wifi_keeps_the_lan_address_in_the_leaf(self):
        # At boot the service can start before Wi-Fi is up and see only the
        # Tailscale address. The installed app on the phone still opens the
        # LAN address, so the leaf has to go on naming it.
        lan, tailnet = "192.168.1.50", "100.101.102.103"
        with mock.patch("omarchy_voice.mobile_bridge.CONFIG_DIR", self.config_dir), \
             mock.patch("omarchy_voice.mobile_bridge.CA_CERT_FILE", self.config_dir / "ca.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_KEY_FILE", self.config_dir / "ca.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_DER_FILE", self.config_dir / "ca.der"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_FILE", self.config_dir / "mobile.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.KEY_FILE", self.config_dir / "mobile.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_HOST_FILE", self.config_dir / "mobile.host"):
            with mock.patch("omarchy_voice.mobile_bridge._local_ipv4s",
                            return_value=[lan, tailnet], create=True):
                _ensure_tls(lan)
            with mock.patch("omarchy_voice.mobile_bridge._local_ipv4s",
                            return_value=[tailnet], create=True):
                cert_file, _ = _ensure_tls(tailnet)

            text = subprocess.run(
                ["openssl", "x509", "-text", "-noout", "-in", str(cert_file)],
                capture_output=True, text=True,
            ).stdout
            self.assertIn(f"IP Address:{lan}", text)
            self.assertIn(f"IP Address:{tailnet}", text)
            verify = subprocess.run(
                ["openssl", "verify", "-CAfile", str(self.config_dir / "ca.pem"),
                 "-verify_ip", lan, str(cert_file)],
                capture_output=True, text=True,
            )
            self.assertEqual(verify.returncode, 0, verify.stderr)

    def test_a_ca_that_loses_its_key_says_phones_must_pair_again(self):
        import contextlib
        import io
        d = self.config_dir
        with mock.patch("omarchy_voice.mobile_bridge.CONFIG_DIR", d), \
             mock.patch("omarchy_voice.mobile_bridge.CA_CERT_FILE", d / "ca.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_KEY_FILE", d / "ca.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CA_DER_FILE", d / "ca.der"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_FILE", d / "mobile.pem"), \
             mock.patch("omarchy_voice.mobile_bridge.KEY_FILE", d / "mobile.key"), \
             mock.patch("omarchy_voice.mobile_bridge.CERT_HOST_FILE", d / "mobile.host"), \
             mock.patch("omarchy_voice.mobile_bridge.write_log"):
            first = io.StringIO()
            with contextlib.redirect_stdout(first):
                self.assertIsNotNone(_ensure_tls("192.168.1.50"))
            self.assertNotIn("pair them again", first.getvalue())

            (d / "ca.key").unlink()
            second = io.StringIO()
            with contextlib.redirect_stdout(second):
                self.assertIsNotNone(_ensure_tls("192.168.1.50"))
            self.assertIn("pair them again", second.getvalue())


if __name__ == "__main__":
    unittest.main()

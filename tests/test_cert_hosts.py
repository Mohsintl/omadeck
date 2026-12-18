"""The leaf certificate names every address the phone may use."""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_voice import mobile_bridge as mb  # noqa: E402


class CertHostsTests(unittest.TestCase):
    def test_all_interfaces_are_named(self):
        with mock.patch.object(mb, "_local_ipv4s", return_value=["192.168.2.193", "100.114.169.101"]):
            self.assertEqual(mb._cert_hosts("192.168.2.193", []),
                             ["192.168.2.193", "100.114.169.101"])

    def test_a_boot_before_wifi_keeps_the_lan_address(self):
        # Only Tailscale is up yet; the phone's app still opens the LAN address.
        with mock.patch.object(mb, "_local_ipv4s", return_value=["100.114.169.101"]):
            hosts = mb._cert_hosts("100.114.169.101", ["192.168.2.193", "100.114.169.101"])
        self.assertIn("192.168.2.193", hosts)
        self.assertLessEqual(set(hosts), {"192.168.2.193", "100.114.169.101"})

    def test_addresses_the_ca_may_not_name_are_left_out(self):
        with mock.patch.object(mb, "_local_ipv4s", return_value=["8.8.8.8", "169.254.1.2", "10.0.0.5"]):
            self.assertEqual(mb._cert_hosts("10.0.0.5", ["not-an-ip", "2003::1"]), ["10.0.0.5"])

    def test_the_list_is_capped(self):
        many = [f"10.0.0.{i}" for i in range(1, 20)]
        with mock.patch.object(mb, "_local_ipv4s", return_value=[]):
            self.assertEqual(len(mb._cert_hosts("10.0.0.1", many)), mb._CERT_MAX_HOSTS)


if __name__ == "__main__":
    unittest.main()

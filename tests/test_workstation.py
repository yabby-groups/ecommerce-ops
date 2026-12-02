from contextlib import nullcontext
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ecommerce_ops import browser, browser_backup
from ecommerce_ops.local import ROOT


class BrowserPersistenceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.run = Path(temporary.name)
        for module in (browser, browser_backup):
            scope = patch.object(module, "RUN", self.run)
            scope.start()
            self.addCleanup(scope.stop)
        scope = patch.object(browser_backup, "lock", lambda _: nullcontext())
        scope.start()
        self.addCleanup(scope.stop)
        self.profile, _ = browser.paths("default")
        self.profile.mkdir(parents=True)
        (self.profile / "Preferences").write_text("original", encoding="utf-8")

    def test_profile_snapshot_and_restore(self):
        with patch.object(browser_backup.psutil, "process_iter", return_value=[]):
            snapshot = browser_backup.transfer("default")["backup"]
            prefs = self.profile / "Preferences"
            prefs.write_text("changed", encoding="utf-8")
            result = browser_backup.transfer("default", snapshot)
            self.assertEqual(prefs.read_text(encoding="utf-8"), "original")
            previous = self.profile.with_name(result["retained"])
            self.assertEqual((previous / "Preferences").read_text(encoding="utf-8"), "changed")
            (self.run / "browser/backups" / snapshot / "profile/Preferences").write_text("tampered")
            with self.assertRaisesRegex(ValueError, "checksum"):
                browser_backup.transfer("default", snapshot)

    def test_busy_profile_is_not_copied(self):
        with patch.object(browser_backup.psutil, "process_iter", return_value=[object()]), \
             patch.object(browser, "uses_profile", return_value=True):
            with self.assertRaisesRegex(RuntimeError, "Stop Chrome"):
                browser_backup.transfer("default")

    def test_fixed_port_collision_prevents_browser_launch(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            (self.run / "browser/debug-port").write_text(str(listener.getsockname()[1]))
            with patch.object(browser, "chrome_path", return_value=Path("/test/chrome")), \
                 patch.object(browser.psutil, "process_iter", return_value=[]), \
                 patch.object(browser.subprocess, "Popen") as launch:
                with self.assertRaisesRegex(RuntimeError, "already in use"):
                    browser._start("default")
                launch.assert_not_called()

    @unittest.skipIf(os.name == "nt", "Ubuntu bootstrap is a Bash command")
    def test_bootstrap_help_and_invalid_flag(self):
        command = ["bash", str(ROOT / "deploy/ubuntu/bootstrap.sh")]
        help_result = subprocess.run(command + ["--help"], check=True, capture_output=True, text=True)
        self.assertIn("--resume", help_result.stdout)
        invalid = subprocess.run(command + ["--invalid"], capture_output=True)
        self.assertEqual(invalid.returncode, 2)

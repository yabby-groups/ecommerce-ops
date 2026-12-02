import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ecommerce_ops import browser, configuration, db, local, platforms


class CoreTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(temporary) / "运营 测试"
        self.run_dir = root / ".runtime"
        self.settings = root / ".codex/config.toml"
        self.enterContext(patch.multiple(local, ROOT=root, RUN=self.run_dir))
        self.enterContext(patch.multiple(db, RUN=self.run_dir,
                                         DATABASE=self.run_dir / "database/operations.sqlite3"))
        self.enterContext(patch.multiple(configuration, ROOT=root, RUN=self.run_dir,
                                         SETTINGS=self.settings))
        self.enterContext(patch.object(browser, "RUN", self.run_dir))
        local.setup()

    def test_config_merge_and_rollback(self):
        self.settings.parent.mkdir()
        original = '[mcp_servers.other]\ncommand = "other"\n'
        self.settings.write_text(original, encoding="utf-8")
        configuration.configure()
        merged = self.settings.read_bytes()
        configuration.configure()
        self.assertEqual(self.settings.read_bytes(), merged)
        self.assertIn(b'[mcp_servers.other]', merged)
        configuration.rollback()
        self.assertEqual(self.settings.read_text(encoding="utf-8"), original)

    def test_config_conflict(self):
        self.settings.parent.mkdir()
        self.settings.write_text('[mcp_servers.ecommerce_ops_chrome]\ncommand = "foreign"\n')
        with self.assertRaises(ValueError):
            configuration.configure()

    def test_migrate_resume_backup(self):
        db.migrate()
        db.migrate()
        with db.connect() as connection:
            connection.execute("INSERT INTO stores VALUES ('s','test','42','default','CNY','Asia/Shanghai')")
            connection.execute("""INSERT INTO operation_tasks
                VALUES ('t','s','sku','publish','one SKU',2,'uncertain','read SKU',?)""", (local.now(),))
        self.assertEqual(db.resume("t")["state"], "reconcile")
        self.assertEqual(db.resume("t")["checkpoint"], "read SKU")
        db.transfer("copy.sqlite3")
        with db.connect() as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM operation_events").fetchone()[0], 1)
            connection.execute("UPDATE operation_tasks SET state='verified'")
        db.transfer("copy.sqlite3", restore=True)
        self.assertEqual(db.resume("t")["state"], "reconcile")

    def test_browser_args_and_handoff(self):
        profile, _ = browser.paths("shop-one")
        args = browser.arguments(Path("chrome"), profile)
        self.assertIn(f"--user-data-dir={profile}", args)
        self.assertIn("--remote-debugging-port=0", args)
        self.assertIn("--remote-debugging-address=127.0.0.1", args)
        self.assertFalse(any("headless" in arg for arg in args))
        browser.handoff("shop-one", True)
        self.assertTrue(browser.paused("shop-one"))
        browser.handoff("shop-one", False)
        self.assertFalse(browser.paused("shop-one"))
        with self.assertRaises(ValueError):
            browser.paths("../foreign")

    def test_stale_process_cannot_be_stopped(self):
        _, record = browser.paths("default")
        local.save(record, {"pid": os.getpid(), "created": 0})
        with self.assertRaisesRegex(RuntimeError, "identity"):
            browser.stop("default")

    def test_platform_adapter(self):
        root = self.settings.parent.parent
        (root / "platforms/local").mkdir(parents=True)
        template = platforms.ROOT / "platforms/template.toml"
        shutil.copyfile(template, root / "platforms/local/example.toml")
        with patch.object(platforms, "ROOT", root):
            self.assertEqual(platforms.load("example")["capabilities"]["orders"], "UNKNOWN")

    def test_permission_scope(self):
        approval = dict(scope="store:sku:publish", approved_by="human", consumed=None, expires="2099-01-01")
        self.assertTrue(db.permitted(1, "draft"))
        self.assertFalse(db.permitted(2, "store:sku:publish"))
        self.assertFalse(db.permitted(2, "other:sku:publish", approval))
        self.assertFalse(db.permitted(3, "store:sku:publish", approval))
        self.assertTrue(db.permitted(2, "store:sku:publish", approval))

    def test_sensitive_paths_ignored(self):
        paths = [".runtime/browser/profiles/default/Cookies", ".venv/bin/python",
                 "node_modules/package/index.js", "workspace/reports/private.md",
                 ".codex/config.toml", "platforms/local/test.toml", "secret.sqlite3"]
        repo = Path(__file__).resolve().parents[1]
        result = subprocess.run(["git", "check-ignore", *paths], cwd=repo,
                                check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout.splitlines(), paths)


if __name__ == "__main__":
    unittest.main()

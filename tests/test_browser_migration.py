import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ecommerce_ops import browser_attach, browser_migration as migration, db


class BrowserMigrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.imports = self.root / "imports"
        self.reports = self.root / "reports"
        self.target = self.root / "profile" / "Default"
        for path in (self.imports, self.reports, self.target):
            path.mkdir(parents=True)
        for name, value in {"ROOT": self.root, "IMPORTS": self.imports, "REPORTS": self.reports,
                            "lock": lambda _: nullcontext()}.items():
            override = patch.object(migration, name, value)
            override.start()
            self.addCleanup(override.stop)

    def test_source_paths(self):
        with patch.object(migration.sys, "platform", "darwin"):
            self.assertEqual(migration.system(), "macos")
            self.assertEqual(migration.chrome_directory().name, "Chrome")
        with patch.object(migration.sys, "platform", "win32"), patch.object(migration.os, "name", "nt"), \
             patch.object(migration, "Path", type(self.root)), \
             patch.dict(migration.os.environ, {"LOCALAPPDATA": str(self.root)}):
            self.assertEqual(migration.system(), "windows")
            self.assertEqual(migration.chrome_directory(), self.root / "Google/Chrome/User Data")
        with patch.object(migration.sys, "platform", "linux"), \
             patch.object(migration.os, "name", "posix"), patch.object(migration, "Path", type(self.root)), \
             patch.object(migration.platform, "freedesktop_os_release", return_value={"ID": "ubuntu"}), \
             patch.object(migration, "RUN", self.root), \
             patch.dict(migration.os.environ, {"XDG_CONFIG_HOME": str(self.root), "CHROME_CONFIG_HOME": "",
                                               "DISPLAY": ":10"}):
            self.assertEqual(migration.system(), "ubuntu-desktop")
            self.assertEqual(migration.chrome_directory(), self.root / "google-chrome")
            (self.root / "host").mkdir()
            (self.root / "host/mode").write_text("server")
            self.assertEqual(migration.system(), "ubuntu-server")

    def test_preview_confirm_and_retry(self):
        source = self.imports / "ops.html"
        source.write_text('<!DOCTYPE NETSCAPE-Bookmark-file-1><DL><p>'
                          '<DT><H3>Tools</H3><DL><p><DT><A HREF="https://a.example/">A</A>'
                          '<DT><A HREF="https://a.example/?token=test">Excluded</A></DL></DL>')
        before = source.read_bytes()
        (self.imports / "tabs.txt").write_text("https://a.example/\nhttps://b.example/\n")
        target = self.target / "Bookmarks"

        def simulate_chrome_bookmarks(*urls):
            target.write_text(json.dumps({"roots": {"bookmark_bar": {
                "children": [{"type": "url", "url": url} for url in urls]}}}))

        simulate_chrome_bookmarks("https://b.example/")
        previous = target.read_bytes()
        args = argparse.Namespace(profile="default", chrome_profile="Default", bookmarks="ops.html",
                                  tabs="tabs.txt", manifest=None, confirm=None)
        with patch.object(migration, "target_path", return_value=self.target), \
             patch.object(migration.browser, "endpoint", return_value=("http://127.0.0.1:1000", "Chrome/150")), \
             patch.object(migration.browser, "paused", return_value=True):
            preview = migration.import_data(args)
            self.assertEqual((preview["excluded"], preview["duplicates"]), (1, 2))
            self.assertEqual(preview["additions"], [(("bookmarks", "Tools"), "A", "https://a.example/")])
            with patch.object(migration, "atomic", side_effect=OSError("disk full")):
                args.confirm = preview["preview"]
                with self.assertRaises(OSError):
                    migration.import_data(args)
            staged = migration.import_data(args)
            html = (self.root / staged["bookmark_file"]).read_text()
            self.assertIn(staged["rollback_folder"], html)
            self.assertNotIn("token=test", html)
            self.assertEqual(target.read_bytes(), previous)
            self.assertEqual(source.read_bytes(), before)
            simulate_chrome_bookmarks("https://a.example/", "https://b.example/")
            with self.assertRaises(ValueError):
                migration.import_data(args)
            args.confirm = None
            self.assertEqual(migration.import_data(args)["additions"], [])

    def test_reject_sensitive_urls_and_unknown_manifest_fields(self):
        for value in ("file:///tmp/test", "https://u:p@host/", "https://host/#secret",
                      "https://host/?token=x", "javascript:alert(1)"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                migration.clean_url(value)
        (self.imports / "private.json").write_text('{"cookies":[]}')
        args = argparse.Namespace(bookmarks=None, tabs=None, manifest="private.json")
        with self.assertRaises(ValueError):
            migration.read_import(args)

    def test_attach_scope_redacts_unapproved_pages_and_fields(self):
        scope = browser_attach.AttachScope.__new__(browser_attach.AttachScope)
        scope.state = {"urls": ["https://a.example/"]}
        message = {"result": {"structuredContent": {"pages": [
            {"url": "https://a.example/", "id": 1, "title": "private shop"},
            {"url": "https://personal.example/", "id": 2},
        ]}, "content": []}}
        scope.response(message, "list_pages")
        self.assertEqual(message["result"]["structuredContent"], {"pages": [{"url": "https://a.example/", "id": 1}]})
        self.assertNotIn("private", json.dumps(message))
        self.assertIsNotNone(scope.check({"params": {"name": "list_network_requests"}}))

    def test_login_unknown_and_waiting(self):
        args = argparse.Namespace(store=None, profile="default", entry=None, state=None,
                                  tab=None, observed=False, permission=[])
        with patch.object(db, "DATABASE", self.root / "business.sqlite3"), \
             patch.object(db, "lock", lambda _: nullcontext()):
            db.migrate()
            db.register_store("shop", "xianyu", "store-id", "default", "CNY", "Asia/Shanghai")
            self.assertEqual(migration.login_check(args)["stores"][0]["state"], "UNKNOWN")
            with db.connect() as connection:
                connection.execute("INSERT INTO browser_login_checks VALUES (?, ?, ?, ?, ?, ?, ?)",
                                   ("shop", "default", "https://a.example/", "VERIFICATION_REQUIRED",
                                    "today", "[]", "tab"))
            result = migration.login_check(args)
            self.assertEqual(result["workflow_state"], "WAITING_FOR_HUMAN")
            self.assertTrue(result["waiting_for_human"][0]["device_verification"])

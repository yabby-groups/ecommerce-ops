import argparse
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from ecommerce_ops import db, host_backup, local, scheduler
from ecommerce_ops.broker import Broker


class HostTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.run = self.root / ".runtime"
        self.enterContext(patch.multiple(local, ROOT=self.root, RUN=self.run))
        self.enterContext(patch.multiple(db, RUN=self.run, DATABASE=self.run / "database/operations.sqlite3"))
        local.setup()
        db.migrate()
        db.register_store("store", "example", "123", "default", "CNY", "Asia/Shanghai")

    def enqueue(self, priority, period=0):
        url = "https://example.invalid/"
        with patch.object(scheduler.platforms, "load", return_value={"entry": url}):
            return scheduler.enqueue(argparse.Namespace(
                store="store", kind="daily", url=url, input="", priority=priority,
                period=period, timeout=10, attempts=2, calls=4, delay=0))

    def test_priority_budget_and_crash_recovery(self):
        low = self.enqueue(1)
        high = self.enqueue(2)
        task, attempt = scheduler.claim("2026-12-02", 2, 1000)
        self.assertEqual(task["id"], high)
        self.assertIsNone(scheduler.claim("2026-12-02", 2, 1000))
        scheduler.recover()
        self.assertIsNone(scheduler.claim("2026-12-02", 2, 1000))
        task, attempt = scheduler.claim("2026-12-03", 2, 1000)
        self.assertEqual(task["id"], low)
        scheduler.finish(task, attempt, "FAILED", 100, "retry")
        with db.connect() as connection:
            failed = connection.execute("SELECT state,due FROM scheduled_tasks WHERE id=?", (low,)).fetchone()
            self.assertEqual(failed["state"], "PENDING")
            self.assertGreater(failed["due"], time.time())
            self.assertEqual(connection.execute("SELECT state FROM scheduled_tasks WHERE id=?", (high,)).fetchone()[0],
                             "UNKNOWN")

    def test_periodic_success_and_daily_token_threshold(self):
        task_id = self.enqueue(1, period=300)
        task, attempt = scheduler.claim("2026-12-02", 10, 100)
        scheduler.finish(task, attempt, "SUCCEEDED", 101, "verified", "proof", "MCP_SNAPSHOT")
        self.enqueue(20)
        self.assertIsNone(scheduler.claim("2026-12-02", 10, 100))
        with db.connect() as connection:
            task = connection.execute("SELECT * FROM scheduled_tasks WHERE id=?", (task_id,)).fetchone()
            self.assertEqual((task["state"], task["attempts"]), ("PENDING", 0))
            self.assertGreater(task["due"], time.time() + 280)

    def test_scheduled_broker_scope(self):
        broker = Broker("default", None)
        task_id = self.enqueue(1)
        task, attempt = scheduler.claim("2026-12-02", 2, 1000)
        scope = {"task": task_id, "store": "store", "target": "target", "calls": 2}
        session = broker.execute({"action": "register", "name": "scheduler", "scope": scope})["session"]
        with patch.object(broker, "refresh", return_value={}):
            with self.assertRaisesRegex(ValueError, "scope"):
                broker.call(session, broker.clients[session], "new_page", {})
            for _ in range(2):
                result = broker.call(session, broker.clients[session], "list_pages", {})
                self.assertEqual(result["structuredContent"], {"pages": []})
            with self.assertRaisesRegex(ValueError, "budget"):
                broker.call(session, broker.clients[session], "list_pages", {})
            scheduler.finish(task, attempt, "SUCCEEDED", 0, "verified")
            with self.assertRaisesRegex(ValueError, "active attempt"):
                broker.call(session, broker.clients[session], "list_pages", {})

    def test_business_backup_and_retention(self):
        asset = self.root / "workspace/assets/item.txt"
        asset.write_text("original")
        with patch.multiple(host_backup, ROOT=self.root, RUN=self.run):
            first = Path(host_backup.backup(self.run / "host-archives", 1, 10**6))
            second = Path(host_backup.backup(self.run / "host-archives", 1, 10**6))
        self.assertFalse(first.exists())
        host_backup.validate(second)
        with db.connect(second / "business.sqlite3") as connection:
            self.assertEqual(connection.execute("SELECT external_id FROM stores").fetchone()[0], "123")
        (second / "workspace/assets/item.txt").write_text("modified")
        with self.assertRaisesRegex(ValueError, "checksum"):
            host_backup.validate(second)

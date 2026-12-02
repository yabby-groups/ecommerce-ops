import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ecommerce_ops import business, commerce, db, local, platforms, scheduler, workflows
from ecommerce_ops.host import queue


class BusinessTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        run = root / ".runtime"
        self.enterContext(patch.multiple(local, ROOT=root, RUN=run))
        self.enterContext(patch.multiple(db, RUN=run, DATABASE=run / "database/operations.sqlite3"))
        self.enterContext(patch.object(scheduler, "RUN", run))
        local.setup()
        db.migrate()
        db.register_store("shop", "wechat-shop", "merchant", "default", "CNY", "Asia/Shanghai")

    def test_upgrade_preserves_v2_records(self):
        scripts = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(scripts)
        migrations = root / "ecommerce_ops/migrations"
        migrations.mkdir(parents=True)
        old_db = root / "old.sqlite3"
        for version in ("001", "002"):
            (migrations / f"{version}.sql").write_bytes(
                (db.ROOT / "ecommerce_ops/migrations" / f"{version}.sql").read_bytes())
        with patch.object(db, "DATABASE", old_db):
            with patch.object(db, "ROOT", root):
                db.migrate()
                db.register_store("old", "xianyu", "merchant", "default", "CNY", "Asia/Shanghai")
            db.migrate()
            db.migrate()
            with db.connect() as connection:
                self.assertEqual(connection.execute("SELECT id FROM stores").fetchone()[0], "old")
                self.assertEqual(connection.execute("SELECT count(*) FROM schema_migrations").fetchone()[0], 4)
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_catalog_and_selected_skills(self):
        rows = platforms.catalog()
        self.assertEqual(len({row["id"] for row in rows}), 52)
        self.assertEqual(platforms.discover("微信小店")["id"], "wechat-shop")
        self.assertEqual(platforms.discover("微信视频号")["id"], "wechat-channels")
        self.assertEqual(platforms.discover("中国制造网")["id"], "made-in-china")
        for workflow, spec in workflows.definitions().items():
            self.assertIn(spec["capability"], platforms.CAPABILITIES, workflow)
            for row in rows:
                if row["category"] not in spec["categories"]:
                    continue
                plan = workflows.plan(workflow, row["id"])
                self.assertLessEqual(len(plan["load"]), 3)
                for path in plan["load"]:
                    skill = (workflows.ROOT / path).read_text(encoding="utf-8")
                    self.assertTrue(skill.startswith(f"---\nname: {Path(path).parent.name}\ndescription: "))
        with self.assertRaises(ValueError):
            workflows.plan("foreign-trade-daily", "wechat-shop")

    def evidence(self, **changes):
        return {"store_id": "shop", "market": "CN", "account_type": "merchant", "capability": "analytics",
                "operation": "content", "environment": "live", "state": "VERIFIED_READ",
                "source": "https://example.invalid/", "observed_at": "2026-01-01T00:00:00Z",
                "evidence": {"identity": "merchant", "result": "page observed", "reference": "test receipt"}} | changes

    def test_operation_and_evidence_isolation(self):
        with self.assertRaises(ValueError):
            business.record_capability(self.evidence(state="PASS"))
        with self.assertRaises(ValueError):
            business.record_capability(self.evidence(state="VERIFIED_WRITE"))
        business.record_capability(self.evidence(environment="fixture", source="http://127.0.0.1:8000/"))
        with db.connect() as connection:
            self.assertFalse(business.has_live_read(connection, "shop", "CN", "merchant", "analytics",
                                                    "content", "https://example.invalid/"))
        business.record_capability(self.evidence())
        with db.connect() as connection:
            self.assertTrue(business.has_live_read(connection, "shop", "CN", "merchant", "analytics",
                                                   "content", "https://example.invalid/"))
            self.assertFalse(business.has_live_read(connection, "shop", "CN", "merchant", "content",
                                                    "publish", "https://example.invalid/"))

    def test_queue_deduplicates_waits_and_resumes(self):
        args = argparse.Namespace(store="shop", kind="content-commerce-daily", url="https://example.invalid/",
                                  input="Daily observation", priority=1, period=300, timeout=30, attempts=2,
                                  calls=6, delay=0, market="CN", account_type="merchant")
        with patch.object(platforms, "load", return_value={"entry": args.url}):
            task_id = scheduler.enqueue(args)
            self.assertEqual(scheduler.enqueue(args), task_id)
        task, attempt = scheduler.claim("2026-12-02", 5, 200)
        with patch.object(scheduler, "auth_ready", return_value=True):
            state, tokens, note, evidence, verified = scheduler.run_task(task, attempt)
        self.assertEqual((state, verified), ("WAITING_FOR_HUMAN", "UNKNOWN"))
        scheduler.finish(task, attempt, state, tokens, note, evidence, verified)
        queue(argparse.Namespace(action="resume", id=task_id))
        self.assertEqual(scheduler.claim("2026-12-02", 5, 200)[0]["id"], task_id)

    def test_crm_and_quote_revisions(self):
        business.insert_record("companies", dict(id="co", name="Buyer", country="DE", source="website"))
        business.insert_record("leads", dict(id="lead", company_id="co", source="enquiry log"))
        business.transition("lead", "inquiry", "inbound email")
        with self.assertRaises(ValueError):
            business.transition("lead", "won", "premature")
        business.insert_record("inquiries", dict(id="inq", lead_id="lead", payload={}, source="inbound email"))
        data = dict(id="q", inquiry_id="inq", source="cost sheet")
        for version in (1, 2):
            draft = business.save_quote(data, {"tiers": [{"quantity": 100}]})
            self.assertEqual(draft["revision"], version)
        with db.connect() as connection:
            self.assertEqual(connection.execute("SELECT count(*) FROM lead_events").fetchone()[0], 2)

    def test_listing_mapping(self):
        draft = commerce.listing_draft({"names": {"en": "Cup"}, "stock": 0},
                                      {"title": "names.en", "qty": "stock", "sku": "sku"}, {"title": "Mug"})
        self.assertEqual(draft["missing"], ["sku"])
        self.assertEqual(draft["fields"]["qty"], 0)
        self.assertEqual(draft["differences"]["title"]["before"], "Mug")

    def test_profit_and_trade_terms(self):
        def amount(value, currency="USD", **flags):
            return dict(amount=value, currency=currency, source="fixture", as_of="2026-12-02") | flags
        data = dict(currency="USD", revenue=amount("50", "EUR"), costs=dict.fromkeys(commerce.PROFIT_COSTS, amount(5)),
                    rates={"EUR/USD": {"rate": "1.2", "source": "fixture", "as_of": "2026-12-02"}})
        self.assertEqual(commerce.profit(data)["profit"], "20.0")
        quote = dict(term="FOB", version="Incoterms 2020", transport="sea", named_place="Ningbo",
                     moq=100, valid_until="2027-01-01", currency="USD", margin="0.20",
                     tiers=[{"quantity": 100, "costs": dict.fromkeys(
                         {"product", "packaging", *commerce.TERM_COSTS["FOB"]}, amount(16))}])
        self.assertEqual(commerce.quotation(quote)["tiers"][0]["unit_price_unrounded"], "1")
        with self.assertRaises(ValueError):
            commerce.quotation(quote | {"transport": "air"})
        with self.assertRaises(ValueError):
            commerce.quotation(quote | {"term": "DDP"})

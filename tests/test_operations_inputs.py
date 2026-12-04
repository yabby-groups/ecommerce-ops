from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "deploy/ubuntu/operations-inputs.py"


class OperationsInputsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "workspace").mkdir()

    def inputs(self):
        return subprocess.check_output(
            [sys.executable, str(SCRIPT), "daily"], cwd=self.root, encoding="utf-8"
        )

    def test_template_and_historical_report_are_idle(self):
        template = ROOT / "knowledge/templates/company.md"
        (self.root / "workspace/company.md").write_bytes(template.read_bytes())
        (self.root / "workspace/reports").mkdir()
        (self.root / "workspace/reports/old.md").write_text("A finished report")
        self.assertEqual(self.inputs(), "")

    def test_due_work_and_followup_still_trigger(self):
        db_path = self.root / ".runtime/database/operations.sqlite3"
        db_path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(db_path)) as db, db:
            db.executescript("""
                CREATE TABLE operation_tasks (id, updated, state, level);
                CREATE TABLE scheduled_tasks (id, state, due);
                CREATE TABLE followups (id, due, observed_at, payload);
                INSERT INTO operation_tasks VALUES ('due-task','today','ready',0),
                    ('future-task','today','ready',0), ('browser-task','today','ready',0), ('external-write','today','ready',2);
                INSERT INTO scheduled_tasks VALUES ('future-task','PENDING',9999999999), ('browser-task','PENDING',0);
                INSERT INTO followups VALUES ('open-followup','2000-01-01','today','{}'),
                    ('closed-followup','2000-01-01','today','{"state":"done"}');
            """)
        result = self.inputs()
        self.assertIn("due-task", result)
        self.assertIn("open-followup", result)
        for excluded in ("future-task", "browser-task", "external-write", "closed-followup"):
            self.assertNotIn(excluded, result)

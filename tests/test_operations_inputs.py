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

    def test_lifecycle_is_scoped_to_the_selected_task(self):
        db_path = self.root / ".runtime/database/operations.sqlite3"
        db_path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(db_path)) as db, db:
            db.executescript("""
                CREATE TABLE operation_tasks
                    (id, updated, state, level, store_id, target, action, impact, checkpoint);
                INSERT INTO operation_tasks VALUES
                    ('A','1','ready',0,'test','A','draft','low',''),
                    ('B','2','pending',1,'test','B','draft','low',''),
                    ('C','3','pending',1,'test','C','draft','low',''),
                    ('external','0','ready',2,'test','D','publish','high','');
            """)
        selection = self.root / "task.json"
        result = self.root / "result.md"

        def select(expected):
            selection.unlink(missing_ok=True)
            subprocess.run([sys.executable, str(SCRIPT), "select-task", selection],
                           cwd=self.root, check=True)
            if expected:
                import json
                self.assertEqual(json.loads(selection.read_text())["id"], expected)
            else:
                self.assertFalse(selection.exists())

        def finish(receipt):
            result.write_text(receipt)
            subprocess.run([sys.executable, str(SCRIPT), "finish-task", selection, result],
                           cwd=self.root, check=True)

        select("A")
        finish("CONTINUE\n9999-01-01\n")
        select("B")
        finish("WAITING_FOR_HUMAN\n")
        select("C")
        finish("COMPLETE\n")
        select(None)
        with closing(sqlite3.connect(db_path)) as db, db:
            self.assertEqual(
                db.execute("SELECT id, state FROM operation_tasks ORDER BY id").fetchall(),
                [("A", "in_progress"), ("B", "waiting_for_human"),
                 ("C", "completed"), ("external", "ready")],
            )
            db.execute("UPDATE operation_tasks SET checkpoint=replace(checkpoint, '9999-01-01', '2000-01-01')")
        select("A")

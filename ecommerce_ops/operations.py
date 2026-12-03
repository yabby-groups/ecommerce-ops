"""Project role registry and durable tasks on the existing scheduler."""
import json
import time
import tomllib
from uuid import uuid4

from . import db
from .local import ROOT, now


def registry():
    defaults = {"timeout": 180, "tokens": 20000, "concurrency": 1, "level": 1}
    roles = tomllib.loads((ROOT / "config/agents.toml").read_text(encoding="utf-8"))
    with db.connect() as connection:
        settings = {row["id"]: dict(row) for row in connection.execute("SELECT * FROM agent_settings")}
    return {key: defaults | role | settings.get(key, {"state": "enabled", "model": None})
            for key, role in roles.items()}


def configure(agent, state, model):
    if agent not in registry():
        raise ValueError("Unknown Agent")
    with db.connect() as connection:
        connection.execute("""INSERT INTO agent_settings VALUES (?,?,?)
            ON CONFLICT(id) DO UPDATE SET state=excluded.state,
            model=coalesce(excluded.model,agent_settings.model)""", (agent, state, model))


def submit(store, target, key, steps, priority=0):
    """Accept an operator-approved plan in topological order, atomically."""
    roles = registry()
    if not all(isinstance(value, str) and value.strip() for value in (store, target, key)):
        raise ValueError("Store, business object and idempotency key are required")
    if not isinstance(steps, list) or not 1 <= len(steps) <= 25:
        raise ValueError("Supply 1 to 25 steps")
    known = set()
    for step in steps:
        name, role, kind = (step[field] for field in ("id", "agent", "kind"))
        dependencies = step.get("after", [])
        if (not isinstance(name, str) or not name.strip() or name in known or role not in roles
                or kind not in {"analysis", "profit", "quotation", "review"}
                or not isinstance(dependencies, list) or len(set(dependencies)) != len(dependencies)
                or set(dependencies) - known or not isinstance(step["input"], dict)):
            raise ValueError("Invalid step or dependency order")
        if (role == "reviewer") != (kind == "review") or (kind == "review" and not dependencies):
            raise ValueError("Independent review requires a Reviewer and prerequisite output")
        known.add(name)
    batch = f"v2:{store}:{key}"
    serialized = json.dumps(steps, sort_keys=True, ensure_ascii=False, allow_nan=False)
    with db.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        prior = connection.execute("""SELECT id,checkpoint,target FROM operation_tasks
                                      WHERE store_id=? AND action=? AND level=1""", (store, batch)).fetchone()
        if prior:
            if prior["checkpoint"] != serialized or prior["target"] != target:
                raise ValueError("Idempotency key already belongs to another plan")
            rows = connection.execute("SELECT id FROM scheduled_tasks WHERE parent_id=? ORDER BY rowid",
                                      (prior["id"],))
            return dict(zip((step["id"] for step in steps), (row["id"] for row in rows), strict=True))
        parent = uuid4().hex
        connection.execute("""INSERT INTO operation_tasks(id,store_id,target,action,impact,level,checkpoint,updated)
                           VALUES (?,?,?,?,'Local business plan',1,?,?)""",
                           (parent, store, target, batch, serialized, now()))
        # The parent is an operation record. Its children use the existing queue.
        ids = {}
        for step in steps:
            task = uuid4().hex
            role = roles[step["agent"]]
            connection.execute("""INSERT INTO operation_tasks(id,store_id,target,action,impact,level,updated)
                               VALUES (?,?,?,?,'Local business step',1,?)""",
                               (task, store, target, step["kind"], now()))
            connection.execute("""INSERT INTO scheduled_tasks
                (id,kind,input,page_url,priority,due,period,timeout,max_attempts,call_budget,agent,parent_id)
                VALUES (?,?,?,'',?,?,0,?,2,0,?,?)""",
                (task, step["kind"], json.dumps(step["input"], ensure_ascii=False), priority,
                 time.time(), role["timeout"], step["agent"], parent))
            for prerequisite in step.get("after", []):
                connection.execute("INSERT INTO task_dependencies VALUES (?,?)", (task, ids[prerequisite]))
            ids[step["id"]] = task
        return ids


def context(task):
    with db.connect() as connection:
        inputs = connection.execute("""SELECT q.id,q.agent,q.result FROM task_dependencies d
            JOIN scheduled_tasks q ON q.id=d.prerequisite WHERE d.task_id=? ORDER BY q.rowid""", (task["id"],))
        handoff = [dict(row) | {"result": json.loads(row["result"])} for row in inputs]
        rows = connection.execute("""SELECT e.id,e.correction,e.evidence FROM verified_experience e
            JOIN operation_tasks o ON o.id=e.source_task
            WHERE o.store_id=? AND o.target=? AND e.operation=? AND e.disabled=0 AND e.expires>?
            ORDER BY verified_at DESC LIMIT 5""", (task["store_id"], task["target"], task["kind"], time.time()))
        return {"input": json.loads(task["input"]), "prerequisites": handoff,
                "verified_experience": [dict(row) for row in rows]}


def promote(source, review, correction, evidence, days):
    if not correction.strip() or not evidence.strip() or not 1 <= days <= 365:
        raise ValueError("A correction, evidence and a valid expiry are required")
    with db.connect() as connection:
        row = connection.execute("""SELECT source.kind,review.result FROM task_dependencies d
            JOIN scheduled_tasks source ON source.id=d.prerequisite
            JOIN scheduled_tasks review ON review.id=d.task_id
            WHERE source.id=? AND review.id=? AND source.state='SUCCEEDED'
            AND review.agent='reviewer' AND review.state='SUCCEEDED'""", (source, review)).fetchone()
        if not row or json.loads(row["result"])["decision"] != "accept":
            raise ValueError("Promotion requires an accepted independent review")
        moment = time.time()
        return connection.execute("""INSERT INTO verified_experience
            (source_task,review_task,operation,correction,evidence,verified_at,expires)
            VALUES (?,?,?,?,?,?,?)""",
            (source, review, row["kind"], correction, evidence, moment, moment + days * 86400)).lastrowid

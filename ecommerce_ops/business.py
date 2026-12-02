"""Explicit local data entry and append-only business evidence."""
from datetime import datetime, timezone
import json
from urllib.parse import urlsplit

from . import db, platforms
from .local import now


RECORDS = {
    "companies": ("id", "name", "country", "source"),
    "leads": ("id", "company_id", "source"),
    "business_contacts": ("id", "company_id", "channel", "address", "contact_authority", "source"),
    "inquiries": ("id", "lead_id", "payload", "source"),
    "rfqs": ("id", "inquiry_id", "payload", "source"),
    "followups": ("id", "lead_id", "due", "payload", "source"),
    "trade_orders": ("id", "quote_id", "version", "payload", "source"),
    "trade_documents": ("id", "order_id", "kind", "payload", "source"),
    "shipments": ("id", "order_id", "payload", "source"),
    "suppliers": ("id", "company_id", "payload", "source"),
    "supplier_products": ("supplier_id", "product_id", "payload", "source"),
    "content_assets": ("id", "product_id", "payload", "source"),
    "content_publications": ("id", "asset_id", "store_id", "external_id", "payload", "source"),
    "content_metrics": ("publication_id", "metric", "start", "end", "definition", "value", "source"),
    "product_master": ("id", "sku", "spu", "payload", "source"),
    "platform_listings": ("product_id", "store_id", "external_id", "payload", "source"),
}
STAGES = ("new", "qualified", "contacted", "inquiry", "quotation", "sample", "negotiation",
          "won", "fulfillment", "repeat")


def encode(payload):
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")
    return json.dumps(payload, ensure_ascii=False, allow_nan=False)


def insert_record(table, data):
    fields = RECORDS[table]
    if set(fields) != data.keys() or not str(data["source"]).strip() or not isinstance(data["source"], str):
        raise ValueError(f"Expected fields: {', '.join(fields)} with a source")
    timestamp = "updated" if table in {"product_master", "platform_listings", "leads"} else "observed_at"
    values = [encode(data[key]) if key == "payload" else data[key] for key in fields]
    placeholders = ",".join("?" for _ in range(len(values) + 1))
    policy = ""
    if table in {"product_master", "platform_listings"}:
        identity = "id" if table == "product_master" else "product_id,store_id"
        updates = ", ".join(f"{key}=excluded.{key}" for key in (*fields, timestamp) if key not in identity.split(","))
        policy = f" ON CONFLICT({identity}) DO UPDATE SET {updates}"
    with db.connect() as connection:
        connection.execute(f"INSERT INTO {table} ({','.join(fields)},{timestamp}) VALUES ({placeholders}){policy}",
                           (*values, now()))
        if table == "leads":
            connection.execute("INSERT INTO lead_events(lead_id,stage,source,occurred) VALUES (?,'new',?,?)",
                               (data["id"], data["source"], now()))
    return data


def transition(lead, stage, source):
    if stage not in STAGES or not source.strip():
        raise ValueError("Expected a known stage and evidence reference")
    with db.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT stage FROM leads WHERE id=?", (lead,)).fetchone()
        if not row:
            raise ValueError("Lead not found")
        current = row["stage"]
        if not (STAGES.index(stage) == STAGES.index(current) + 1
                or (current, stage) in {("new", "inquiry"), ("quotation", "negotiation"), ("quotation", "won")}):
            raise ValueError(f"Invalid lead transition {current} -> {stage}")
        moment = now()
        connection.execute("UPDATE leads SET stage=?, updated=? WHERE id=?", (stage, moment, lead))
        connection.execute("INSERT INTO lead_events(lead_id,stage,source,occurred) VALUES (?,?,?,?)",
                           (lead, stage, source, moment))
    return {"lead": lead, "stage": stage, "source": source}


def save_quote(data, draft):
    quote_id, inquiry = data["id"], data["inquiry_id"]
    if not data["source"].strip():
        raise ValueError("Quote needs a business source")
    with db.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute("SELECT inquiry_id,version FROM quotations WHERE id=? ORDER BY version DESC LIMIT 1",
                                      (quote_id,)).fetchone()
        if existing and existing["inquiry_id"] != inquiry:
            raise ValueError("Quote ID already belongs to a different inquiry")
        version = existing["version"] + 1 if existing else 1
        connection.execute("INSERT INTO quotations VALUES (?,?,?,?,?,?)",
                           (quote_id, version, inquiry, encode({"input": data, "draft": draft}), data["source"], now()))
        connection.executemany("INSERT INTO quotation_items VALUES (?,?,?,?)",
                               [(quote_id, version, line, encode(tier)) for line, tier in enumerate(draft["tiers"], 1)])
    return draft | {"id": quote_id, "revision": version}


def record_capability(data):
    fields = ("store_id", "market", "account_type", "capability", "operation", "environment",
              "state", "observed_at", "source")
    if set(data) != {*fields, "evidence"} or any(not isinstance(data[key], str) or not data[key].strip() for key in fields):
        raise ValueError("Complete capability scope and evidence required")
    state = data["state"]
    if data["capability"] not in platforms.CAPABILITIES or state not in platforms.STATES:
        raise ValueError("Unknown capability or state")
    date = datetime.fromisoformat(data["observed_at"])
    if date.tzinfo is None or date > datetime.fromisoformat(now()):
        raise ValueError("Evidence must have a timezone and cannot be in the future")
    evidence = data["evidence"]
    payload = encode(evidence)
    if not evidence:
        raise ValueError("Evidence is required")
    source = urlsplit(data["source"])
    fixture = data["environment"] == "fixture"
    if (not source.hostname or source.username or source.password or source.query or source.fragment
            or (fixture and source.hostname not in {"localhost", "127.0.0.1", "::1"})
            or source.scheme not in ({"http", "https"} if fixture else {"https"})):
        raise ValueError("Use a clean HTTPS evidence URL")
    if state.startswith("VERIFIED"):
        if data["environment"] not in {"live", "fixture"} or not all(
            isinstance(evidence.get(key), str) and evidence[key].strip() for key in ("identity", "result", "reference")
        ):
            raise ValueError("Verification requires identity, observed result and evidence reference")
    if state == "VERIFIED_WRITE" and not all(
        isinstance(evidence.get(key), str) and evidence[key].strip() for key in ("approval", "before", "after")
    ):
        raise ValueError("Write verification requires authorization and before/after evidence")
    values = [date.astimezone(timezone.utc).isoformat() if key == "observed_at" else data[key] for key in fields]
    with db.connect() as connection:
        store = connection.execute("SELECT platform FROM stores WHERE id=?", (data["store_id"],)).fetchone()
        if not store:
            raise ValueError("Store not found")
        platforms.discover(store["platform"])
        cursor = connection.execute(
            f"INSERT INTO capability_evidence ({','.join(fields)},payload) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (*values, payload))
    return {"evidence_id": cursor.lastrowid}


def platform_evidence(platform):
    with db.connect() as connection:
        rows = connection.execute("""SELECT capability_evidence.* FROM capability_evidence
            JOIN stores ON stores.id=capability_evidence.store_id WHERE stores.platform=?
            ORDER BY observed_at DESC, capability_evidence.id DESC""", (platform,))
        return [dict(row) | {"payload": json.loads(row["payload"])} for row in rows]


def has_live_read(connection, store, market, account_type, capability, operation, url):
    row = connection.execute("""SELECT state,source FROM capability_evidence
        WHERE store_id=? AND market=? AND account_type=? AND capability=? AND operation=? AND environment='live'
        ORDER BY observed_at DESC,id DESC LIMIT 1""", (store, market, account_type, capability, operation)).fetchone()
    return bool(row and row["state"] == "VERIFIED_READ" and row["source"] == url)

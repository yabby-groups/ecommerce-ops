import json
from pathlib import Path

from . import business, commerce, db, platforms, workflows


def configure(commands):
    sub = commands.add_parser("business").add_subparsers(dest="action", required=True)
    sub.add_parser("catalog")
    sub.add_parser("platform").add_argument("platform")
    for action in ("profit", "quotation", "save-quotation", "record-capability"):
        sub.add_parser(action).add_argument("file", type=Path)
    record = sub.add_parser("record")
    record.add_argument("table", choices=business.RECORDS)
    record.add_argument("file", type=Path)
    transition = sub.add_parser("transition")
    for field in ("lead", "stage", "source"):
        transition.add_argument(field)
    plan = sub.add_parser("plan")
    plan.add_argument("workflow")
    plan.add_argument("platform")
    listing = sub.add_parser("listing-draft")
    listing.add_argument("product")
    listing.add_argument("store")
    listing.add_argument("file", type=Path)


def run(args):
    db.migrate()
    action = args.action
    if action == "catalog":
        return platforms.catalog()
    if action == "platform":
        return platforms.manifest(args.platform)
    if action == "plan":
        return workflows.plan(args.workflow, args.platform)
    if action == "transition":
        return business.transition(args.lead, args.stage, args.source)
    data = json.loads(args.file.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    if action == "record":
        return business.insert_record(args.table, data)
    if action == "record-capability":
        return business.record_capability(data)
    if action == "profit":
        return commerce.profit(data)
    if action in {"quotation", "save-quotation"}:
        draft = commerce.quotation(data)
        return business.save_quote(data, draft) if action == "save-quotation" else draft
    with db.connect() as connection:
        product = connection.execute("SELECT * FROM product_master WHERE id=?", (args.product,)).fetchone()
        actual = connection.execute("SELECT platform FROM stores WHERE id=?", (args.store,)).fetchone()
        listing = connection.execute("SELECT payload FROM platform_listings WHERE product_id=? AND store_id=?",
                                     (args.product, args.store)).fetchone()
    if not product or not actual:
        raise ValueError("Product and store must exist")
    if data["platform"] != actual["platform"] or not data["source"].strip():
        raise ValueError("Use a sourced mapping for the target platform")
    master = json.loads(product["payload"]) | {key: product[key] for key in ("id", "sku", "spu")}
    return commerce.listing_draft(master, data["fields"], json.loads(listing["payload"]) if listing else {})

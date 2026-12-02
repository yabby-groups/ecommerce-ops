"""Local calculations and platform drafts with explicit evidence inputs."""
from decimal import Decimal, InvalidOperation
import re


def number(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Expected a decimal amount") from exc
    if not result.is_finite() or result < 0:
        raise ValueError("Expected a finite nonnegative amount")
    return result


def sourced_amount(item, currency, rates):
    if not item["source"] or not item["as_of"]:
        raise ValueError("Amount needs source and observation date")
    origin = item["currency"]
    if not all(re.fullmatch(r"[A-Z]{3}", code) for code in (origin, currency)):
        raise ValueError("Expected three-letter currency codes")
    amount = number(item["amount"])
    if origin == currency:
        return amount
    rate = rates[f"{origin}/{currency}"]
    if not rate["source"] or not rate["as_of"] or not number(rate["rate"]):
        raise ValueError("Conversion needs a positive, dated and sourced exchange rate")
    return amount * number(rate["rate"])


PROFIT_COSTS = {"product", "packaging", "platform", "payment", "logistics", "advertising", "refunds", "tax"}


def profit(data):
    currency = data["currency"]
    rates = data.get("rates", {})
    if set(data["costs"]) != PROFIT_COSTS:
        raise ValueError("Provide each cost category including sourced zero amounts where applicable")
    revenue = sourced_amount(data["revenue"], currency, rates)
    costs = {key: sourced_amount(value, currency, rates) for key, value in data["costs"].items()}
    net = revenue - sum(costs.values())
    return {"currency": currency, "revenue": str(revenue), "profit": str(net),
            "margin": str(net / revenue) if revenue else None,
            "costs": {key: str(value) for key, value in costs.items()},
            "estimated": any(item.get("estimated", False) for item in [data["revenue"], *data["costs"].values()])}


TERM_COSTS = {
    "EXW": set(),
    "FCA": {"precarriage", "export_clearance"},
    "FOB": {"precarriage", "export_clearance", "onboard_loading"},
    "CIF": {"precarriage", "export_clearance", "onboard_loading", "main_carriage", "insurance"},
    "DAP": {"precarriage", "export_clearance", "main_carriage", "destination_delivery"},
    "DDP": {"precarriage", "export_clearance", "main_carriage", "destination_delivery", "import_clearance", "import_tax"},
}


def quotation(data):
    term = data["term"]
    if term not in TERM_COSTS or data["version"] != "Incoterms 2020" or not data["named_place"].strip():
        raise ValueError("Supply a supported Incoterms 2020 term and named place")
    if term in {"CIF", "FOB"} and data["transport"] not in {"sea", "inland-waterway"}:
        raise ValueError("CIF and FOB require sea or inland waterway transport")
    if not data["valid_until"] or not data["tiers"] or type(data["moq"]) is not int or data["moq"] < 1:
        raise ValueError("Supply validity, MOQ and price tiers")
    currency = data["currency"]
    rates = data.get("rates", {})
    margin = number(data["margin"])
    fee_rate = number(data.get("fee_rate", 0))
    if fee_rate and (not data.get("fee_source") or not data.get("fee_as_of")):
        raise ValueError("Percentage fees need evidence")
    if margin + fee_rate >= 1:
        raise ValueError("The sum of margin and sales-based fees must be less than one")
    tiers = []
    for tier in sorted(data["tiers"], key=lambda item: item["quantity"]):
        quantity = tier["quantity"]
        if type(quantity) is not int or quantity < data["moq"] or (tiers and quantity == tiers[-1]["quantity"]):
            raise ValueError("Tier quantities must be unique integers at or above MOQ")
        required = {"product", "packaging"} | TERM_COSTS[term]
        if required - tier["costs"].keys():
            raise ValueError("Missing seller cost for selected trade term")
        if tier["costs"].keys() - required - {"platform", "payment", "other"}:
            raise ValueError("Cost falls outside this trade term; use documented adjustments in other")
        total_cost = sum(sourced_amount(item, currency, rates) for item in tier["costs"].values())
        tiers.append({"quantity": quantity, "total_cost": str(total_cost),
                      "unit_price_unrounded": str(total_cost / quantity / (1 - margin - fee_rate)),
                      "estimated": any(item.get("estimated", False) for item in tier["costs"].values())})
    return {"status": "draft", "currency": currency, "term": term, "named_place": data["named_place"],
            "version": data["version"], "valid_until": data["valid_until"], "tiers": tiers,
            "sample_fee": str(sourced_amount(data["sample_fee"], currency, rates)) if "sample_fee" in data else None}


def listing_draft(master, mapping, current):
    draft, missing = {}, []
    for target, path in mapping.items():
        value = master
        for part in path.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        if value is None or value == "" or value == []:
            missing.append(target)
        else:
            draft[target] = value
    return {"fields": draft, "missing": missing,
            "differences": {key: {"before": current.get(key), "draft": value}
                            for key, value in draft.items() if current.get(key) != value}}

"""Codifyre AI - Charge Capture Audit core logic.

Compares what was documented for each encounter with what was billed and finds
revenue leakage and compliance risk:

* no_charges          encounter has documented services but nothing was billed
* missed_charge       a documented CPT/HCPCS code has no matching charge line
* unsupported_charge  a billed code is not documented in the encounter
* missing_companion   a billed code normally comes with another code that is absent
                      (for example a drug J-code without an administration code)
* late_charge         charge entered more than N days after the date of service
* duplicate_charge    same code and encounter billed twice with the same units
* charge_before_dos   charge date earlier than the date of service
* zero_amount         charge line with no amount
* orphan_charge       charge refers to an encounter that does not exist

Dollar impact uses a fee schedule CSV (cpt, amount) when supplied.
"""

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y")

# (trigger code or prefix, expected companion prefixes (any one satisfies), reason)
COMPANION_RULES = [
    ("J", ["96372", "96365", "96374", "96401", "90471", "90472"], "drug billed without an administration code"),
    ("96365", ["J"], "infusion billed without a drug code"),
    ("93005", ["93010"], "ECG tracing billed without interpretation"),
    ("93010", ["93005"], "ECG interpretation billed without tracing"),
    ("90471", ["906", "907"], "vaccine administration billed without a vaccine product code"),
    ("36415", ["8"], "venipuncture billed without a lab test"),
]


class DataError(ValueError):
    pass


@dataclass
class Config:
    late_days: int = 14
    default_amount: float = 0.0
    rules: list = field(default_factory=lambda: list(COMPANION_RULES))


def parse_date(v, field_name="date"):
    v = (v or "").strip()
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(v, f).date()
        except ValueError:
            pass
    raise ValueError(f"invalid {field_name} '{v}' (use YYYY-MM-DD)")


def norm_code(c):
    return (c or "").strip().upper()


def _read(path, required):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        heads = {h.strip().lower(): h for h in (rd.fieldnames or [])}
        missing = [c for c in required if c not in heads]
        if missing:
            raise DataError(f"{path}: missing required column(s): " + ", ".join(missing))
        for n, raw in enumerate(rd, start=2):
            yield n, {k: (raw.get(h) or "").strip() for k, h in heads.items()}


def load_encounters(path):
    out, errs, seen = [], [], set()
    for n, r in _read(path, ["encounter_id", "dos", "provider", "services"]):
        try:
            if not r["encounter_id"]:
                raise ValueError("encounter_id is empty")
            if r["encounter_id"] in seen:
                raise ValueError(f"duplicate encounter_id '{r['encounter_id']}'")
            seen.add(r["encounter_id"])
            r["dos"] = parse_date(r["dos"], "dos")
            r["services"] = [norm_code(c) for c in r["services"].replace(";", ",").replace("|", ",").split(",") if c.strip()]
            out.append(r)
        except ValueError as exc:
            errs.append(f"{path} row {n}: {exc}")
    if errs:
        raise DataError("; ".join(errs))
    return out


def load_charges(path):
    out, errs = [], []
    for n, r in _read(path, ["encounter_id", "cpt", "charge_date"]):
        try:
            if not r["encounter_id"]:
                raise ValueError("encounter_id is empty")
            r["cpt"] = norm_code(r["cpt"])
            if not r["cpt"]:
                raise ValueError("cpt is empty")
            r["charge_date"] = parse_date(r["charge_date"], "charge_date")
            r["units"] = int(float(r.get("units") or 1))
            amt = (r.get("amount") or "").replace("$", "").replace(",", "")
            r["amount"] = float(amt) if amt else 0.0
            r["row"] = n
            out.append(r)
        except ValueError as exc:
            errs.append(f"{path} row {n}: {exc}")
    if errs:
        raise DataError("; ".join(errs))
    return out


def load_fees(path):
    fees = {}
    for n, r in _read(path, ["cpt", "amount"]):
        try:
            fees[norm_code(r["cpt"])] = float(r["amount"].replace("$", "").replace(",", ""))
        except ValueError:
            raise DataError(f"{path} row {n}: invalid amount '{r['amount']}'")
    return fees


def _companion_missing(code, billed, rule_prefix, expected):
    if not code.startswith(rule_prefix):
        return False
    if rule_prefix == "J" and not (len(code) == 5 and code[1:].isdigit()):
        return False        # only real HCPCS J codes
    return not any(any(b.startswith(e) for e in expected) for b in billed if b != code)


def audit(encounters, charges, fees=None, cfg=None):
    cfg = cfg or Config()
    fees = {norm_code(k): v for k, v in (fees or {}).items()}
    encounters = [dict(e, services=[norm_code(x) for x in e["services"]]) for e in encounters]
    charges = [dict(c, cpt=norm_code(c["cpt"])) for c in charges]
    enc_by_id = {e["encounter_id"]: e for e in encounters}
    ch_by_enc = defaultdict(list)
    findings = []

    def add(kind, enc_id, code, detail, amount=0.0, severity="medium"):
        e = enc_by_id.get(enc_id, {})
        findings.append({"type": kind, "encounter_id": enc_id, "dos": e.get("dos"), "provider": e.get("provider", ""),
                         "cpt": code, "detail": detail, "amount": round(amount, 2), "severity": severity})

    def fee(code):
        return fees.get(code, cfg.default_amount)

    for c in charges:
        if c["encounter_id"] not in enc_by_id:
            add("orphan_charge", c["encounter_id"], c["cpt"], "charge references an unknown encounter", c["amount"], "high")
            continue
        ch_by_enc[c["encounter_id"]].append(c)

    for e in encounters:
        lines = ch_by_enc.get(e["encounter_id"], [])
        billed = [c["cpt"] for c in lines]
        if e["services"] and not lines:
            amt = sum(fee(s) for s in e["services"])
            add("no_charges", e["encounter_id"], ",".join(e["services"]),
                f"{len(e['services'])} documented service(s), nothing billed", amt, "high")
            continue
        for s in e["services"]:
            if s not in billed:
                add("missed_charge", e["encounter_id"], s, "documented but not billed", fee(s), "high")
        for c in lines:
            if e["services"] and c["cpt"] not in e["services"]:
                add("unsupported_charge", e["encounter_id"], c["cpt"], "billed but not documented", c["amount"], "high")
        seen = Counter()
        for c in lines:
            seen[(c["cpt"], c["units"])] += 1
            if c["charge_date"] < e["dos"]:
                add("charge_before_dos", e["encounter_id"], c["cpt"],
                    f"charge date {c['charge_date']} is before DOS {e['dos']}", 0.0, "medium")
            lag = (c["charge_date"] - e["dos"]).days
            if lag > cfg.late_days:
                add("late_charge", e["encounter_id"], c["cpt"], f"entered {lag} days after DOS", c["amount"], "low")
            if c["amount"] <= 0:
                add("zero_amount", e["encounter_id"], c["cpt"], "charge line has no amount", fee(c["cpt"]), "medium")
        for (code, units), n in seen.items():
            if n > 1:
                dup_amt = sum(c["amount"] for c in lines if c["cpt"] == code and c["units"] == units) * (n - 1) / n
                add("duplicate_charge", e["encounter_id"], code, f"billed {n} times with {units} unit(s)", dup_amt, "high")
        wanted = set(billed)
        reported = set()
        for code in sorted(set(billed)):
            for prefix, expected, reason in cfg.rules:
                documented_gap = any(sv.startswith(x) for sv in e["services"] for x in expected if sv != code)
                if documented_gap:
                    continue    # the companion is documented but unbilled: already reported as missed_charge
                if _companion_missing(code, wanted, prefix, expected) and (code, reason) not in reported:
                    reported.add((code, reason))
                    cands = [x for x in expected if len(x) == 5]
                    add("missing_companion", e["encounter_id"], code, reason, fee(cands[0]) if cands else 0.0, "medium")

    by_type = Counter(f["type"] for f in findings)
    by_provider = defaultdict(lambda: {"encounters": 0, "findings": 0, "at_risk": 0.0})
    for e in encounters:
        by_provider[e["provider"]]["encounters"] += 1
    flagged = set()
    for f in findings:
        by_provider[f["provider"] or "(unknown)"]["findings"] += 1
        by_provider[f["provider"] or "(unknown)"]["at_risk"] += f["amount"] if f["type"] in LEAKAGE else 0.0
        flagged.add(f["encounter_id"])
    leak = round(sum(f["amount"] for f in findings if f["type"] in LEAKAGE), 2)
    over = round(sum(f["amount"] for f in findings if f["type"] in OVERBILL), 2)
    findings.sort(key=lambda f: ({"high": 0, "medium": 1, "low": 2}[f["severity"]], -f["amount"], f["encounter_id"]))
    providers = [{"provider": p, **v, "at_risk": round(v["at_risk"], 2),
                  "findings_per_100": round(100.0 * v["findings"] / v["encounters"], 1) if v["encounters"] else None}
                 for p, v in by_provider.items()]
    providers.sort(key=lambda p: (-p["at_risk"], p["provider"]))
    summary = {"encounters": len(encounters), "charge_lines": len(charges), "findings": len(findings),
               "encounters_flagged": len(flagged & set(enc_by_id)),
               "clean_rate": round(100.0 * (len(encounters) - len(flagged & set(enc_by_id))) / len(encounters), 1) if encounters else None,
               "revenue_at_risk": leak, "overbilling_exposure": over, "by_type": dict(by_type)}
    return {"summary": summary, "findings": findings, "providers": providers}


LEAKAGE = {"no_charges", "missed_charge", "missing_companion", "zero_amount"}
OVERBILL = {"unsupported_charge", "duplicate_charge", "orphan_charge"}

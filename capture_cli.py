#!/usr/bin/env python3
"""Codifyre AI - Charge Capture Audit CLI.

    python3 capture_cli.py data/encounters.csv data/charges.csv --fees data/fee_schedule.csv --out out --json out/audit.json --html out/dashboard.html
"""

import argparse
import csv
import json
import os
import sys

from capture_audit import Config, DataError, audit, load_charges, load_encounters, load_fees

COLS = ["severity", "type", "encounter_id", "dos", "provider", "cpt", "amount", "detail"]


def console(d):
    s = d["summary"]
    print("=" * 70)
    print("CHARGE CAPTURE AUDIT")
    print("=" * 70)
    print(f"Encounters     : {s['encounters']}   charge lines: {s['charge_lines']}   flagged: {s['encounters_flagged']} (clean {s['clean_rate']}%)")
    print(f"Findings       : {s['findings']}")
    print(f"Revenue at risk: ${s['revenue_at_risk']:,.2f} (missed or unpriced charges)")
    print(f"Overbilling    : ${s['overbilling_exposure']:,.2f} (unsupported, duplicate or orphan lines)")
    print("\n-- By type " + "-" * 59)
    for k, v in sorted(s["by_type"].items(), key=lambda kv: -kv[1]):
        print(f"  {k:<20} {v:>4}")
    print("\n-- Top findings " + "-" * 54)
    for f in d["findings"][:12]:
        print(f"  {f['severity']:<6} {f['type']:<18} {f['encounter_id']:<7} {f['cpt'][:14]:<14} ${f['amount']:>8.2f}  {f['detail']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find missed, unsupported and late charges by comparing documentation to billing.")
    ap.add_argument("encounters", help="CSV: encounter_id, dos, provider, services (codes separated by ; or ,)")
    ap.add_argument("charges", help="CSV: encounter_id, cpt, units, charge_date, amount")
    ap.add_argument("--fees", help="fee schedule CSV: cpt, amount (prices missed charges)")
    ap.add_argument("--late-days", type=int, default=14)
    ap.add_argument("--out")
    ap.add_argument("--json")
    ap.add_argument("--html")
    a = ap.parse_args(argv)
    try:
        res = audit(load_encounters(a.encounters), load_charges(a.charges), load_fees(a.fees) if a.fees else None,
                    Config(late_days=a.late_days))
    except (DataError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    console(res)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "findings.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS)
            w.writeheader()
            for f in res["findings"]:
                w.writerow({k: f[k] for k in COLS})
        with open(os.path.join(a.out, "providers.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["provider", "encounters", "findings", "findings_per_100", "at_risk"])
            w.writeheader()
            for p in res["providers"]:
                w.writerow({k: p[k] for k in w.fieldnames})
        print(f"\nwrote {a.out}/findings.csv, {a.out}/providers.csv")
    if a.json:
        os.makedirs(os.path.dirname(a.json) or ".", exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2, default=str)
        print(f"wrote {a.json}")
    if a.html:
        from capture_dashboard import render
        os.makedirs(os.path.dirname(a.html) or ".", exist_ok=True)
        with open(a.html, "w", encoding="utf-8") as fh:
            fh.write(render(res))
        print(f"wrote {a.html}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Deterministic synthetic clinic data (no real patients): encounters, charges and a fee schedule.

Writes data/encounters.csv, data/charges.csv and data/fee_schedule.csv with planted leakage so every finding type shows up.
"""

import csv
import os
import random
from datetime import date, timedelta

FEES = {"99213": 130.0, "99214": 190.0, "99203": 175.0, "99395": 210.0, "36415": 12.0, "85025": 18.0, "80053": 24.0,
        "93000": 45.0, "93005": 30.0, "93010": 18.0, "96372": 42.0, "J1030": 28.0, "J3301": 15.0, "90471": 38.0,
        "90686": 62.0, "17000": 95.0, "11102": 140.0, "81002": 9.0, "71046": 85.0}
PROVIDERS = ["Dr. Rao", "Dr. Whitfield", "Dr. Okafor", "NP Lindqvist"]
BUNDLES = [["99213"], ["99214", "93000"], ["99203", "36415", "85025", "80053"], ["99395", "90471", "90686"],
           ["99213", "J1030", "96372"], ["99214", "71046"], ["99213", "17000"], ["99203", "11102"], ["99213", "81002"]]


def build(seed=1201, n=120):
    rnd = random.Random(seed)
    base = date(2026, 11, 1)
    enc, chg = [], []
    for k in range(1, n + 1):
        dos = base + timedelta(days=rnd.randint(0, 27))
        services = list(rnd.choice(BUNDLES))
        eid = f"E{3000 + k}"
        enc.append({"encounter_id": eid, "dos": dos.isoformat(), "provider": rnd.choice(PROVIDERS), "services": ";".join(services)})
        for s in services:
            chg.append({"encounter_id": eid, "cpt": s, "units": 1, "charge_date": (dos + timedelta(days=rnd.randint(0, 3))).isoformat(),
                        "amount": f"{FEES[s]:.2f}"})
    by = {}
    for c in chg:
        by.setdefault(c["encounter_id"], []).append(c)

    def drop(eid, cpt):
        chg.remove(next(c for c in by[eid] if c["cpt"] == cpt))
        by[eid] = [c for c in by[eid] if c["cpt"] != cpt]

    # planted problems (indexes chosen by scanning for suitable encounters, deterministic)
    def find(code, also=None, skip=0):
        hits = [e["encounter_id"] for e in enc[3:] if code in e["services"].split(";")
                and (also is None or also in e["services"].split(";"))]
        return hits[skip]
    drop(find("99214", "93000"), "93000")                         # missed charge
    drop(find("99214", "71046"), "99214")                         # missed E/M
    for eid in [e["encounter_id"] for e in enc[:3]]:              # three encounters never billed
        chg[:] = [c for c in chg if c["encounter_id"] != eid]
        by[eid] = []
    drop(find("J1030", "96372"), "96372")                                  # drug without administration (still documented, so missed + companion)
    tgt = next(e for e in enc[3:] if e["services"] == "99213")
    chg.append({"encounter_id": tgt["encounter_id"], "cpt": "99214", "units": 1, "charge_date": tgt["dos"], "amount": "190.00"})  # unsupported
    dup = next(c for c in chg if c["cpt"] == "99213")
    chg.append(dict(dup))                                         # duplicate
    late = next(c for c in chg if c["cpt"] == "85025")
    late["charge_date"] = (date.fromisoformat(next(e["dos"] for e in enc if e["encounter_id"] == late["encounter_id"])) + timedelta(days=31)).isoformat()
    zero = next(c for c in chg if c["cpt"] == "81002")
    zero["amount"] = "0.00"
    early = next(c for c in chg if c["cpt"] == "71046")
    early["charge_date"] = (date.fromisoformat(next(e["dos"] for e in enc if e["encounter_id"] == early["encounter_id"])) - timedelta(days=2)).isoformat()
    for e in enc[3:]:                                             # drug billed AND documented without any administration code
        sv = e["services"].split(";")
        if "J1030" in sv and "96372" in sv and e["encounter_id"] != find("J1030", "96372"):
            e["services"] = ";".join(x for x in sv if x != "96372")
            chg[:] = [c for c in chg if not (c["encounter_id"] == e["encounter_id"] and c["cpt"] == "96372")]
            break
    chg.append({"encounter_id": "E9999", "cpt": "99213", "units": 1, "charge_date": "2026-11-20", "amount": "130.00"})  # orphan
    return enc, chg


def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    os.makedirs("data", exist_ok=True)
    enc, chg = build()
    write("data/encounters.csv", enc, ["encounter_id", "dos", "provider", "services"])
    write("data/charges.csv", chg, ["encounter_id", "cpt", "units", "charge_date", "amount"])
    write("data/fee_schedule.csv", [{"cpt": k, "amount": f"{v:.2f}"} for k, v in FEES.items()], ["cpt", "amount"])
    print(f"wrote data/encounters.csv ({len(enc)}), data/charges.csv ({len(chg)}), data/fee_schedule.csv ({len(FEES)})")


if __name__ == "__main__":
    main()

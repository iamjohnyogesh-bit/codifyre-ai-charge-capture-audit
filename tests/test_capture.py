import csv
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import capture_audit as ca  # noqa: E402
import capture_cli  # noqa: E402
import capture_dashboard  # noqa: E402
import gen_sample  # noqa: E402

D = date(2026, 11, 10)


def enc(eid="E1", services=("99213",), dos=D, provider="Dr A"):
    return {"encounter_id": eid, "dos": dos, "provider": provider, "services": list(services)}


def chg(eid="E1", cpt="99213", amount=130.0, units=1, cd=D):
    return {"encounter_id": eid, "cpt": cpt, "units": units, "charge_date": cd, "amount": amount}


FEES = {"99213": 130.0, "99214": 190.0, "96372": 42.0, "J1030": 28.0, "93005": 30.0, "93010": 18.0, "36415": 12.0, "85025": 18.0}


def types(res):
    return sorted(f["type"] for f in res["findings"])


class RuleTests(unittest.TestCase):
    def test_clean(self):
        r = ca.audit([enc()], [chg()], FEES)
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["summary"]["clean_rate"], 100.0)

    def test_no_charges(self):
        r = ca.audit([enc(services=("99213", "36415"))], [], FEES)
        self.assertEqual(types(r), ["no_charges"])
        self.assertEqual(r["summary"]["revenue_at_risk"], 142.0)

    def test_encounter_without_services_and_charges_is_not_flagged(self):
        self.assertEqual(ca.audit([enc(services=())], [], FEES)["findings"], [])

    def test_missed_charge(self):
        r = ca.audit([enc(services=("99213", "36415"))], [chg()], FEES)
        self.assertEqual(types(r), ["missed_charge"])
        self.assertEqual(r["findings"][0]["amount"], 12.0)

    def test_unsupported_charge(self):
        r = ca.audit([enc()], [chg(), chg(cpt="99214", amount=190.0)], FEES)
        self.assertEqual(types(r), ["unsupported_charge"])
        self.assertEqual(r["summary"]["overbilling_exposure"], 190.0)

    def test_duplicate(self):
        r = ca.audit([enc()], [chg(), chg()], FEES)
        self.assertEqual(types(r), ["duplicate_charge"])
        self.assertEqual(r["summary"]["overbilling_exposure"], 130.0)

    def test_same_code_different_units_not_duplicate(self):
        r = ca.audit([enc(services=("96372",))], [chg(cpt="96372", amount=42.0), chg(cpt="96372", amount=84.0, units=2)], FEES)
        self.assertNotIn("duplicate_charge", types(r))

    def test_late_and_boundary(self):
        late = date(2026, 11, 25)       # 15 days
        self.assertEqual(types(ca.audit([enc()], [chg(cd=late)], FEES)), ["late_charge"])
        edge = date(2026, 11, 24)       # exactly 14 days is allowed
        self.assertEqual(ca.audit([enc()], [chg(cd=edge)], FEES)["findings"], [])
        r = ca.audit([enc()], [chg(cd=late)], FEES, ca.Config(late_days=30))
        self.assertEqual(r["findings"], [])

    def test_before_dos(self):
        self.assertEqual(types(ca.audit([enc()], [chg(cd=date(2026, 11, 8))], FEES)), ["charge_before_dos"])

    def test_zero_amount_priced_from_fee_schedule(self):
        r = ca.audit([enc()], [chg(amount=0.0)], FEES)
        self.assertEqual(types(r), ["zero_amount"])
        self.assertEqual(r["summary"]["revenue_at_risk"], 130.0)

    def test_orphan(self):
        r = ca.audit([enc()], [chg(), chg(eid="E404")], FEES)
        self.assertEqual(types(r), ["orphan_charge"])

    def test_companion_drug_without_admin(self):
        r = ca.audit([enc(services=("J1030",))], [chg(cpt="J1030", amount=28.0)], FEES)
        self.assertEqual(types(r), ["missing_companion"])
        self.assertEqual(r["findings"][0]["amount"], 42.0)

    def test_companion_satisfied(self):
        r = ca.audit([enc(services=("J1030", "96372"))], [chg(cpt="J1030", amount=28.0), chg(cpt="96372", amount=42.0)], FEES)
        self.assertEqual(r["findings"], [])

    def test_companion_documented_but_unbilled_reported_once(self):
        r = ca.audit([enc(services=("J1030", "96372"))], [chg(cpt="J1030", amount=28.0)], FEES)
        self.assertEqual(types(r), ["missed_charge"])

    def test_ecg_pair_and_venipuncture(self):
        r = ca.audit([enc(services=("93005",))], [chg(cpt="93005", amount=30.0)], FEES)
        self.assertEqual(types(r), ["missing_companion"])
        r = ca.audit([enc(services=("36415",))], [chg(cpt="36415", amount=12.0)], FEES)
        self.assertEqual(types(r), ["missing_companion"])
        r = ca.audit([enc(services=("36415", "85025"))], [chg(cpt="36415", amount=12.0), chg(cpt="85025", amount=18.0)], FEES)
        self.assertEqual(r["findings"], [])

    def test_j_modifier_like_code_ignored(self):
        r = ca.audit([enc(services=("JW",))], [chg(cpt="JW", amount=1.0)], FEES)
        self.assertEqual(r["findings"], [])

    def test_codes_are_normalized(self):
        r = ca.audit([enc(services=("j1030", " 96372 "))], [chg(cpt=" j1030 ", amount=28.0), chg(cpt="96372", amount=42.0)], FEES)
        self.assertEqual(r["findings"], [])

    def test_severity_sorting_and_provider_rollup(self):
        r = ca.audit([enc("E1", ("99213", "36415"), provider="Dr A"), enc("E2", ("99213",), provider="Dr B")],
                     [chg("E1"), chg("E2", cd=date(2026, 12, 20))], FEES)
        self.assertEqual(r["findings"][0]["severity"], "high")
        a = next(p for p in r["providers"] if p["provider"] == "Dr A")
        self.assertEqual((a["findings"], a["at_risk"]), (1, 12.0))


class LoadTests(unittest.TestCase):
    def write(self, head, rows):
        fh = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)
        fh.close()
        return fh.name

    def test_encounter_services_separators(self):
        p = self.write(["encounter_id", "dos", "provider", "services"], [("E1", "11/10/2026", "A", "99213; 36415|85025,80053")])
        self.assertEqual(ca.load_encounters(p)[0]["services"], ["99213", "36415", "85025", "80053"])

    def test_errors(self):
        p = self.write(["encounter_id", "dos", "provider", "services"],
                       [("E1", "2026-11-10", "A", "99213"), ("E1", "2026-11-10", "A", "99213"), ("E3", "nope", "A", "99213"), ("", "2026-11-10", "A", "")])
        with self.assertRaises(ca.DataError) as cm:
            ca.load_encounters(p)
        for part in ("row 3", "row 4", "row 5", "duplicate"):
            self.assertIn(part, str(cm.exception))

    def test_missing_columns(self):
        with self.assertRaises(ca.DataError):
            ca.load_charges(self.write(["encounter_id", "cpt"], [("E1", "99213")]))

    def test_charges_parse_amounts_and_units(self):
        p = self.write(["encounter_id", "cpt", "charge_date", "amount", "units"], [("E1", "99213", "2026-11-10", "$1,130.50", "2")])
        c = ca.load_charges(p)[0]
        self.assertEqual((c["amount"], c["units"]), (1130.5, 2))

    def test_fee_schedule_error(self):
        with self.assertRaises(ca.DataError):
            ca.load_fees(self.write(["cpt", "amount"], [("99213", "abc")]))


class EndToEndTests(unittest.TestCase):
    def test_sample_deterministic(self):
        self.assertEqual(gen_sample.build(), gen_sample.build())

    def sample_files(self):
        d = tempfile.mkdtemp()
        e, c = gen_sample.build()
        gen_sample.write(os.path.join(d, "e.csv"), e, ["encounter_id", "dos", "provider", "services"])
        gen_sample.write(os.path.join(d, "c.csv"), c, ["encounter_id", "cpt", "units", "charge_date", "amount"])
        gen_sample.write(os.path.join(d, "f.csv"), [{"cpt": k, "amount": v} for k, v in gen_sample.FEES.items()], ["cpt", "amount"])
        return d

    def test_sample_findings(self):
        d = self.sample_files()
        r = ca.audit(ca.load_encounters(os.path.join(d, "e.csv")), ca.load_charges(os.path.join(d, "c.csv")), ca.load_fees(os.path.join(d, "f.csv")))
        s = r["summary"]
        self.assertEqual((s["encounters"], s["charge_lines"], s["findings"], s["encounters_flagged"]), (120, 258, 13, 10))
        self.assertEqual((s["revenue_at_risk"], s["overbilling_exposure"]), (997.0, 450.0))
        self.assertEqual(set(s["by_type"]), {"no_charges", "missed_charge", "unsupported_charge", "duplicate_charge", "orphan_charge",
                                             "charge_before_dos", "late_charge", "zero_amount", "missing_companion"})

    def test_cli_outputs(self):
        d = self.sample_files()
        out = os.path.join(d, "out")
        code = capture_cli.main([os.path.join(d, "e.csv"), os.path.join(d, "c.csv"), "--fees", os.path.join(d, "f.csv"), "--out", out,
                                 "--json", os.path.join(out, "a.json"), "--html", os.path.join(out, "d.html")])
        self.assertEqual(code, 0)
        with open(os.path.join(out, "d.html"), encoding="utf-8") as fh:
            page = fh.read()
        for needle in ("theme-toggle", "Codifyre AI", "localStorage", "Revenue at risk"):
            self.assertIn(needle, page)
        with open(os.path.join(out, "findings.csv"), newline="") as fh:
            self.assertEqual(len(list(csv.DictReader(fh))), 13)

    def test_cli_error(self):
        self.assertEqual(capture_cli.main(["/nope.csv", "/nope2.csv"]), 2)

    def test_dashboard_escapes(self):
        r = ca.audit([enc(provider="<i>x</i>", services=("99213", "36415"))], [chg()], FEES)
        self.assertNotIn("<i>x</i>", capture_dashboard.render(r))


if __name__ == "__main__":
    unittest.main()

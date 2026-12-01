# Codifyre AI - Charge Capture Audit

> Compare what was documented with what was billed. Find missed charges, unsupported and duplicate lines, late entries and missing companion codes, and put a dollar value on the leakage. Zero dependencies.

**Codifyre AI** builds practical open-source tooling. Day 8 of the daily build series, after the [subscription audit](https://github.com/iamjohnyogesh-bit/codifyre-ai-subscription-audit), [eligibility 270/271](https://github.com/iamjohnyogesh-bit/codifyre-ai-eligibility-270-271), [prior auth tracker](https://github.com/iamjohnyogesh-bit/codifyre-ai-prior-auth-tracker), [AR aging report](https://github.com/iamjohnyogesh-bit/codifyre-ai-ar-aging-report), [ERA 835 parser](https://github.com/iamjohnyogesh-bit/codifyre-ai-era-835-parser), [claim scrubber](https://github.com/iamjohnyogesh-bit/codifyre-ai-clean-claim-scrubber) and [denial analytics](https://github.com/iamjohnyogesh-bit/codifyre-ai-denial-management-analytics). Day 8 answers: what did we do and never bill?

## What it checks

| Finding | Meaning | Counts as |
|---|---|---|
| `no_charges` | encounter has documented services, nothing billed | revenue at risk |
| `missed_charge` | a documented code has no charge line | revenue at risk |
| `missing_companion` | billed code normally needs another (drug J-code without an administration code, ECG tracing without interpretation, venipuncture without a lab, vaccine administration without a vaccine) | revenue at risk |
| `zero_amount` | charge line with no amount (priced from your fee schedule) | revenue at risk |
| `unsupported_charge` | billed but not documented | overbilling exposure |
| `duplicate_charge` | same code and units billed twice on one encounter | overbilling exposure |
| `orphan_charge` | charge for an encounter that does not exist | overbilling exposure |
| `late_charge` | entered more than 14 days after the date of service (`--late-days`) | timeliness |
| `charge_before_dos` | charge dated before the service | data quality |

Outputs: console summary, `findings.csv`, `providers.csv` (findings per 100 encounters and dollars at risk), JSON, and an HTML dashboard (dark default, light toggle remembered per visitor).

## Quickstart

```bash
python3 gen_sample.py     # synthetic encounters, charges and fee schedule in data/
python3 capture_cli.py data/encounters.csv data/charges.csv --fees data/fee_schedule.csv --out out --json out/audit.json --html out/dashboard.html
python3 -m unittest discover -s tests -v    # 28 tests
```

## Input files

- `encounters.csv`: `encounter_id, dos, provider, services` (services are the documented codes, separated by `;`, `,` or `|`)
- `charges.csv`: `encounter_id, cpt, charge_date` plus optional `units, amount`
- `fee_schedule.csv` (optional): `cpt, amount`, used to price missed charges

Dates are `YYYY-MM-DD` or `MM/DD/YYYY`. Bad rows are reported together with row numbers.

## Sample output

```
Encounters     : 120   charge lines: 258   flagged: 10 (clean 91.7%)
Findings       : 13
Revenue at risk: $997.00 (missed or unpriced charges)
Overbilling    : $450.00 (unsupported, duplicate or orphan lines)

  high   no_charges         E3003   99395,90471,90 $  310.00  3 documented service(s), nothing billed
  high   unsupported_charge E3005   99214          $  190.00  billed but not documented
  medium missing_companion  E3051   J1030          $   42.00  drug billed without an administration code
```

## Customizing the companion rules

`COMPANION_RULES` at the top of `capture_audit.py` is a plain list of `(trigger prefix, expected prefixes, reason)`. Add your own specialty rules there, or pass `Config(rules=[...])`.

## Layout

```
capture_audit.py      loading, validation, rules, rollups
capture_cli.py        command line, CSV/JSON exports
capture_dashboard.py  HTML dashboard with dark/light toggle
gen_sample.py         deterministic synthetic clinic data with planted problems
tests/                28 unit tests
data/                 sample encounters, charges and fee schedule
```

## Limits

The companion rules are common examples, not a coding rulebook, and the tool only compares documented codes with billed codes. It does not read clinical notes or check medical necessity. Treat findings as review leads for a coder or compliance officer. Real encounter files contain PHI: keep them out of version control (`out/` is git-ignored).

## License

MIT. Copyright (c) 2026 Yogesh Ramasubbu.

Built by Codifyre AI.

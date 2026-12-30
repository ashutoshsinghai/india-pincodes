#!/usr/bin/env python3
"""Check that no post-office row was lost when parsing the PDFs.

  python scripts/verify.py

For every state:
  candidates  = lines in the extracted text that look like a data row
                (6-digit pincode + Delivery marker + office-type token)
  parsed      = rows actually written to data/states/<slug>.csv
  diff        = candidates - parsed. Anything >0 is a parser miss.

Exit code 0 when every state matches. Writes verify-report.json alongside
data/all_india_pincodes.csv.
"""
import argparse, csv, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "plan.json"
PDF_DIR = ROOT / "pdfs"
STATES_DIR = ROOT / "data" / "states"
REPORT = ROOT / "data" / "verify-report.json"

OFFICE_TYPES = r"HO|SO|BO|PO|EDSO|EDBO|SPCC|BPC|RMS"
CANDIDATE = re.compile(
    rf"\b\d{{6}}\b.*?\b(Delivery|Non-Delivery)\b.*?\b({OFFICE_TYPES})\b", re.I
)


def candidates_for(slug):
    pdf = PDF_DIR / f"{slug}.pdf"
    txt = PDF_DIR / f"{slug}.txt"
    if not txt.exists() or txt.stat().st_mtime < pdf.stat().st_mtime:
        subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)
    return sum(1 for ln in txt.read_text().splitlines() if CANDIDATE.search(ln))


def parsed_for(slug):
    with open(STATES_DIR / f"{slug}.csv") as f:
        return sum(1 for _ in f) - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="check a single state (slug)")
    args = ap.parse_args()

    plan = json.loads(PLAN.read_text())
    if args.only:
        plan = [p for p in plan if p["slug"] == args.only]

    rows, total_c, total_p = [], 0, 0
    print(f"{'State':22} {'candidates':>10} {'parsed':>8} {'diff':>6}  loss%")
    print("-" * 60)
    for p in plan:
        c = candidates_for(p["slug"])
        q = parsed_for(p["slug"])
        diff = c - q
        pct = (diff / c * 100) if c else 0
        flag = "  MISS" if diff else ""
        print(f"{p['state']:22} {c:>10,} {q:>8,} {diff:>6}  {pct:5.2f}%{flag}")
        rows.append({"state": p["state"], "slug": p["slug"], "candidates": c, "parsed": q, "missed": diff})
        total_c += c
        total_p += q
    print("-" * 60)
    total_diff = total_c - total_p
    print(f"{'TOTAL':22} {total_c:>10,} {total_p:>8,} {total_diff:>6}  {total_diff / total_c * 100:5.2f}%")

    REPORT.write_text(json.dumps(
        {"total_candidates": total_c, "total_parsed": total_p, "total_missed": total_diff, "states": rows},
        indent=2,
    ))
    print(f"\nreport: {REPORT.relative_to(ROOT)}")
    sys.exit(0 if total_diff == 0 else 1)


if __name__ == "__main__":
    main()

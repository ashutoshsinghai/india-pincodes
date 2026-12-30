#!/usr/bin/env python3
"""Parse every PDF under pdfs/ into one CSV per state, then union them all.

  python scripts/parse.py [--only odisha]

Writes:
  data/states/<slug>.csv       — one row per post office
  data/all_india_pincodes.csv  — all states, same schema, concatenated

Requires `pdftotext` on PATH (comes with poppler-utils; `brew install poppler`
on macOS, `apt install poppler-utils` on Debian/Ubuntu).
"""
import argparse, concurrent.futures as cf, csv, json, re, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "plan.json"
PDF_DIR = ROOT / "pdfs"
STATES_DIR = ROOT / "data" / "states"
UNION = ROOT / "data" / "all_india_pincodes.csv"

HEADER = [
    "office_name", "pincode", "delivery_status",
    "office_type", "circle", "region", "division",
]

OFFICE_TYPES = r"HO|SO|BO|PO|EDSO|EDBO|SPCC|BPC|RMS"

PAT_STRICT = re.compile(
    rf"(.+?)\s+(\d{{6}})\s+(Delivery|Non-Delivery)\s+({OFFICE_TYPES})"
    rf"\s+(.+?)\s{{2,}}(\S.+?)\s{{2,}}(\S.+)$"
)
PAT_LOOSE = re.compile(
    rf"(.+?)\s+(\d{{6}})\s+(Delivery|Non-Delivery)\s+({OFFICE_TYPES})"
    rf"\s+(\S.+?circle)\s+(\S.+?Region)\s+(\S.+?Division)",
    re.I,
)
PAT_TAIL = re.compile(
    rf"(.+?)\s+(\d{{6}})\s+(Delivery|Non-Delivery)\s+({OFFICE_TYPES})\s+(.+?)$"
)


def parse_one(state, slug):
    pdf = PDF_DIR / f"{slug}.pdf"
    txt = PDF_DIR / f"{slug}.txt"
    if not txt.exists() or txt.stat().st_mtime < pdf.stat().st_mtime:
        subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)

    rows = []
    for line in txt.read_text().splitlines():
        line = line.rstrip()
        if not line:
            continue
        m = PAT_STRICT.search(line) or PAT_LOOSE.search(line)
        if m:
            rows.append([g.strip() for g in m.groups()])
            continue
        m = PAT_TAIL.search(line)
        if not m:
            continue
        office, pin, deliv, otype, tail = (g.strip() for g in m.groups())
        parts = re.split(r"\s{2,}", tail)
        parts = (parts + ["", "", ""])[:3]
        rows.append([office, pin, deliv, otype, parts[0], parts[1], parts[2]])

    out = STATES_DIR / f"{slug}.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    return state, len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="run a single state (slug)")
    args = ap.parse_args()

    plan = json.loads(PLAN.read_text())
    if args.only:
        plan = [p for p in plan if p["slug"] == args.only]

    STATES_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(parse_one, p["state"], p["slug"]) for p in plan]
        for f in cf.as_completed(futs):
            state, n = f.result()
            print(f"  {state:22} {n:>7} offices")
    print(f"\nElapsed: {time.time() - t0:.1f}s")

    if not args.only:
        total = 0
        with open(UNION, "w", newline="") as fo:
            w = csv.writer(fo)
            w.writerow(HEADER)
            for p in plan:
                with open(STATES_DIR / f"{p['slug']}.csv") as fi:
                    next(fi)
                    for line in fi:
                        fo.write(line)
                        total += 1
        print(f"\nUnion: {UNION.relative_to(ROOT)} — {total:,} rows")


if __name__ == "__main__":
    main()

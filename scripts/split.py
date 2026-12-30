#!/usr/bin/env python3
"""Split data/pincodes_enriched.csv into one CSV per state under data/states/.

  python scripts/split.py

State keying uses `state_lgd` when present (36 LGD-canonical buckets) and
falls back to `statename_source` normalised otherwise (catches the 713
rows with an empty LGD state). Output filenames match india-boundaries
slugs, so a reader can map a state slug across the three repos.
"""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "pincodes_enriched.csv"
OUT_DIR = ROOT / "data" / "states"
LGD_DB = Path.home() / "Desktop" / "Open Source" / "lgd-india" / "data" / "lgd.sqlite"


def slug(name):
    name = re.sub(r"[^A-Za-z0-9]+", "-", name.lower()).strip("-")
    return name


def main():
    import sqlite3
    code_to_slug, code_to_name = {}, {}
    with sqlite3.connect(LGD_DB) as c:
        for state_slug, state_name, lgd in c.execute(
            "SELECT state_slug, state_name, lgd_state_code FROM states"
        ):
            code_to_slug[int(lgd)] = state_slug
            code_to_name[int(lgd)] = state_name

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    files, counts = {}, {}
    with open(SRC, newline="") as fi:
        r = csv.DictReader(fi)
        header = r.fieldnames
        for row in r:
            code = row.get("state_lgd")
            if code and code.strip():
                s = code_to_slug.get(int(code)) or slug(row["statename_source"] or "unknown")
            else:
                s = slug(row["statename_source"] or "unknown")
            if s not in files:
                f = (OUT_DIR / f"{s}.csv").open("w", newline="")
                w = csv.DictWriter(f, fieldnames=header)
                w.writeheader()
                files[s] = (f, w)
                counts[s] = 0
            files[s][1].writerow(row)
            counts[s] += 1
    for f, _ in files.values():
        f.close()

    print(f"wrote {len(counts)} state CSVs to {OUT_DIR.relative_to(ROOT)}/")
    for s, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {s:38} {n:>7,}")
    total = sum(counts.values())
    with open(SRC) as f:
        src_total = sum(1 for _ in csv.reader(f)) - 1
    assert total == src_total, f"row-count mismatch: split {total:,} vs source {src_total:,}"
    print(f"\nTotal: {total:,} rows (lossless split)")


if __name__ == "__main__":
    main()

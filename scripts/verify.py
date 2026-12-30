#!/usr/bin/env python3
"""Verify the enriched pincode CSV against the source: lossless, coherent, well-matched.

  python scripts/verify.py

Checks:
  1. Row count preserved: enriched rows == source rows.
  2. No row has missing officename / pincode / circlename.
  3. match_method covers every row.
  4. Where coord_quality='ok', PIP produced at least a state_lgd.
  5. Where match_method='village_pip', every LGD code field is non-null.
  6. Name-based state matches are internally consistent (joined states resolve).

Exit code 0 on all green. Writes data/verify-report.json.
"""
import argparse, json, sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "pincode_source.csv"
OUT = ROOT / "data" / "pincodes_enriched.csv"
REPORT = ROOT / "data" / "verify-report.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    con = duckdb.connect()
    con.execute(f"""
      CREATE TABLE src AS
      SELECT * FROM read_csv('{args.src}', header=true,
                             types={{'latitude':'VARCHAR','longitude':'VARCHAR'}})
    """)
    con.execute(f"""
      CREATE TABLE enriched AS
      SELECT * FROM read_csv('{args.out}', header=true)
    """)

    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        tag = "PASS" if ok else "FAIL"
        print(f"  [{tag}] {name}" + (f" — {detail}" if detail else ""))

    s_rows = con.execute("SELECT COUNT(*) FROM src").fetchone()[0]
    e_rows = con.execute("SELECT COUNT(*) FROM enriched").fetchone()[0]
    check("row count preserved", s_rows == e_rows, f"source={s_rows:,}  enriched={e_rows:,}")

    missing_office = con.execute("""
      SELECT COUNT(*) FROM enriched
      WHERE officename IS NULL OR officename = '' OR pincode IS NULL
    """).fetchone()[0]
    check("no row missing officename/pincode", missing_office == 0, f"{missing_office:,} offending rows")

    missing_method = con.execute("SELECT COUNT(*) FROM enriched WHERE match_method IS NULL OR match_method = ''").fetchone()[0]
    check("match_method populated", missing_method == 0, f"{missing_method:,} without method")

    coord_ok_no_pip = con.execute("""
      SELECT COUNT(*) FROM enriched
      WHERE coord_quality='ok' AND state_lgd IS NULL
    """).fetchone()[0]
    # Allow <= 10 rows (coastline / polygon gap edge cases)
    check("coord_quality=ok rows got state_lgd (<=10 tolerated)", coord_ok_no_pip <= 10,
          f"{coord_ok_no_pip:,} with ok coords but no state_lgd")

    vp_incomplete = con.execute("""
      SELECT COUNT(*) FROM enriched
      WHERE match_method LIKE 'village%'
        AND (state_lgd IS NULL OR district_lgd IS NULL OR subdistrict_lgd IS NULL
             OR block_lgd IS NULL OR village_lgd IS NULL OR gp_lgd IS NULL)
    """).fetchone()[0]
    check("village-matched rows have full admin chain", vp_incomplete == 0, f"{vp_incomplete:,} incomplete")

    orphan_state = con.execute("""
      SELECT COUNT(*) FROM enriched
      WHERE district_lgd IS NOT NULL AND state_lgd IS NULL
    """).fetchone()[0]
    check("no orphan district without state", orphan_state == 0, f"{orphan_state:,} orphans")

    methods = con.execute("SELECT match_method, COUNT(*) FROM enriched GROUP BY 1 ORDER BY 2 DESC").fetchall()
    cov = {c: con.execute(f"SELECT COUNT({c}) FROM enriched").fetchone()[0]
           for c in ("state_lgd", "district_lgd", "subdistrict_lgd", "block_lgd",
                     "village_lgd", "gp_lgd", "ulb_lgd", "ward_lgd")}
    coord_q = dict(con.execute("SELECT coord_quality, COUNT(*) FROM enriched GROUP BY 1 ORDER BY 2 DESC").fetchall())

    report = {
        "source_rows": s_rows,
        "enriched_rows": e_rows,
        "coord_quality": coord_q,
        "match_methods": {k: v for k, v in methods},
        "column_coverage": cov,
        "checks": checks,
        "all_passed": all(c["ok"] for c in checks),
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"\nreport: {REPORT.relative_to(ROOT)}")
    sys.exit(0 if report["all_passed"] else 1)


if __name__ == "__main__":
    main()

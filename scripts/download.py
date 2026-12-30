#!/usr/bin/env python3
"""Download every state's pincode PDF from India Post.

  python scripts/download.py [--only odisha] [--workers 6]

Reads plan.json at the repo root and writes pdfs/<slug>.pdf. Idempotent:
skips files that already exist and are larger than 10 KB.
"""
import argparse, concurrent.futures as cf, json, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "plan.json"
PDF_DIR = ROOT / "pdfs"


def download(row, force=False):
    out = PDF_DIR / f"{row['slug']}.pdf"
    if not force and out.exists() and out.stat().st_size > 10_000:
        return row["state"], out.stat().st_size, "cached"
    t0 = time.time()
    req = urllib.request.Request(
        row["url"],
        headers={"User-Agent": "india-pincodes (github.com/ashutoshsinghai/india-pincodes)"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        out.write_bytes(resp.read())
    return row["state"], out.stat().st_size, f"{time.time() - t0:.1f}s"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="run a single state (slug)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--force", action="store_true", help="redownload even if file exists")
    args = ap.parse_args()

    plan = json.loads(PLAN.read_text())
    if args.only:
        plan = [p for p in plan if p["slug"] == args.only]
        if not plan:
            sys.exit(f"no slug matches {args.only!r}")

    PDF_DIR.mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for state, size, took in ex.map(lambda r: download(r, args.force), plan):
            print(f"  {state:22} {size / 1e6:6.2f} MB  {took}")
    print(f"done, {len(plan)} files")


if __name__ == "__main__":
    main()

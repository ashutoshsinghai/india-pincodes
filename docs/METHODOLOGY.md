# Methodology

How every file in this repository was built.

## Source

India Post lists one PDF per postal circle at [indiapost.gov.in/rti/pincodelist](https://www.indiapost.gov.in/rti/pincodelist). Each PDF is a table with seven columns: office name, pincode, delivery status, office type, circle, region, division.

The page itself gates the "View" link behind a captcha, but the gated URLs are **server-rendered into the page's HTML** by Next.js. The actual download endpoint — `/api/documents/file/<id>` — is a plain, unauthenticated, CDN-cached PDF served via HTTP with no session, no cookie and no captcha token required. `plan.json` is the list of those 23 URLs; `scripts/download.py` just fetches them in parallel with a sensible User-Agent.

## Parsing

Each PDF has a consistent, machine-generated layout: columns are separated by multiple spaces, every real data row has a 6-digit pincode, a `Delivery` / `Non-Delivery` marker, and an office-type code (`HO`, `SO`, `BO`, …). `scripts/parse.py`:

1. Runs `pdftotext -layout` to turn each PDF into a plain-text file with spaces where the columns were.
2. Matches each line with one of three regexes (strict, loose, tail-only). The strict and loose regexes split cleanly into seven fields; the tail-only fallback handles a handful of rows where India Post's source PDF omits the region/division columns.
3. Writes one CSV per state and concatenates them into `data/all_india_pincodes.csv`.

## Verification

Parsing a PDF with regexes is lossy if you are not careful. `scripts/verify.py` runs a second, independent pass over the same text and counts **every line that semantically looks like a data row** — any 6-digit pincode plus a delivery marker plus an office-type token, anywhere on the line. That count is the ground truth of "rows this PDF contains".

A state is considered **clean** when `candidates == parsed`. For the build at commit time, this held for all 23 states: 156,925 of 156,925 rows parsed, zero loss. Re-run `python scripts/verify.py` after any change to the parser — the exit code is non-zero on any mismatch, and the full breakdown lands in `data/verify-report.json`.

## Reproducibility

```bash
# Prerequisites
brew install poppler            # macOS; `apt install poppler-utils` on Linux
python3 --version               # 3.9 or later

# Rebuild everything from scratch
python scripts/download.py       # ~1 min, 110 MB across 23 PDFs
python scripts/parse.py          # ~10 s
python scripts/verify.py         # ~5 s; exits 0 on clean run
python scripts/build_manifest.py # regenerates manifest.json with fresh SHA-256s
```

Every script is idempotent: `download.py` skips files larger than 10 KB, and `parse.py` re-runs `pdftotext` only if the PDF is newer than the extracted text.

## Why the PDFs are committed

The India Post document IDs in the URLs are opaque and have rotated in the past. Committing the PDFs (~110 MB in total) keeps the repository self-contained: anyone can reproduce the CSVs even if India Post rotates the IDs tomorrow. The `manifest.json` records every PDF's SHA-256 so freshness vs. that commit is auditable.

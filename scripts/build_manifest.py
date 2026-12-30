#!/usr/bin/env python3
"""Rebuild manifest.json at the repo root with every file's size, rows and SHA-256."""
import csv, hashlib, json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLAN = ROOT / "plan.json"
STATES_DIR = ROOT / "data" / "states"
PDF_DIR = ROOT / "pdfs"
UNION = ROOT / "data" / "all_india_pincodes.csv"
MANIFEST = ROOT / "manifest.json"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(path):
    with open(path) as f:
        return sum(1 for _ in f) - 1


def main():
    plan = json.loads(PLAN.read_text())
    states = []
    total_rows = 0
    for p in plan:
        csv_path = STATES_DIR / f"{p['slug']}.csv"
        pdf_path = PDF_DIR / f"{p['slug']}.pdf"
        n = rows(csv_path)
        total_rows += n
        states.append({
            "state": p["state"],
            "slug": p["slug"],
            "source_url": p["url"],
            "pdf": {
                "path": f"pdfs/{p['slug']}.pdf",
                "bytes": pdf_path.stat().st_size,
                "sha256": sha256(pdf_path),
            },
            "csv": {
                "path": f"data/states/{p['slug']}.csv",
                "rows": n,
                "bytes": csv_path.stat().st_size,
                "sha256": sha256(csv_path),
            },
        })

    manifest = {
        "built": date.today().isoformat(),
        "source": "https://www.indiapost.gov.in/rti/pincodelist",
        "circles": len(plan),
        "total_rows": total_rows,
        "union": {
            "path": "data/all_india_pincodes.csv",
            "rows": rows(UNION),
            "bytes": UNION.stat().st_size,
            "sha256": sha256(UNION),
        },
        "schema": [
            {"name": "office_name", "type": "string", "description": "Post office name, e.g. 'Seoni H.O'"},
            {"name": "pincode", "type": "string", "description": "6-digit Indian postal index number"},
            {"name": "delivery_status", "type": "string", "description": "'Delivery' or 'Non-Delivery'"},
            {"name": "office_type", "type": "string", "description": "HO, SO, BO, PO, EDSO, EDBO, SPCC, BPC, RMS"},
            {"name": "circle", "type": "string", "description": "India Post circle (state-level)"},
            {"name": "region", "type": "string", "description": "India Post region within a circle"},
            {"name": "division", "type": "string", "description": "India Post division (district-level)"},
        ],
        "states": states,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {MANIFEST.relative_to(ROOT)} — {len(states)} states, {total_rows:,} rows")


if __name__ == "__main__":
    main()

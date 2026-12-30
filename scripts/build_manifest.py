#!/usr/bin/env python3
"""Rebuild manifest.json at repo root: file sizes, row counts, SHA-256, and match stats."""
import hashlib, json, csv
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "pincode_source.csv"
OUT = ROOT / "data" / "pincodes_enriched.csv"
REPORT = ROOT / "data" / "verify-report.json"
MANIFEST = ROOT / "manifest.json"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(path):
    with open(path, newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def main():
    report = json.loads(REPORT.read_text())
    manifest = {
        "built": date.today().isoformat(),
        "description": "India Post pincode directory enriched with LGD administrative codes via spatial point-in-polygon and name matching.",
        "sources": {
            "pincode_directory": {
                "name": "All India Pincode Directory (Latitude and Longitude)",
                "publisher": "Department of Posts, Ministry of Communications, Government of India",
                "portal": "https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude",
                "licence": "GODL-India",
            },
            "lgd_codes": {
                "name": "Local Government Directory",
                "publisher": "Ministry of Panchayati Raj, Government of India",
                "portal": "https://lgdirectory.gov.in/",
                "licence": "GODL-India",
                "local_copy": "~/Desktop/Open Source/lgd-india",
            },
            "boundaries": {
                "name": "LGD administrative and SBM urban boundaries",
                "publisher": "NIC Bharatmaps and Swachh Bharat Mission (Urban), MoHUA",
                "redistributor": "bharatlas (bharatlas.com)",
                "licence": "CC0-1.0 for seven layers; CC-BY-4.0 for districts",
            },
        },
        "files": {
            "pincode_source.csv": {
                "path": "data/pincode_source.csv",
                "rows": rows(SRC),
                "bytes": SRC.stat().st_size,
                "sha256": sha256(SRC),
                "description": "Source file downloaded from data.gov.in. 11 columns, no admin codes.",
            },
            "pincodes_enriched.csv": {
                "path": "data/pincodes_enriched.csv",
                "rows": rows(OUT),
                "bytes": OUT.stat().st_size,
                "sha256": sha256(OUT),
                "description": "Enriched output. 28 columns: source + LGD codes + match provenance.",
            },
        },
        "states": sorted(
            [
                {
                    "slug": p.stem,
                    "path": f"data/states/{p.name}",
                    "rows": rows(p),
                    "bytes": p.stat().st_size,
                    "sha256": sha256(p),
                }
                for p in (ROOT / "data" / "states").glob("*.csv")
            ],
            key=lambda x: -x["rows"],
        ),
        "match_methods": report["match_methods"],
        "column_coverage": report["column_coverage"],
        "coord_quality": report["coord_quality"],
        "verification": {
            "all_passed": report["all_passed"],
            "checks": report["checks"],
        },
        "schema": [
            {"name": "circlename",       "from": "source", "type": "string"},
            {"name": "regionname",       "from": "source", "type": "string"},
            {"name": "divisionname",     "from": "source", "type": "string"},
            {"name": "officename",       "from": "source", "type": "string"},
            {"name": "pincode",          "from": "source", "type": "integer"},
            {"name": "officetype",       "from": "source", "type": "string"},
            {"name": "delivery",         "from": "source", "type": "string"},
            {"name": "district_source",  "from": "source", "type": "string", "description": "District name as India Post labels it (not an LGD canonical name)"},
            {"name": "statename_source", "from": "source", "type": "string"},
            {"name": "latitude_raw",     "from": "source", "type": "double"},
            {"name": "longitude_raw",    "from": "source", "type": "double"},
            {"name": "latitude",         "from": "cleaned", "type": "double", "description": "Normalised latitude; null if coord_quality != ok/swapped"},
            {"name": "longitude",        "from": "cleaned", "type": "double"},
            {"name": "coord_quality",    "from": "cleaned", "type": "enum", "values": ["ok", "swapped", "missing", "out_of_india"]},
            {"name": "state_lgd",        "from": "pip|name", "type": "integer", "description": "LGD state code"},
            {"name": "district_lgd",     "from": "pip|name", "type": "integer"},
            {"name": "subdistrict_lgd",  "from": "pip",     "type": "integer"},
            {"name": "subdistrict_name", "from": "pip",     "type": "string"},
            {"name": "block_lgd",        "from": "pip",     "type": "integer"},
            {"name": "block_name",       "from": "pip",     "type": "string"},
            {"name": "village_lgd",      "from": "pip",     "type": "integer"},
            {"name": "village_name",     "from": "pip",     "type": "string"},
            {"name": "gp_lgd",           "from": "pip",     "type": "integer", "description": "Gram Panchayat code"},
            {"name": "gp_name",          "from": "pip",     "type": "string"},
            {"name": "ulb_lgd",          "from": "pip",     "type": "integer", "description": "Urban Local Body code"},
            {"name": "ulb_name",         "from": "pip",     "type": "string"},
            {"name": "ward_lgd",         "from": "pip",     "type": "integer"},
            {"name": "ward_name",        "from": "pip",     "type": "string"},
            {"name": "match_method",     "from": "derived", "type": "enum",
             "values": ["village+ward_pip", "village_pip", "ward_pip", "district_pip", "name_district", "name_state", "unmatched"]},
        ],
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"wrote {MANIFEST.relative_to(ROOT)}  —  {manifest['files']['pincodes_enriched.csv']['rows']:,} enriched rows")


if __name__ == "__main__":
    main()

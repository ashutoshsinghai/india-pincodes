# Methodology

How `data/pincodes_enriched.csv` was built.

## Inputs

| Input | File | Rows |
|---|---|---|
| Pincode directory (coords) | `data/pincode_source.csv` from [data.gov.in](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude) | 165,627 |
| LGD code lookup | `~/Desktop/Open Source/lgd-india/data/lgd.sqlite` (states, districts) | 36 states, 826 districts |
| Boundary polygons | `~/Downloads/bharatlas/originals/*.parquet` (LGD_Villages, SBM_Wards, LGD_Districts) | 633k villages, 97k wards, 826 districts |

## Steps

1. **Load the source CSV** with lat/long parsed as doubles (null-safe via `nullstr='NA'`).
2. **Clean coordinates.** Classify every row into one of four buckets:
   - `ok` — both values inside India's bounding box (lat 6–37, lon 68–97).
   - `swapped` — source has longitude in the latitude column (791 rows).
   - `missing` — null lat or lon (12,015 rows).
   - `out_of_india` — values outside India's bbox and not an obvious swap (1,838 rows).
   For `swapped` rows the two values are exchanged. For `missing` and `out_of_india` the point is skipped from spatial joins.
3. **Village PIP.** For every row with usable coordinates, run a bounding-box prefilter against the village polygon layer and then `ST_Intersects` on the hits. The village layer carries the full LGD chain (state, district, sub-district, block, village, Gram Panchayat), so a village match populates six admin codes at once. Catches 94.1% of rows with coordinates.
4. **Ward PIP.** Independently intersect each point with the urban ward layer. Wards and villages are mostly non-overlapping (one is rural, one is urban), so this step mainly adds `ulb_lgd` and `ward_lgd` to the 14-16% of offices that sit in towns.
5. **District PIP.** For points that fall in gaps between village/ward polygons (coastline, notified-industrial areas, reservoir edges), intersect with the district polygon layer to still get `state_lgd` + `district_lgd`. Catches 98.8%.
6. **Name fallback.** For rows with no usable coordinates, normalise `statename_source` and `district_source` to lowercase alphanumeric keys and join against the LGD state/district name table.
7. **COALESCE** the results in order: village PIP → ward PIP → district PIP → name match. Write the output CSV.

Full pipeline runs in under 3 minutes end-to-end on a 2026 MacBook.

## Verification

`scripts/verify.py` runs six invariants over the output:

- row count preserved vs. source (165,627 → 165,627)
- no row is missing `officename` or `pincode`
- every row has a `match_method`
- no row with `coord_quality=ok` has an empty `state_lgd` (tolerance ≤ 10 for polygon-gap edge cases)
- every `village_pip` row has the full admin chain (state → district → sub-district → block → village → GP) non-null
- no row has a `district_lgd` without a `state_lgd`

Any failure exits non-zero and writes the diff into `data/verify-report.json`.

## Why the enrichment is lossless

The output CSV has **exactly one row per source row**. There is no row drop, no deduplication, no filtering. Every source row keeps:

- its original 11 columns (preserved as-is, including the original lat/long in `latitude_raw` / `longitude_raw`)
- an explicit `coord_quality` flag so downstream users can decide how to handle non-OK coords
- a `match_method` flag so users know whether a given LGD code came from a spatial match or a name-only join

If an LGD code is null, the row still carries `officename`, `pincode`, `circlename`, and whatever else the source provided.

## Reproducibility

```bash
# Prerequisites (macOS):
python3 -m pip install duckdb
# Linux: sudo apt install python3-pip; pip install duckdb

# Place the three inputs:
#   data/pincode_source.csv           (committed in this repo)
#   ~/Desktop/Open Source/lgd-india/data/lgd.sqlite    (from github.com/ashutoshsinghai/lgd-india)
#   ~/Downloads/bharatlas/originals/*.parquet          (from bharatlas.com)

python scripts/enrich.py          # ~3 min end-to-end
python scripts/verify.py          # exits 0 on clean build
python scripts/build_manifest.py  # updates manifest.json
```

All three input paths are hard-coded in `scripts/enrich.py`; adjust there if your layout differs.

## Why PIP against bharatlas and not against raw LGD boundaries

LGD does not publish geometry — it publishes codes and names. Bharatlas gathers the official geometry from NIC Bharatmaps and SBM (Urban) and attaches the matching LGD codes onto each feature. So a single bharatlas layer gives us both the shape (for PIP) and the LGD code (for the output column), without having to run a second name-match after the geometry join.

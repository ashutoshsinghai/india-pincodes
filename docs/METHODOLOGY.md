# Methodology

How `data/pincodes_enriched.csv` was built.

## Inputs

| Input | File | Rows |
|---|---|---|
| Pincode directory (coords, 11 cols) | `data/pincode_source.csv` from [data.gov.in](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude) | 165,627 |
| ISB IDP slim (coords + operational metadata, 10 cols) | `data/sources/isb_slim.csv` from [India Data Portal](https://indiadataportal.com/) | 164,128 |
| LGD code lookup | `~/Desktop/Open Source/lgd-india/data/lgd.sqlite` (states, districts) | 36 states, 826 districts |
| Boundary polygons | `~/Downloads/bharatlas/originals/*.parquet` (LGD_Villages, SBM_Wards, LGD_Districts) | 633k villages, 97k wards, 826 districts |

## Steps

### 1. Merge data.gov.in + ISB (`scripts/merge_isb.py`)

Produces `data/pincode_merged.csv` with per-row coord provenance.

Join is on `(officename, pincode)`. For each row:

1. Classify both the data.gov.in coord and the ISB coord into `valid` or `invalid` via India bbox check (lat 6-37, lon 68-97).
2. For each valid coord, PIP against the bharatlas district layer. Compare the district the point falls into against `district_source` (data.gov.in's declared district), both normalised to lowercase alphanumeric keys.
3. Decision rule:
   - Both land in the claimed district → **ISB wins** (ISB coords are closer to the actual office building; data.gov.in's are often district-centroid estimates).
   - Only ISB in district → ISB.
   - Only data.gov.in in district → data.gov.in.
   - Both in wrong district or both missing → prefer whichever has a coord at all; else `coord_source='none'`.
4. Attach the 6 ISB operational columns (`office_id`, `office_class`, `ho_name`, `so_name`, `working_hours`, `working_days`) to each matched row.
5. Write `data/pincode_merged.csv`: original 9 data.gov.in columns + `latitude_dgov` + `longitude_dgov` + chosen `latitude_final` + `longitude_final` + `coord_source` + 6 ISB columns.

Current breakdown of coord_source picks:
- `isb`: 151,183 (91.3%)
- `data.gov.in`: 12,799 (7.7%)
- `none`: 1,645 (1.0%)

For the 40,319 rows where both sources had valid coords but disagreed by >10 km, district PIP adjudicated: ISB correct in 15,905 cases, data.gov.in correct in 794, both in the same (correct) district in 18,369, both in wrong district in 5,082.

### 2. Enrich (`scripts/enrich.py`)

Produces `data/pincodes_enriched.csv`.

1. **Load the merged CSV** with the chosen lat/long.
2. **Village PIP.** For every row with usable coordinates, run a bounding-box prefilter against the village polygon layer and then `ST_Intersects` on the hits. The village layer carries the full LGD chain (state, district, sub-district, block, village, Gram Panchayat). Filters out "ghost" bharatlas polygons (`vil_lgd=0` or blank name) so rows that only hit a ghost fall through to coarser layers. Matches 90.4% of coord-bearing rows.
3. **Ward PIP.** Independently intersect each point with the urban ward layer. Mainly adds `ulb_lgd` and `ward_lgd` to the 9% of offices in towns.
4. **District PIP.** For points that fall in polygon gaps (coastline, notified-industrial areas, reservoir edges), intersect with the district polygon layer to still get `state_lgd` + `district_lgd`. Catches 99.9%.
5. **Name fallback.** For rows with no usable coordinates, normalise `statename_source` and `district_source` to lowercase alphanumeric keys and join against the LGD state/district name table.
6. **COALESCE** the results in order: village PIP → ward PIP → district PIP → name match. Write the output CSV.

Full pipeline (merge + enrich) runs in under 3 minutes end-to-end on a 2026 MacBook.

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

- its original 9 data.gov.in columns (preserved as-is)
- the original lat/long in `latitude_dgov` / `longitude_dgov`
- the chosen lat/long in `latitude` / `longitude` + `coord_source` so downstream users know which upstream it came from
- an explicit `coord_quality` flag
- a `match_method` flag so users know whether a given LGD code came from a spatial match or a name-only join

If an LGD code is null, the row still carries `officename`, `pincode`, `circlename`, and whatever else the source provided.

## Reproducibility

```bash
# Prerequisites (macOS):
python3 -m pip install duckdb
# Linux: sudo apt install python3-pip; pip install duckdb

# Place the inputs:
#   data/pincode_source.csv                            (committed in this repo)
#   data/sources/isb_slim.csv                          (committed in this repo)
#   ~/Desktop/Open Source/lgd-india/data/lgd.sqlite    (from github.com/ashutoshsinghai/lgd-india)
#   ~/Downloads/bharatlas/originals/*.parquet          (from bharatlas.com)

python scripts/merge_isb.py       # merges data.gov.in + ISB with provenance (~15s)
python scripts/enrich.py          # PIP + name-join (~3 min)
python scripts/verify.py          # exits 0 on clean build
python scripts/split.py           # splits into data/states/
python scripts/build_manifest.py  # updates manifest.json
```

## Why PIP against bharatlas and not against raw LGD boundaries

LGD does not publish geometry — it publishes codes and names. Bharatlas gathers the official geometry from NIC Bharatmaps and SBM (Urban) and attaches the matching LGD codes onto each feature. So a single bharatlas layer gives us both the shape (for PIP) and the LGD code (for the output column), without having to run a second name-match after the geometry join.

## Why we chose ISB coords where data.gov.in had valid ones too

A systematic evaluation on the 139,340 rows where both sources had a valid-looking coord found:

- 48.8% agreed within 1 km
- 71.1% agreed within 10 km
- 28.9% disagreed by more than 10 km

For the 28.9% disagreements, district-PIP adjudication (against each coord's containing district vs the claimed `district_source`) showed:

- 39.4% — only ISB's coord in the right district
- 2.0% — only data.gov.in's in the right district (20× fewer wins for data.gov)
- 45.6% — both coords in the right district (ISB preferred as more precise sub-district placement)
- 12.6% — neither in the right district (mostly LGD name normalisation issues like `NAYAGARH` vs `Nayagada`)

Verified against OSM/Nominatim for a sample: ISB's coord sits ~300-1,500 m from the matched village's polygon centroid, consistent with a real geocoded point (likely the post office building), not a centroid approximation.

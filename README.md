<div align="center">

# 📮 india-pincodes

### Every Indian post office, geocoded and tagged with LGD codes down to the village and ward.

**165,627 post offices across 36 states and UTs, each tagged with LGD administrative codes (state → district → sub-district → block → village → Gram Panchayat, or ward → ULB), derived by spatial point-in-polygon join over bharatlas boundary layers.**

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE) [![Data: GODL--India + CC--BY--4.0](https://img.shields.io/badge/data-GODL--India%20%2F%20CC--BY--4.0-green.svg)](LICENSE-DATA.md) [![Offices: 165,627](https://img.shields.io/badge/offices-165%2C627-orange.svg)](data/pincodes_enriched.csv) [![Village match: 80.7%](https://img.shields.io/badge/village%20match-80.7%25-blueviolet.svg)](manifest.json)

**[⬇️ All-India CSV](data/pincodes_enriched.csv)** &nbsp;·&nbsp; **[🗂️ Per-state CSVs](data/states/)** &nbsp;·&nbsp; **[🧭 Schema](docs/SCHEMA.md)** &nbsp;·&nbsp; **[📖 Methodology](docs/METHODOLOGY.md)** &nbsp;·&nbsp; **[🙏 Credits](#credits)**

</div>

---

## Why this exists

Every open pincode dataset in India stops at the state + district level. The data.gov.in CSV has latitudes and longitudes but no admin codes; the Local Government Directory (LGD) has the codes but no pincode join; bharatlas has the polygons but no office rows. If you want to answer "**which ward / Gram Panchayat / village is this post office in?**", you have to build the join yourself.

This repo builds it, once, and publishes the result.

- **One row per post office**, same count as the source (165,627).
- **LGD codes attached** by spatial point-in-polygon over the bharatlas boundary layers.
- **Match provenance recorded** on every row — you can see whether a code came from a village PIP, a ward PIP, a district PIP, or a name-only fallback.
- **Coordinate hygiene** built in — rows with missing, swapped or out-of-India coords are flagged, not silently mislocated.

## What is in `data/pincodes_enriched.csv`

Twenty-eight columns per row. Full reference in [docs/SCHEMA.md](docs/SCHEMA.md).

| Group | Columns |
|---|---|
| Source (data.gov.in) | `circlename`, `regionname`, `divisionname`, `officename`, `pincode`, `officetype`, `delivery`, `district_source`, `statename_source`, `latitude_raw`, `longitude_raw` |
| Cleaned | `latitude`, `longitude`, `coord_quality` |
| LGD admin codes | `state_lgd`, `district_lgd`, `subdistrict_lgd`, `subdistrict_name`, `block_lgd`, `block_name`, `village_lgd`, `village_name`, `gp_lgd`, `gp_name`, `ulb_lgd`, `ulb_name`, `ward_lgd`, `ward_name` |
| Provenance | `match_method` |

Sample rows:

```csv
Madhya Pradesh Circle,Indore Region,Indore Moffusil Division,Bijwad B.O,455440,BO,Delivery,DEWAS,MADHYA PRADESH,22.706868,76.569052,22.706868,76.569052,ok,23,402,3527,Kannod,3812,KANNOD,473725,Bijwad,136943,BIJWAD,,,,,village_pip
Madhya Pradesh Circle,Indore Region,Indore Moffusil Division,Bhamar,455459,BO,Delivery,DEWAS,MADHYA PRADESH,22.535499,76.684583,22.535499,76.684583,ok,23,402,3528,Satwas,3812,KANNOD,802252,Satwas (NP),0,"",802252,Satwas,6,Lal Bahadur Shastri Ward,village+ward_pip
```

## Per-state CSVs

For users who only need one state, the same schema is also published split by state under [`data/states/`](data/states/) — 36 LGD-canonical buckets plus `unknown.csv` for the 113 rows with no state information in the source. The split is lossless: the row counts add back to 165,627.

File naming matches the state slugs used in [india-boundaries](https://github.com/ashutoshsinghai/india-boundaries) and [lgd-india](https://github.com/ashutoshsinghai/lgd-india), so a state can be joined across all three repositories by its slug.

## How well it joins

| Column | Rows populated | % |
|---|---:|---:|
| `state_lgd` | 165,514 | 99.9% |
| `district_lgd` | 164,015 | 99.0% |
| `subdistrict_lgd`, `block_lgd`, `village_lgd`, `gp_lgd` | 133,645 | 80.7% |
| `ulb_lgd`, `ward_lgd` | 24,447 | 14.8% (urban offices) |

Note: this column coverage excludes "ghost" bharatlas polygons (unnamed polygons with `vil_lgd=0`). About 9,000 rows that would otherwise have been falsely tagged to a ghost polygon are now left with only district/sub-district-level codes via the `district_pip` and `ward_pip` fallbacks, which is more honest.

### Match methods

| Method | Rows | % |
|---|---:|---:|
| `village_pip` | ~115,000 | ~69.5% |
| `village+ward_pip` | ~18,500 | ~11.2% |
| `name_district` | 14,002 | 8.5% |
| `district_pip` | 12,679 | 7.7% |
| `ward_pip` | 3,689 | 2.2% |
| `name_state` | 1,499 | 0.9% |
| `unmatched` | 113 | 0.1% |

### Coordinate quality in the source

| Bucket | Rows |
|---|---:|
| `ok` (inside India bbox) | 150,983 |
| `missing` (null lat or lon) | 12,015 |
| `out_of_india` (bad values) | 1,838 |
| `swapped` (lat/lon exchanged in source) | 791 |

The 791 `swapped` rows are auto-corrected before PIP. The `missing` and `out_of_india` rows fall back to state/district name-match.

## How to use

### Quick lookups (DuckDB)

```bash
duckdb -c "SELECT officename, pincode, village_name, gp_name, district_lgd \
  FROM read_csv('data/pincodes_enriched.csv', header=true) \
  WHERE pincode = 480661"
```

### Join with an LGD-keyed dataset

```sql
-- Join to NFHS / Census / NHM data indexed by LGD district code
SELECT p.officename, p.pincode, d.cases_last_week
FROM read_csv('data/pincodes_enriched.csv', header=true) p
JOIN your_dataset d ON d.district_lgd = p.district_lgd;
```

### Find every post office in a Gram Panchayat

```sql
SELECT officename, village_name FROM read_csv('data/pincodes_enriched.csv', header=true)
WHERE gp_name = 'BIJWAD';
```

## Rebuild from scratch

```bash
pip install duckdb
# Make sure these local inputs exist:
#   data/pincode_source.csv                           (in this repo)
#   ~/Desktop/Open Source/lgd-india/data/lgd.sqlite  (from github.com/ashutoshsinghai/lgd-india)
#   ~/Downloads/bharatlas/originals/*.parquet         (from bharatlas.com)

python scripts/enrich.py          # ~3 min end-to-end
python scripts/split.py           # splits enriched output into data/states/
python scripts/verify.py          # exits 0 on clean build
python scripts/build_manifest.py  # updates manifest.json
```

Full step-by-step in [docs/METHODOLOGY.md](docs/METHODOLOGY.md).

## Verification

`scripts/verify.py` runs six invariants over the output (row count, admin-chain completeness, orphan check). For the current build they all pass; the full per-check report lives in `data/verify-report.json`.

## Repository layout

```
README.md             this page
manifest.json         source provenance, file SHA-256, match stats, schema
data/
  pincode_source.csv    the data.gov.in input (committed for reproducibility)
  pincodes_enriched.csv the enriched output (all-India, one row per office)
  states/               the enriched output split by state (36 + unknown.csv)
  verify-report.json    per-check PASS/FAIL from the last verify run
scripts/
  enrich.py           the PIP + name-join pipeline
  verify.py           invariant checks
  build_manifest.py   regenerates manifest.json
docs/
  SCHEMA.md           every column, type, source step
  METHODOLOGY.md      how the enrichment is actually built
LICENSE               MIT, for the code
LICENSE-DATA.md       the three data licences this derivative combines
ATTRIBUTION.md        how to credit the three publishers
```

## Licence

- **Code and documentation:** [MIT](LICENSE).
- **Data:** a derivative of three Government of India open datasets. Redistributed under the most-restrictive upstream licence (**CC-BY-4.0**, from the bharatlas districts layer). Details in [LICENSE-DATA.md](LICENSE-DATA.md).

This project is **not affiliated** with the Department of Posts, the Ministry of Panchayati Raj, the Ministry of Housing and Urban Affairs, NIC, bharatlas, or any Government of India body.

## Related

- **[data.gov.in — All India Pincode Directory](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude)** — the raw 11-column source without admin codes.
- **[lgd-india](https://github.com/ashutoshsinghai/lgd-india)** — this repo's LGD code lookup. Every LGD code here is cross-checkable there.
- **[india-boundaries](https://github.com/ashutoshsinghai/india-boundaries)** — the bharatlas polygons, cut state by state, that drive the spatial joins here.

## Credits

All the data is other people's work. This project only joins it.

- **[Department of Posts](https://www.indiapost.gov.in/)**, Ministry of Communications, Government of India — the pincode directory with coordinates.
- **[Local Government Directory](https://lgdirectory.gov.in/)**, Ministry of Panchayati Raj, Government of India — the canonical administrative codes and names.
- **[NIC Bharatmaps](https://bharatmaps.gov.in/)** and **[Swachh Bharat Mission (Urban)](https://sbmurban.org/)**, MoHUA — the boundary polygons.
- **[bharatlas](https://bharatlas.com)** — gathering the above geometry and publishing it in open formats.

If you use the data, please credit them. Suggested wording is in **[ATTRIBUTION.md](ATTRIBUTION.md)**.

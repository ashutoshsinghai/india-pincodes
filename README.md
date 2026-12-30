<div align="center">

# 📮 india-pincodes

### Every Indian post office, geocoded and tagged with LGD codes down to the village and ward.

**165,627 post offices across 36 states and UTs, each tagged with LGD administrative codes (state → district → sub-district → block → village → Gram Panchayat, or ward → ULB), derived by spatial point-in-polygon join over bharatlas boundary layers.**

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE) [![Data: GODL + ODC--By + CC--BY](https://img.shields.io/badge/data-GODL--India%20%2F%20ODC--By%20%2F%20CC--BY--4.0-green.svg)](LICENSE-DATA.md) [![Offices: 165,627](https://img.shields.io/badge/offices-165%2C627-orange.svg)](data/pincodes_enriched.csv) [![Village match: 89.5%](https://img.shields.io/badge/village%20match-89.5%25-blueviolet.svg)](manifest.json) [![Coord coverage: 99.0%](https://img.shields.io/badge/coord%20coverage-99.0%25-brightgreen.svg)](manifest.json)

**[⬇️ All-India CSV](data/pincodes_enriched.csv)** &nbsp;·&nbsp; **[🗂️ Per-state CSVs](data/states/)** &nbsp;·&nbsp; **[🧭 Schema](docs/SCHEMA.md)** &nbsp;·&nbsp; **[📖 Methodology](docs/METHODOLOGY.md)** &nbsp;·&nbsp; **[🙏 Credits](#credits)**

</div>

---

## Why this exists

Every open pincode dataset in India stops at the state + district level. The data.gov.in CSV has latitudes and longitudes but no admin codes; the Local Government Directory (LGD) has the codes but no pincode join; bharatlas has the polygons but no office rows. If you want to answer "**which ward / Gram Panchayat / village is this post office in?**", you have to build the join yourself.

This repo builds it, once, and publishes the result.

- **One row per post office**, same count as the source (165,627).
- **LGD codes attached** by spatial point-in-polygon over the bharatlas boundary layers.
- **Match provenance recorded** on every row — you can see whether a code came from a village PIP, a ward PIP, a district PIP, or a name-only fallback.
- **Per-row coordinate provenance** — `coord_source` tells you whether a row's coord came from data.gov.in or ISB's India Data Portal. Pick a subset by license if you need to.
- **Coordinate hygiene** built in — bad coords (wrong state/district on data.gov's side) are adjudicated by district PIP against the claimed district.

## What is in `data/pincodes_enriched.csv`

Thirty-six columns per row. Full reference in [docs/SCHEMA.md](docs/SCHEMA.md).

| Group | Columns |
|---|---|
| Source (data.gov.in) | `circlename`, `regionname`, `divisionname`, `officename`, `pincode`, `officetype`, `delivery`, `district_source`, `statename_source` |
| Coordinates | `latitude_dgov`, `longitude_dgov`, `latitude`, `longitude`, `coord_quality`, `coord_source` |
| Operational (ISB IDP, ODC-By 1.0) | `office_id`, `office_class`, `ho_name`, `so_name`, `working_hours`, `working_days` |
| LGD admin codes | `state_lgd`, `district_lgd`, `subdistrict_lgd`, `subdistrict_name`, `block_lgd`, `block_name`, `village_lgd`, `village_name`, `gp_lgd`, `gp_name`, `ulb_lgd`, `ulb_name`, `ward_lgd`, `ward_name` |
| Provenance | `match_method` |

## Per-state CSVs

For users who only need one state, the same schema is also published split by state under [`data/states/`](data/states/) — 36 LGD-canonical buckets plus `unknown.csv` for the few rows with no state information in the source. The split is lossless: the row counts add back to 165,627.

File naming matches the state slugs used in [india-boundaries](https://github.com/ashutoshsinghai/india-boundaries) and [lgd-india](https://github.com/ashutoshsinghai/lgd-india), so a state can be joined across all three repositories by its slug.

## How well it joins

| Column | Rows populated | % |
|---|---:|---:|
| `state_lgd` | 165,558 | 100.0% |
| `district_lgd` | 165,405 | 99.9% |
| `subdistrict_lgd`, `block_lgd`, `village_lgd`, `gp_lgd` | 148,255 | 89.5% |
| `ulb_lgd`, `ward_lgd` | 14,628 | 8.8% (urban offices) |

Note: coord coverage is 99.0% (164,982 rows have a valid lat/long), up from 91.6% in data.gov.in alone. The lift comes from filling 13,853 rows whose data.gov.in coord was null or out-of-India with ISB India Data Portal's geocoded coord. For rows where both sources had a coord but they disagreed by >10 km, district-PIP adjudication was used and ISB was chosen for 15,905 of those cases.

### Match methods

| Method | Rows | % |
|---|---:|---:|
| `village_pip` | 136,040 | 82.1% |
| `district_pip` | 13,204 | 8.0% |
| `village+ward_pip` | 12,215 | 7.4% |
| `ward_pip` | 2,397 | 1.4% |
| `name_district` | 1,549 | 0.9% |
| `name_state` | 153 | 0.1% |
| `unmatched` | 69 | 0.0% |

### Coordinate provenance (`coord_source`)

| Source | Rows | % | Terms |
|---|---:|---:|---|
| `isb` (India Data Portal) | 151,183 | 91.3% | ODC-By 1.0 |
| `data.gov.in` | 12,799 | 7.7% | GODL-India |
| `none` (neither source had a coord) | 1,645 | 1.0% | — |

To use only coords under GODL-India terms, filter `coord_source = 'data.gov.in'`.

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
#   data/sources/isb_slim.csv                         (in this repo — 9-column slim of ISB IDP, ODC-By 1.0)
#   ~/Desktop/Open Source/lgd-india/data/lgd.sqlite   (from github.com/ashutoshsinghai/lgd-india)
#   ~/Downloads/bharatlas/originals/*.parquet          (from bharatlas.com)

python scripts/merge_isb.py       # merges data.gov.in + ISB with per-row provenance (~15 s)
python scripts/enrich.py          # PIP + name-join (~3 min)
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
  pincode_merged.csv    data.gov.in + ISB merged source (intermediate, committed)
  pincodes_enriched.csv the enriched output (all-India, one row per office)
  sources/
    isb_slim.csv        slim 9-column copy of ISB IDP (ODC-By 1.0), committed for reproducibility
  states/               the enriched output split by state (36 + unknown.csv)
  verify-report.json    per-check PASS/FAIL from the last verify run
scripts/
  merge_isb.py        merges data.gov.in + ISB with district-PIP adjudication
  enrich.py           the PIP + name-join pipeline
  verify.py           invariant checks
  split.py            splits into per-state CSVs
  build_manifest.py   regenerates manifest.json
docs/
  SCHEMA.md           every column, type, source step
  METHODOLOGY.md      how the enrichment is actually built
LICENSE               MIT, for the code
LICENSE-DATA.md       the four data licences this derivative combines
ATTRIBUTION.md        how to credit the four publishers
```

## Licence

- **Code and documentation:** [MIT](LICENSE).
- **Data:** a derivative of four Government of India + academic open datasets. Redistributed under **CC-BY-4.0**, which is compatible with the four upstream licences (GODL-India, ODC-By 1.0, and CC-BY-4.0). Details in [LICENSE-DATA.md](LICENSE-DATA.md).

This project is **not affiliated** with the Department of Posts, the Ministry of Panchayati Raj, the Ministry of Housing and Urban Affairs, NIC, bharatlas, the Indian School of Business, or any other body.

## Related

- **[data.gov.in — All India Pincode Directory](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude)** — the raw 11-column source without admin codes.
- **[India Data Portal — Post Office Details](https://indiadataportal.com/p/india-post/r/moc-post_office_details-pl-ot-pnc)** — ISB's enriched version. We take only coords + operational fields from it, not their full file.
- **[india-lgd](https://github.com/ashutoshsinghai/india-lgd)** — this repo's LGD code lookup, as a single SQLite file (3.6M rows). Every LGD code here is cross-checkable there.
- **[india-boundaries](https://github.com/ashutoshsinghai/india-boundaries)** — the bharatlas polygons, cut state by state, that drive the spatial joins here.
- **[india-schools](https://github.com/ashutoshsinghai/india-schools)** — every school in India (1.74M records) from UDISE+, joinable to this file via LGD codes.

## Credits

All the data is other people's work. This project only joins it.

- **[Department of Posts](https://www.indiapost.gov.in/)**, Ministry of Communications, Government of India — the pincode directory with coordinates.
- **[India Data Portal](https://indiadataportal.com/)**, Bharti Institute of Public Policy, Indian School of Business — enriched coordinates and operational metadata (office_id, ho_name, so_name, office_class, working hours).
- **[Local Government Directory](https://lgdirectory.gov.in/)**, Ministry of Panchayati Raj, Government of India — the canonical administrative codes and names.
- **[NIC Bharatmaps](https://bharatmaps.gov.in/)** and **[Swachh Bharat Mission (Urban)](https://sbmurban.org/)**, MoHUA — the boundary polygons.
- **[bharatlas](https://bharatlas.com)** — gathering the above geometry and publishing it in open formats.

If you use the data, please credit them. Suggested wording is in **[ATTRIBUTION.md](ATTRIBUTION.md)**.

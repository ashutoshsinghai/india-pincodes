# Data licence

The files under `data/` combine four open datasets. Each keeps the licence of its publisher; this repository redistributes them together under **CC-BY-4.0**, which is compatible with all four upstream licences (GODL-India, ODC-By 1.0, and CC-BY-4.0). Credit all four publishers when you use the enriched output.

Only code and documentation live under the [MIT licence](LICENSE).

## The four sources

| Source | File / column origin | Publisher | Licence |
|---|---|---|---|
| **All India Pincode Directory (Latitude & Longitude)** | `data/pincode_source.csv` — columns up to `longitude` (and `latitude_dgov`, `longitude_dgov` in enriched output) | [Department of Posts](https://www.indiapost.gov.in/), Ministry of Communications, Government of India (via [data.gov.in](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude)) | [GODL-India](https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf) |
| **Post Office Details** | `data/sources/isb_slim.csv`; in the enriched output, the ISB-origin fields are `office_id`, `office_class`, `ho_name`, `so_name`, `working_hours`, `working_days`, and any `latitude`/`longitude` where `coord_source = 'isb'` | [India Data Portal](https://indiadataportal.com/), Bharti Institute of Public Policy, [Indian School of Business](https://www.isb.edu/) | [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/) |
| **Local Government Directory** | `state_lgd`, `district_lgd`, `subdistrict_lgd`, `block_lgd`, `village_lgd`, `gp_lgd`, `ulb_lgd`, `ward_lgd` codes | [Ministry of Panchayati Raj](https://lgdirectory.gov.in/), Government of India | [GODL-India](https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf) |
| **Administrative boundary polygons** (used only in-process for point-in-polygon joins, not redistributed as geometry) | Shapes underlying the spatial joins | NIC Bharatmaps + Swachh Bharat Mission (Urban), MoHUA, via [bharatlas](https://bharatlas.com) | **CC0-1.0** for seven layers; **CC-BY-4.0** for the districts layer |

The enriched CSV `data/pincodes_enriched.csv` is a **derivative work** built from all four. All four licences permit derivative works for commercial and non-commercial use.

## Per-row licence of coordinates

Coordinates in the enriched CSV carry a `coord_source` column so downstream users can filter by licence:

| `coord_source` | Licence |
|---|---|
| `data.gov.in` | GODL-India |
| `isb` | ODC-By 1.0 |
| `none` | no coord present |

To work with a GODL-India-only subset, filter `coord_source = 'data.gov.in'`. To redistribute under CC-BY-4.0 terms together with ISB-origin coords, keep the full file and the ISB attribution below.

## What we take from ISB (and what we do not)

**Taken** — seven columns, under ODC-By 1.0:

- `office_id`
- `office_class`
- `ho_name`
- `so_name`
- `working_hours`
- `working_days`
- `latitude`, `longitude` (only when `coord_source = 'isb'`)

**Explicitly not taken** — any PII-adjacent fields. The ISB source file contains no `phone` or `email` columns and we do not reconstruct them. We also do not take ISB's district / subdistrict / village names or LGD codes — we derive our own via spatial PIP against the bharatlas polygons, so those columns in our enriched output reflect **our own** computation, not ISB's.

## What GODL-India, ODC-By, and CC-BY-4.0 ask of you

All three licences permit reuse, redistribution, adaptation and commercial use. All three require:

- **Attribution** — credit the four publishers above. The wording in [ATTRIBUTION.md](ATTRIBUTION.md) covers all of them.
- **No endorsement claim** — do not suggest any publisher endorses your use.
- **No liability** — none of the publishers is liable for errors in the data; this derivative inherits the same disclaimer.

ODC-By 1.0 additionally asks that, if you publicly use the ISB-sourced data, you include a notice that it is adapted from an ODC-By-licensed database.

## Disclaimer

- This project is **not operated by or affiliated with** the Department of Posts, the Ministry of Panchayati Raj, the Ministry of Housing and Urban Affairs, NIC, bharatlas, the Indian School of Business, or any other body.
- Pincode mappings here are **for reference, not legal authority**. For authoritative lookups, use the official India Post site or the LGD portal.
- The enriched CSV reflects the vintage of the source files on the day this repository was last rebuilt. See `manifest.json` for exact `built` date and per-file SHA-256.
- The spatial polygons from bharatlas are used **in-process only** to compute LGD codes; they are not redistributed in `data/`. If you need the polygons themselves, go to bharatlas.
- If any publisher asks for this redistribution to be removed or changed, please open an issue and it will be acted on immediately.

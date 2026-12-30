# Schema

`data/pincodes_enriched.csv` has **36 columns**, grouped by where they come from.

## From the source CSV (data.gov.in)

| Column | Type | Example | Notes |
|---|---|---|---|
| `circlename` | string | `Telangana Circle` | India Post postal circle |
| `regionname` | string | `Hyderabad Region` | India Post region within a circle |
| `divisionname` | string | `Adilabad Division` | India Post division (not the same as a revenue district) |
| `officename` | string | `Kothimir B.O` | Post office name with India Post's office suffix |
| `pincode` | integer | `504273` | 6-digit Postal Index Number |
| `officetype` | string | `BO` | `HO`, `SO`, `BO`, `PO`, `EDSO`, `EDBO`, `SPCC`, `BPC`, `RMS` |
| `delivery` | string | `Delivery` | `Delivery` or `Non-Delivery` |
| `district_source` | string | `KUMURAM BHEEM ASIFABAD` | District name as India Post labels it — not an LGD canonical name |
| `statename_source` | string | `TELANGANA` | State name as India Post labels it |
| `latitude_dgov` | double | `19.3638689` | data.gov.in's lat exactly as published (may be swapped, bad, or missing) |
| `longitude_dgov` | double | `79.5376658` | data.gov.in's lon exactly as published |

## Coordinates (merged)

Per-row the best coord is chosen between data.gov.in and ISB India Data Portal using district-polygon adjudication. See [METHODOLOGY.md](METHODOLOGY.md) for the full rule.

| Column | Type | Values | Meaning |
|---|---|---|---|
| `latitude` | double | normalised | Chosen lat for this row (see `coord_source`) |
| `longitude` | double | normalised | counterpart to `latitude` |
| `coord_quality` | enum | `ok`, `swapped`, `missing`, `out_of_india` | How the chosen pair was treated |
| `coord_source` | enum | `data.gov.in`, `isb`, `none` | Which upstream supplied the chosen coord |

Current counts: `isb`=151,183 (91.3%) · `data.gov.in`=12,799 (7.7%) · `none`=1,645 (1.0%).

## Operational metadata (from ISB India Data Portal, ODC-By 1.0)

| Column | Type | Example | Notes |
|---|---|---|---|
| `office_id` | string | `D102037200` | India Post internal unique office ID |
| `office_class` | string | `HSG-II`, `TRCA-I`, `LSG`, … | HR grade of the office |
| `ho_name` | string | `Patiala HO` | Parent Head Office |
| `so_name` | string | `Rajpura SO` | Parent Sub Office (where applicable) |
| `working_hours` | string | `09:00-17:00` | Opening hours as ISB publishes them |
| `working_days` | string | `MON-SAT` | Operating-day pattern |

Note: We deliberately **do not** carry ISB's district / subdistrict / village names or LGD codes. Those we derive ourselves from the chosen coord via spatial PIP against the bharatlas polygons.

## LGD administrative codes (computed by this project)

These come from joining the office's `(latitude, longitude)` against bharatlas LGD polygons (point-in-polygon), with fallbacks to district PIP and state/district name match against LGD.

| Column | Type | Source step | Coverage |
|---|---|---|---|
| `state_lgd` | integer | village PIP → ward PIP → district PIP → name match | 100.0% |
| `district_lgd` | integer | same | 99.9% |
| `subdistrict_lgd` | integer | village PIP only | 89.5% |
| `subdistrict_name` | string | village PIP only | 89.5% |
| `block_lgd` | integer | village PIP only | 89.5% |
| `block_name` | string | village PIP only | 89.5% |
| `village_lgd` | integer | village PIP only | 89.5% |
| `village_name` | string | village PIP only | 89.5% |
| `gp_lgd` | integer | village PIP only | 89.5% |
| `gp_name` | string | village PIP only | 89.5% |
| `ulb_lgd` | integer | ward PIP only | 8.8% (urban offices) |
| `ulb_name` | string | ward PIP only | 8.8% |
| `ward_lgd` | integer | ward PIP only | 8.8% |
| `ward_name` | string | ward PIP only | 8.8% |

## Match provenance

| Column | Type | Values | Meaning |
|---|---|---|---|
| `match_method` | enum | `village+ward_pip`, `village_pip`, `ward_pip`, `district_pip`, `name_district`, `name_state`, `unmatched` | Which of the pipeline steps produced the admin codes |

Current distribution: `village_pip` 82.1%, `district_pip` 8.0%, `village+ward_pip` 7.4%, `ward_pip` 1.4%, `name_district` 0.9%, `name_state` 0.1%, `unmatched` 0.0%.

## Office type codes

| Code | Meaning |
|---|---|
| `HO` | Head Office |
| `SO` | Sub Office |
| `BO` | Branch Office |
| `PO` | Post Office (generic) |
| `EDSO` | Extra-Departmental Sub Office |
| `EDBO` | Extra-Departmental Branch Office |
| `SPCC` | Speed Post Centre |
| `BPC` | Business Post Centre |
| `RMS` | Railway Mail Service office |

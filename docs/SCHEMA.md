# Schema

`data/pincodes_enriched.csv` has **28 columns**, grouped by where they come from.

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
| `latitude_raw` | double | `19.3638689` | As the source file publishes it (may be swapped or missing) |
| `longitude_raw` | double | `79.5376658` | As the source file publishes it |

## Added by this project

### Coordinate cleanup

| Column | Type | Values | Meaning |
|---|---|---|---|
| `latitude` | double | normalised | `latitude_raw` if inside India's bbox; the `longitude_raw` value if the source swapped them; null otherwise |
| `longitude` | double | normalised | counterpart to `latitude` |
| `coord_quality` | enum | `ok`, `swapped`, `missing`, `out_of_india` | How the raw pair was treated |

Current counts in `data/pincodes_enriched.csv`: ok=150,983 · missing=12,015 · out_of_india=1,838 · swapped=791.

### LGD administrative codes

These come from joining the office's `(latitude, longitude)` against bharatlas LGD polygons (point-in-polygon), with a fallback to joining `statename_source` + `district_source` against the LGD name table.

| Column | Type | Source step | Coverage |
|---|---|---|---|
| `state_lgd` | integer | village PIP → ward PIP → district PIP → name match | 99.9% |
| `district_lgd` | integer | same | 99.0% |
| `subdistrict_lgd` | integer | village PIP only | 86.2% |
| `subdistrict_name` | string | village PIP only | 86.2% |
| `block_lgd` | integer | village PIP only | 86.2% |
| `block_name` | string | village PIP only | 86.2% |
| `village_lgd` | integer | village PIP only | 86.2% |
| `village_name` | string | village PIP only | 86.2% |
| `gp_lgd` | integer | village PIP only | 86.2% |
| `gp_name` | string | village PIP only | 86.2% |
| `ulb_lgd` | integer | ward PIP only | 14.8% (urban offices) |
| `ulb_name` | string | ward PIP only | 14.8% |
| `ward_lgd` | integer | ward PIP only | 14.7% |
| `ward_name` | string | ward PIP only | 14.7% |

### Match provenance

| Column | Type | Values | Meaning |
|---|---|---|---|
| `match_method` | enum | `village+ward_pip`, `village_pip`, `ward_pip`, `district_pip`, `name_district`, `name_state`, `unmatched` | Which of the pipeline steps produced the admin codes |

- `village+ward_pip` (14.3%): point fell inside both a village polygon and a ward polygon — a rare but valid overlap.
- `village_pip` (71.9%): point fell inside a village polygon — full rural chain.
- `ward_pip` (0.4%): point fell inside a ward polygon but no village polygon — urban-only cases.
- `district_pip` (3.9%): PIP against the district polygon only, when finer layers missed.
- `name_district` (8.5%): no coordinates or they fell outside every polygon, but the source `statename` + `district` matched LGD by name.
- `name_state` (0.9%): same as above but only state matched.
- `unmatched` (0.1%): the row has empty state and district in the source and no usable coordinates.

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

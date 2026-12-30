# Schema

Every per-state CSV under `data/states/` and the union file `data/all_india_pincodes.csv` share the same seven columns.

| Column | Type | Example | Description |
|---|---|---|---|
| `office_name` | string | `Seoni H.O` | Post office name, with the suffix India Post uses for the office type (`H.O`, `S.O`, `B.O`) |
| `pincode` | string (6 digits) | `480661` | Indian Postal Index Number. Kept as a string so leading zeros (e.g. `0` in `081101`) are preserved |
| `delivery_status` | string | `Delivery` | `Delivery` or `Non-Delivery`. Non-delivery offices book mail but do not deliver it |
| `office_type` | string | `HO` | Short code for the office category: see the table below |
| `circle` | string | `Madhya Pradesh Circle` | India Post circle. Mostly aligns with a state or UT, with a few exceptions (see README) |
| `region` | string | `Bhopal HQ Region` | India Post region within the circle |
| `division` | string | `Balaghat Division` | India Post division. Often, but not always, aligned with a revenue district |

## Office types

| Code | Meaning |
|---|---|
| `HO` | Head Office — one per division; the senior-most office |
| `SO` | Sub Office — a staffed office that reports to an HO |
| `BO` | Branch Office — a smaller, often rural office that reports to an SO |
| `PO` | Post Office — generic office with no HO/SO/BO classification in the source |
| `EDSO` | Extra-Departmental Sub Office |
| `EDBO` | Extra-Departmental Branch Office |
| `SPCC` | Speed Post Centre |
| `BPC` | Business Post Centre |
| `RMS` | Railway Mail Service office |

The letter casing in `office_name` already repeats this (`Seoni H.O`, `Chakki Khamariya B.O`); `office_type` is the normalised form.

## What is **not** in the schema

- **Revenue district** — the PDFs expose India Post's `Division`, which is not the same as a district. A division can cover parts of two districts, or a district can be split across divisions. For a district join, use the pincode and a separate pincode→district table (e.g. the one on `data.gov.in`).
- **State name as a separate column** — read it from `circle` (strip the trailing `Circle`). One quirk: "North Eastern Circle" covers Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland and Tripura together.
- **Latitude and longitude** — India Post does not publish these in the directory PDFs.

<div align="center">

# 📮 india-pincodes

### Every Indian post office and pincode, as one CSV.

**156,925 post offices across 23 postal circles, parsed from the Department of Posts' state-wise pincode PDFs at [indiapost.gov.in](https://www.indiapost.gov.in/rti/pincodelist).**

[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE) [![Data: GODL--India](https://img.shields.io/badge/data-GODL--India-green.svg)](LICENSE-DATA.md) [![Offices: 156,925](https://img.shields.io/badge/offices-156%2C925-orange.svg)](data/all_india_pincodes.csv) [![Circles: 23](https://img.shields.io/badge/circles-23-blueviolet.svg)](plan.json)

**[⬇️ Download the union CSV](data/all_india_pincodes.csv)** &nbsp;·&nbsp; **[🗂️ Per-state CSVs](data/states/)** &nbsp;·&nbsp; **[🧭 Schema](docs/SCHEMA.md)** &nbsp;·&nbsp; **[📖 Methodology](docs/METHODOLOGY.md)** &nbsp;·&nbsp; **[🙏 Credits](#credits)**

</div>

---

## Why this exists

The Department of Posts publishes one state-wise pincode PDF per postal circle on [indiapost.gov.in/rti/pincodelist](https://www.indiapost.gov.in/rti/pincodelist). They are the authoritative source for every post office in India — but 23 PDFs are hard to join, grep or load into a database.

This project turns all 23 PDFs into a single CSV (and 23 per-state CSVs with the same schema), one row per post office, nothing altered.

- **One CSV, every post office.** `data/all_india_pincodes.csv`: 156,925 rows across 23 circles.
- **One CSV per state too.** `data/states/<slug>.csv` with the same seven columns.
- **Lossless.** Every row India Post publishes is here — see [Verification](#verification).
- **Reproducible.** Three small Python scripts rebuild the whole thing in under a minute.

## What is in each CSV

Seven columns — same in every file:

| Column | Example |
|---|---|
| `office_name` | `Seoni H.O` |
| `pincode` | `480661` |
| `delivery_status` | `Delivery` / `Non-Delivery` |
| `office_type` | `HO`, `SO`, `BO`, `PO`, `EDSO`, `EDBO`, `SPCC`, `BPC`, `RMS` |
| `circle` | `Madhya Pradesh Circle` |
| `region` | `Bhopal HQ Region` |
| `division` | `Balaghat Division` |

Full column reference in [docs/SCHEMA.md](docs/SCHEMA.md).

## Per-circle breakdown

| Circle | Offices | CSV | Source PDF |
|---|---:|---|---|
| Andhra Pradesh | 10,581 | [andhra_pradesh.csv](data/states/andhra_pradesh.csv) | [pdf](pdfs/andhra_pradesh.pdf) |
| Assam | 4,010 | [assam.csv](data/states/assam.csv) | [pdf](pdfs/assam.pdf) |
| Bihar | 9,114 | [bihar.csv](data/states/bihar.csv) | [pdf](pdfs/bihar.pdf) |
| Chhattisgarh | 4,082 | [chattisgarh.csv](data/states/chattisgarh.csv) | [pdf](pdfs/chattisgarh.pdf) |
| Delhi | 562 | [delhi.csv](data/states/delhi.csv) | [pdf](pdfs/delhi.pdf) |
| Gujarat | 8,907 | [gujarat.csv](data/states/gujarat.csv) | [pdf](pdfs/gujarat.pdf) |
| Haryana | 2,701 | [haryana.csv](data/states/haryana.csv) | [pdf](pdfs/haryana.pdf) |
| Himachal Pradesh | 2,796 | [himachal_pradesh.csv](data/states/himachal_pradesh.csv) | [pdf](pdfs/himachal_pradesh.pdf) |
| Jammu Kashmir | 1,702 | [jammu_kashmir.csv](data/states/jammu_kashmir.csv) | [pdf](pdfs/jammu_kashmir.pdf) |
| Jharkhand | 3,756 | [jharkhand.csv](data/states/jharkhand.csv) | [pdf](pdfs/jharkhand.pdf) |
| Karnataka | 9,668 | [karnataka.csv](data/states/karnataka.csv) | [pdf](pdfs/karnataka.pdf) |
| Kerala | 5,073 | [kerala.csv](data/states/kerala.csv) | [pdf](pdfs/kerala.pdf) |
| Madhya Pradesh | 8,282 | [madhya_pradesh.csv](data/states/madhya_pradesh.csv) | [pdf](pdfs/madhya_pradesh.pdf) |
| Maharashtra | 13,013 | [maharashtra.csv](data/states/maharashtra.csv) | [pdf](pdfs/maharashtra.pdf) |
| North Eastern | 3,025 | [north_eastern.csv](data/states/north_eastern.csv) | [pdf](pdfs/north_eastern.pdf) |
| Odisha | 8,264 | [odisha.csv](data/states/odisha.csv) | [pdf](pdfs/odisha.pdf) |
| Punjab | 3,881 | [punjab.csv](data/states/punjab.csv) | [pdf](pdfs/punjab.pdf) |
| Rajasthan | 10,312 | [rajasthan.csv](data/states/rajasthan.csv) | [pdf](pdfs/rajasthan.pdf) |
| Tamil Nadu | 11,880 | [tamilnadu.csv](data/states/tamilnadu.csv) | [pdf](pdfs/tamilnadu.pdf) |
| Telangana | 5,813 | [telangana.csv](data/states/telangana.csv) | [pdf](pdfs/telangana.pdf) |
| Uttar Pradesh | 17,692 | [uttar_pradesh.csv](data/states/uttar_pradesh.csv) | [pdf](pdfs/uttar_pradesh.pdf) |
| Uttarakhand | 2,723 | [uttarakhand.csv](data/states/uttarakhand.csv) | [pdf](pdfs/uttarakhand.pdf) |
| West Bengal | 9,088 | [west_bengal.csv](data/states/west_bengal.csv) | [pdf](pdfs/west_bengal.pdf) |

"North Eastern Circle" covers **Arunachal Pradesh, Manipur, Meghalaya, Mizoram, Nagaland and Tripura** together. Chandigarh is inside the Punjab PDF, Andaman & Nicobar inside West Bengal, Puducherry inside Tamil Nadu, Daman & Diu inside Gujarat, Lakshadweep inside Kerala, and Ladakh inside Jammu Kashmir.

## Verification

Parsing a PDF with regexes is lossy if you are not careful. `scripts/verify.py` runs a second, independent pass that counts **every line in the extracted text that looks like a real row** (6-digit pincode + delivery marker + office-type token) and compares it with what the parser wrote.

For the build at this commit:

```
 TOTAL                     156,925  156,925      0   0.00%
```

Zero rows lost across the whole country. The full per-state report is in [`data/verify-report.json`](data/verify-report.json); the method is described in [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md).

## Rebuild from scratch

```bash
# macOS
brew install poppler
# Linux
# sudo apt install poppler-utils

python scripts/download.py        # ~1 min, 110 MB
python scripts/parse.py           # ~10 s
python scripts/verify.py          # exits 0 on clean run
python scripts/build_manifest.py  # updates manifest.json
```

Every script is idempotent. Re-running is cheap and safe.

## Repository layout

```
README.md             this page
plan.json             the 23 India Post URLs
manifest.json         every file's size, row count and SHA-256
pdfs/                 source PDFs from indiapost.gov.in (one per circle)
data/
  states/             one CSV per postal circle
  all_india_pincodes.csv   the 23 CSVs concatenated
  verify-report.json  per-state candidate-vs-parsed diff
scripts/
  download.py         fetch every PDF in parallel
  parse.py            PDF to CSV
  verify.py           lossless-ness check
  build_manifest.py   regenerate manifest.json
docs/
  SCHEMA.md           column-by-column reference
  METHODOLOGY.md      how every file here was built
LICENSE               MIT, for the code
LICENSE-DATA.md       the licence of the India Post data
ATTRIBUTION.md        how to credit the Department of Posts
```

## Licence

- **Code and documentation:** [MIT](LICENSE).
- **Data (PDFs and CSVs):** governed by the **[Government Open Data Licence - India (GODL-India)](https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf)** that applies to Government of India open data published under the National Data Sharing and Accessibility Policy. Details in [LICENSE-DATA.md](LICENSE-DATA.md).

This project is **not affiliated with** the Department of Posts, the Ministry of Communications, or any Government of India body.

## Credits

All the data is the Department of Posts' work. This project only transcribes it from PDF to CSV.

- **[Department of Posts](https://www.indiapost.gov.in/)**, Ministry of Communications, Government of India, compiles and publishes the pincode directory for every circle.

If you use the data, please credit them. Suggested wording is in **[ATTRIBUTION.md](ATTRIBUTION.md)**.

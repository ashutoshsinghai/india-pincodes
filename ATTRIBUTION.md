# Attribution

This project only converts the Department of Posts' published pincode directories from PDF to CSV, one file per postal circle. The credit for the data belongs to them.

## Who made the data

| Who | What they did |
|---|---|
| **[Department of Posts](https://www.indiapost.gov.in/)**, Ministry of Communications, Government of India | Compiles and publishes the state-wise pincode directories on [indiapost.gov.in/rti/pincodelist](https://www.indiapost.gov.in/rti/pincodelist) as part of its Right to Information disclosure |

## How to credit

> Pincode directory: Department of Posts, Ministry of Communications, Government of India (indiapost.gov.in). CSV form from github.com/ashutoshsinghai/india-pincodes.

If you use `data/all_india_pincodes.csv` or any per-state CSV in a dashboard, paper, article, product or dataset, please include that line or a close variant.

## The exact files each CSV was made from

`manifest.json` lists every source PDF with its `sha256`, byte size and India Post document URL. Every row in `data/states/<slug>.csv` comes from the PDF with the matching slug under `pdfs/`.

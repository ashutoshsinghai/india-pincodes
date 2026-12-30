# Attribution

This project combines four open datasets. The credit belongs to them.

## Who made the data

| Who | What they contributed |
|---|---|
| **[Department of Posts](https://www.indiapost.gov.in/)**, Ministry of Communications, Government of India | The All India Pincode Directory with latitude and longitude. Published on [data.gov.in](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude). Every row and the base 9 columns come from this source. |
| **[India Data Portal](https://indiadataportal.com/)**, Bharti Institute of Public Policy, [Indian School of Business](https://www.isb.edu/) | Enriched coordinates (for 151,183 of 165,627 offices, where their geocoded coord was selected over data.gov.in's) and operational metadata: `office_id`, `office_class`, `ho_name`, `so_name`, `working_hours`, `working_days`. Sourced from their [Post Office Details](https://indiadataportal.com/p/india-post/r/moc-post_office_details-pl-ot-pnc) dataset. |
| **[Ministry of Panchayati Raj](https://lgdirectory.gov.in/)**, Government of India | The Local Government Directory — canonical codes and names for every state, district, sub-district, block, village, Gram Panchayat, Urban Local Body and ward in India. |
| **[NIC Bharatmaps](https://bharatmaps.gov.in/)** + **[Swachh Bharat Mission (Urban)](https://sbmurban.org/)**, MoHUA, redistributed by **[bharatlas](https://bharatlas.com)** | The administrative boundary polygons used to spatially place each post office into its LGD unit. |

## How to credit

If you use `data/pincodes_enriched.csv` in a dashboard, paper, article, product or dataset, please include the following credit:

> Pincode geocodes and operational metadata: Department of Posts, Ministry of Communications, Government of India (via data.gov.in, GODL-India) and India Data Portal (2026), *Post Office Details*, Bharti Institute of Public Policy, Indian School of Business (https://indiadataportal.com), under ODC-By 1.0. Administrative codes: Local Government Directory, Ministry of Panchayati Raj. Boundary data: NIC Bharatmaps and Swachh Bharat Mission (Urban), MoHUA, via bharatlas (bharatlas.com). Enriched dataset: github.com/ashutoshsinghai/india-pincodes.

### APA citation for ISB (per their copyright policy)

> India Data Portal. (2026, November 13). *Post Office Details*. Retrieved December 30, 2026, from Indian School of Business, Bharti Institute of Public Policy: https://indiadataportal.com/p/india-post/r/moc-post_office_details-pl-ot-pnc

## The exact files each column was built from

See `manifest.json` at the repository root: it records every source's publisher, licence, and the SHA-256 of the source and output CSVs.

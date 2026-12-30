# Data licence

The files under `data/` combine three Government of India open datasets. Each dataset keeps the licence of the publisher; this repository redistributes them together under the most-restrictive of the three (**CC-BY-4.0**) and asks you to credit all three publishers when you use the enriched output.

Only code and documentation live under the [MIT licence](LICENSE).

## The three sources

| Source | File / column origin | Publisher | Licence |
|---|---|---|---|
| **All India Pincode Directory (Latitude & Longitude)** | `data/pincode_source.csv` — every column up to `longitude` | [Department of Posts](https://www.indiapost.gov.in/), Ministry of Communications, Government of India (via [data.gov.in](https://data.gov.in/resources/all-india-pincode-directory-latitude-longitude)) | [GODL-India](https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf) |
| **Local Government Directory** | `state_lgd`, `district_lgd`, `subdistrict_lgd`, `block_lgd`, `village_lgd`, `gp_lgd`, `ulb_lgd`, `ward_lgd` codes | [Ministry of Panchayati Raj](https://lgdirectory.gov.in/), Government of India | [GODL-India](https://www.data.gov.in/sites/default/files/Gazette_Notification_OGDL.pdf) |
| **Administrative boundary polygons** (used only in-process for point-in-polygon joins, not redistributed as geometry) | Shapes underlying the spatial joins | NIC Bharatmaps + Swachh Bharat Mission (Urban), MoHUA, via [bharatlas](https://bharatlas.com) | **CC0-1.0** for seven layers; **CC-BY-4.0** for the districts layer |

The enriched CSV `data/pincodes_enriched.csv` is a **derivative work** built from all three. GODL-India permits derivative works for commercial and non-commercial use.

## What GODL-India and CC-BY-4.0 ask of you

Both licences permit reuse, redistribution, adaptation and commercial use. Both require:

- **Attribution** — credit the three publishers above. The wording in [ATTRIBUTION.md](ATTRIBUTION.md) covers all of them.
- **No endorsement claim** — do not suggest that the Department of Posts, the Ministry of Panchayati Raj, NIC, MoHUA, bharatlas or any Government of India body endorses your use.
- **No liability** — the Government of India is not liable for errors in the data; this derivative inherits the same disclaimer.

## Disclaimer

- This project is **not operated by or affiliated with** the Department of Posts, the Ministry of Panchayati Raj, the Ministry of Housing and Urban Affairs, NIC, bharatlas, or any other Government of India body.
- Pincode mappings here are **for reference, not legal authority**. For authoritative lookups, use the official India Post site or the LGD portal.
- The enriched CSV reflects the vintage of the source files on the day this repository was last rebuilt. See `manifest.json` for exact `built` date and per-file SHA-256.
- The spatial polygons from bharatlas are used **in-process only** to compute LGD codes; they are not redistributed in `data/`. If you need the polygons themselves, go to bharatlas.
- If any publisher asks for this redistribution to be removed or changed, please open an issue and it will be acted on immediately.

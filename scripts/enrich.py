#!/usr/bin/env python3
"""Enrich India Post's pincode directory with LGD admin codes via spatial PIP + name join.

  python scripts/enrich.py

Reads:
  data/pincode_source.csv                  — data.gov.in's All-India Pincode Directory with Lat/Long
  ~/Downloads/bharatlas/originals/*.parquet — bharatlas boundary polygons
  ~/Desktop/Open Source/lgd-india/data/lgd.sqlite — LGD code lookup

Writes:
  data/pincodes_enriched.csv              — original 11 cols + LGD codes + match method
"""
import argparse, os, time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.environ["HOME"])

PIN = ROOT / "data" / "pincode_merged.csv"
OUT = ROOT / "data" / "pincodes_enriched.csv"

BHARATLAS = HOME / "Downloads" / "bharatlas" / "originals"
VIL = BHARATLAS / "LGD_Villages.487fa00b.parquet"
WARD = BHARATLAS / "SBM_Wards.parquet"
DIST = BHARATLAS / "LGD_Districts.cca2669d.parquet"

LGD_DB = HOME / "Desktop" / "Open Source" / "lgd-india" / "data" / "lgd.sqlite"

INDIA_BBOX_LAT = (6, 37)
INDIA_BBOX_LON = (68, 97)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin", default=str(PIN))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    for path in (args.pin, VIL, WARD, DIST, LGD_DB):
        if not Path(path).exists():
            raise SystemExit(f"missing input: {path}")

    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; INSTALL sqlite; LOAD sqlite;")

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE src_raw AS
      SELECT * FROM read_csv('{args.pin}', header=true, all_varchar=true, nullstr='NA')
    """)
    con.execute("""
      CREATE TABLE src AS
      SELECT ROW_NUMBER() OVER () AS rid,
             circlename, regionname, divisionname, officename,
             TRY_CAST(pincode AS INTEGER) AS pincode,
             officetype, delivery, district, statename,
             TRY_CAST(latitude  AS DOUBLE) AS orig_dg_lat,
             TRY_CAST(longitude AS DOUBLE) AS orig_dg_lon,
             TRY_CAST(latitude_final  AS DOUBLE) AS lat_raw,
             TRY_CAST(longitude_final AS DOUBLE) AS lon_raw,
             coord_source,
             office_id, office_class, ho_name, so_name,
             working_hours, working_days
      FROM src_raw
    """)
    print(f"[{time.time()-t0:4.1f}s] loaded source: {con.execute('SELECT COUNT(*) FROM src').fetchone()[0]:,} rows")

    t0 = time.time()
    la, lb = INDIA_BBOX_LAT
    ea, eb = INDIA_BBOX_LON
    con.execute(f"""
      CREATE TABLE src_clean AS
      SELECT *,
             CASE
               WHEN lat_raw BETWEEN {la} AND {lb} AND lon_raw BETWEEN {ea} AND {eb} THEN lat_raw
               WHEN lat_raw BETWEEN {ea} AND {eb} AND lon_raw BETWEEN {la} AND {lb} THEN lon_raw
               ELSE NULL
             END AS lat,
             CASE
               WHEN lat_raw BETWEEN {la} AND {lb} AND lon_raw BETWEEN {ea} AND {eb} THEN lon_raw
               WHEN lat_raw BETWEEN {ea} AND {eb} AND lon_raw BETWEEN {la} AND {lb} THEN lat_raw
               ELSE NULL
             END AS lon,
             CASE
               WHEN lat_raw BETWEEN {la} AND {lb} AND lon_raw BETWEEN {ea} AND {eb} THEN 'ok'
               WHEN lat_raw BETWEEN {ea} AND {eb} AND lon_raw BETWEEN {la} AND {lb} THEN 'swapped'
               WHEN lat_raw IS NULL OR lon_raw IS NULL                                THEN 'missing'
               ELSE 'out_of_india'
             END AS coord_quality
      FROM src
    """)
    q = con.execute("SELECT coord_quality, COUNT(*) FROM src_clean GROUP BY 1 ORDER BY 2 DESC").fetchall()
    print(f"[{time.time()-t0:4.1f}s] coord cleanup:  " + "  ".join(f"{k}={n:,}" for k, n in q))

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE v_match AS
      WITH p AS (SELECT rid, lat, lon, ST_Point(lon, lat) AS pt FROM src_clean WHERE lat IS NOT NULL)
      SELECT p.rid,
             ANY_VALUE(v.state_lgd) AS state_lgd,
             ANY_VALUE(v.dist_lgd)  AS district_lgd,
             ANY_VALUE(v.subdt_lgd) AS subdistrict_lgd,
             ANY_VALUE(v.sdtname)   AS subdistrict_name,
             ANY_VALUE(v.block_lgd) AS block_lgd,
             ANY_VALUE(v.block_name) AS block_name,
             ANY_VALUE(v.vil_lgd)   AS village_lgd,
             ANY_VALUE(v.vilname11) AS village_name,
             ANY_VALUE(v.gp_code)   AS gp_lgd,
             ANY_VALUE(v.gp_name)   AS gp_name
      FROM p
      LEFT JOIN read_parquet('{VIL}') v
        ON p.lon BETWEEN v.xmin AND v.xmax AND p.lat BETWEEN v.ymin AND v.ymax
        AND ST_Intersects(v.geometry, p.pt)
        AND v.vil_lgd != 0 AND TRIM(v.vilname11) != ''
      GROUP BY p.rid
    """)
    m = con.execute("SELECT COUNT(village_lgd), COUNT(*) FROM v_match").fetchone()
    print(f"[{time.time()-t0:4.1f}s] village PIP:    matched {m[0]:,}/{m[1]:,}  ({100*m[0]/m[1]:.1f}%)  (ghost polygons filtered)")

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE w_match AS
      WITH p AS (SELECT rid, lat, lon, ST_Point(lon, lat) AS pt FROM src_clean WHERE lat IS NOT NULL)
      SELECT p.rid,
             ANY_VALUE(w.ulbcode)      AS ulb_lgd,
             ANY_VALUE(w.ulbname)      AS ulb_name,
             ANY_VALUE(w.wardcode)     AS ward_lgd,
             ANY_VALUE(w.wardname)     AS ward_name,
             ANY_VALUE(w.districtcode) AS ward_district_lgd,
             ANY_VALUE(w.statecode)    AS ward_state_lgd
      FROM p
      LEFT JOIN read_parquet('{WARD}') w
        ON p.lon BETWEEN w.xmin AND w.xmax AND p.lat BETWEEN w.ymin AND w.ymax
        AND ST_Intersects(w.geometry, p.pt)
      GROUP BY p.rid
    """)
    m = con.execute("SELECT COUNT(ward_lgd), COUNT(*) FROM w_match").fetchone()
    print(f"[{time.time()-t0:4.1f}s] ward PIP:       matched {m[0]:,}/{m[1]:,}  ({100*m[0]/m[1]:.1f}%)")

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE d_match AS
      WITH p AS (SELECT rid, lat, lon, ST_Point(lon, lat) AS pt FROM src_clean WHERE lat IS NOT NULL)
      SELECT p.rid,
             ANY_VALUE(d.state_lgd) AS state_lgd,
             ANY_VALUE(d.dist_lgd)  AS district_lgd
      FROM p
      LEFT JOIN read_parquet('{DIST}') d
        ON p.lon BETWEEN d.xmin AND d.xmax AND p.lat BETWEEN d.ymin AND d.ymax
        AND ST_Intersects(d.geometry, p.pt)
      GROUP BY p.rid
    """)
    m = con.execute("SELECT COUNT(district_lgd), COUNT(*) FROM d_match").fetchone()
    print(f"[{time.time()-t0:4.1f}s] district PIP:   matched {m[0]:,}/{m[1]:,}  ({100*m[0]/m[1]:.1f}%)")

    t0 = time.time()
    con.execute(f"ATTACH '{LGD_DB}' AS lgd (TYPE SQLITE, READ_ONLY)")
    con.execute("""
      CREATE TABLE name_match AS
      WITH src_n AS (
        SELECT rid,
               LOWER(TRIM(REGEXP_REPLACE(statename, '[^A-Za-z0-9]', '', 'g'))) AS state_k,
               LOWER(TRIM(REGEXP_REPLACE(district,  '[^A-Za-z0-9]', '', 'g'))) AS dist_k
        FROM src
      ),
      lgd_s AS (
        SELECT lgd_state_code, state_slug,
               LOWER(TRIM(REGEXP_REPLACE(state_name, '[^A-Za-z0-9]', '', 'g'))) AS state_k
        FROM lgd.states
      ),
      lgd_d AS (
        SELECT state_slug, district_code,
               LOWER(TRIM(REGEXP_REPLACE(district_name_en, '[^A-Za-z0-9]', '', 'g'))) AS dist_k
        FROM lgd.districts
      )
      SELECT src_n.rid,
             TRY_CAST(ls.lgd_state_code AS INTEGER) AS state_lgd_nm,
             TRY_CAST(ld.district_code  AS INTEGER) AS district_lgd_nm
      FROM src_n
      LEFT JOIN lgd_s ls ON ls.state_k = src_n.state_k
      LEFT JOIN lgd_d ld ON ld.state_slug = ls.state_slug AND ld.dist_k = src_n.dist_k
    """)
    m = con.execute("SELECT COUNT(state_lgd_nm), COUNT(district_lgd_nm), COUNT(*) FROM name_match").fetchone()
    print(f"[{time.time()-t0:4.1f}s] name match:     state={m[0]:,}  district={m[1]:,}  of {m[2]:,}")

    t0 = time.time()
    con.execute(f"""
      COPY (
        SELECT
          sc.circlename, sc.regionname, sc.divisionname,
          sc.officename, sc.pincode, sc.officetype, sc.delivery,
          sc.district  AS district_source,
          sc.statename AS statename_source,
          sc.orig_dg_lat AS latitude_dgov, sc.orig_dg_lon AS longitude_dgov,
          sc.lat     AS latitude,     sc.lon     AS longitude,
          sc.coord_quality, sc.coord_source,
          sc.office_id, sc.office_class, sc.ho_name, sc.so_name,
          sc.working_hours, sc.working_days,
          COALESCE(v.state_lgd,    TRY_CAST(w.ward_state_lgd    AS INTEGER), d.state_lgd,    n.state_lgd_nm)    AS state_lgd,
          COALESCE(v.district_lgd, TRY_CAST(w.ward_district_lgd AS INTEGER), d.district_lgd, n.district_lgd_nm) AS district_lgd,
          v.subdistrict_lgd, v.subdistrict_name,
          v.block_lgd, v.block_name,
          v.village_lgd, v.village_name,
          v.gp_lgd, v.gp_name,
          TRY_CAST(w.ulb_lgd  AS INTEGER) AS ulb_lgd,  w.ulb_name,
          TRY_CAST(w.ward_lgd AS INTEGER) AS ward_lgd, w.ward_name,
          CASE
            WHEN v.village_lgd IS NOT NULL AND w.ward_lgd IS NOT NULL THEN 'village+ward_pip'
            WHEN v.village_lgd IS NOT NULL THEN 'village_pip'
            WHEN w.ward_lgd    IS NOT NULL THEN 'ward_pip'
            WHEN d.district_lgd IS NOT NULL THEN 'district_pip'
            WHEN n.district_lgd_nm IS NOT NULL THEN 'name_district'
            WHEN n.state_lgd_nm    IS NOT NULL THEN 'name_state'
            ELSE 'unmatched'
          END AS match_method
        FROM src_clean sc
        LEFT JOIN v_match v    ON v.rid  = sc.rid
        LEFT JOIN w_match w    ON w.rid  = sc.rid
        LEFT JOIN d_match d    ON d.rid  = sc.rid
        LEFT JOIN name_match n ON n.rid  = sc.rid
      ) TO '{args.out}' (HEADER, DELIMITER ',')
    """)
    print(f"[{time.time()-t0:4.1f}s] wrote {args.out}")

    tot = con.execute("SELECT COUNT(*) FROM src").fetchone()[0]
    print("\n=== Match methods ===")
    for method, n in con.execute(f"""
        SELECT match_method, COUNT(*) FROM read_csv('{args.out}', header=true) GROUP BY 1 ORDER BY 2 DESC
    """).fetchall():
        print(f"  {method:20} {n:>8,}  ({100*n/tot:5.1f}%)")

    print("\n=== Column coverage ===")
    for c in ("state_lgd", "district_lgd", "subdistrict_lgd", "block_lgd",
              "village_lgd", "gp_lgd", "ulb_lgd", "ward_lgd"):
        n = con.execute(f"SELECT COUNT({c}) FROM read_csv('{args.out}', header=true)").fetchone()[0]
        print(f"  {c:20} {n:>8,}  ({100*n/tot:5.1f}%)")


if __name__ == "__main__":
    main()

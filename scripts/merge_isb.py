#!/usr/bin/env python3
"""Merge data.gov.in's pincode source with ISB's India Data Portal coords + metadata.

Produces data/pincode_merged.csv — a superset of data/pincode_source.csv with:
  * Chosen lat/long (resolved per row via district PIP)
  * 7 operational fields from ISB (office_id, ho_name, so_name, office_class,
    working_hours, working_days)
  * coord_source column tracking per-row provenance

Merge rule for lat/long (applied per row):
  dgov_in_district = data.gov.in coord lands inside district polygon matching
                     district_source (via bharatlas LGD_Districts PIP)
  isb_in_district  = ISB coord lands inside district polygon matching
                     district_source

  If both in district  -> prefer ISB (higher sub-district precision)
  If only one in dist  -> that one
  If neither           -> prefer ISB where available
  If ISB has no coord  -> keep data.gov.in's (even if wrong)
  If neither has one   -> coord_source='none'

Licensing: ISB fields are redistributed under ODC-By 1.0
(https://opendatacommons.org/licenses/by/1-0/). See LICENSE-DATA.md.
"""
import argparse, os, time
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
HOME = Path(os.environ["HOME"])

DGOV = ROOT / "data" / "pincode_source.csv"
ISB = ROOT / "data" / "sources" / "isb_slim.csv"
OUT = ROOT / "data" / "pincode_merged.csv"
DIST = HOME / "Downloads" / "bharatlas" / "originals" / "LGD_Districts.cca2669d.parquet"

INDIA_BBOX_LAT = (6, 37)
INDIA_BBOX_LON = (68, 97)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dgov", default=str(DGOV))
    ap.add_argument("--isb", default=str(ISB))
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()

    for p in (args.dgov, args.isb, DIST):
        if not Path(p).exists():
            raise SystemExit(f"missing input: {p}")

    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial;")
    la, lb = INDIA_BBOX_LAT
    ea, eb = INDIA_BBOX_LON

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE dg_raw AS
      SELECT * FROM read_csv('{args.dgov}', header=true, all_varchar=true, nullstr='NA')
    """)
    con.execute(f"""
      CREATE TABLE dg AS
      SELECT circlename, regionname, divisionname, officename,
             TRY_CAST(pincode AS INTEGER) AS pincode,
             officetype, delivery, district, statename,
             TRY_CAST(latitude  AS DOUBLE) AS dg_lat_raw,
             TRY_CAST(longitude AS DOUBLE) AS dg_lon_raw
      FROM dg_raw
    """)
    con.execute(f"""
      CREATE TABLE isb AS
      SELECT officename, pincode, office_id, office_class, ho_name, so_name,
             working_hours, working_days, isb_lat_raw, isb_lon_raw
      FROM (
        SELECT office_name AS officename,
               TRY_CAST(pincode AS INTEGER) AS pincode,
               office_id, office_class, ho_name, so_name,
               working_hours, working_days,
               TRY_CAST(latitude  AS DOUBLE) AS isb_lat_raw,
               TRY_CAST(longitude AS DOUBLE) AS isb_lon_raw,
               ROW_NUMBER() OVER (PARTITION BY office_name, TRY_CAST(pincode AS INTEGER)
                                  ORDER BY (CASE WHEN latitude IS NOT NULL THEN 0 ELSE 1 END), office_id) AS rn
        FROM read_csv('{args.isb}', header=true, all_varchar=true)
      )
      WHERE rn = 1
    """)
    nd = con.execute("SELECT COUNT(*) FROM dg").fetchone()[0]
    ni = con.execute("SELECT COUNT(*) FROM isb").fetchone()[0]
    print(f"[{time.time()-t0:4.1f}s] loaded: data.gov={nd:,} rows, isb={ni:,} rows")

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE j AS
      SELECT dg.*,
             i.office_id, i.office_class, i.ho_name, i.so_name,
             i.working_hours, i.working_days,
             i.isb_lat_raw, i.isb_lon_raw,
             CASE WHEN dg.dg_lat_raw BETWEEN {la} AND {lb} AND dg.dg_lon_raw BETWEEN {ea} AND {eb}
                  THEN dg.dg_lat_raw
                  WHEN dg.dg_lat_raw BETWEEN {ea} AND {eb} AND dg.dg_lon_raw BETWEEN {la} AND {lb}
                  THEN dg.dg_lon_raw
                  ELSE NULL END AS dg_lat,
             CASE WHEN dg.dg_lat_raw BETWEEN {la} AND {lb} AND dg.dg_lon_raw BETWEEN {ea} AND {eb}
                  THEN dg.dg_lon_raw
                  WHEN dg.dg_lat_raw BETWEEN {ea} AND {eb} AND dg.dg_lon_raw BETWEEN {la} AND {lb}
                  THEN dg.dg_lat_raw
                  ELSE NULL END AS dg_lon,
             CASE WHEN i.isb_lat_raw BETWEEN {la} AND {lb} AND i.isb_lon_raw BETWEEN {ea} AND {eb}
                  THEN i.isb_lat_raw ELSE NULL END AS isb_lat,
             CASE WHEN i.isb_lat_raw BETWEEN {la} AND {lb} AND i.isb_lon_raw BETWEEN {ea} AND {eb}
                  THEN i.isb_lon_raw ELSE NULL END AS isb_lon
      FROM dg LEFT JOIN isb i
        ON i.officename = dg.officename AND i.pincode = dg.pincode
    """)
    nj = con.execute("SELECT COUNT(*) FROM j").fetchone()[0]
    joined = con.execute("SELECT COUNT(office_id) FROM j").fetchone()[0]
    print(f"[{time.time()-t0:4.1f}s] joined on (officename, pincode): {joined:,}/{nj:,} rows got ISB match")

    t0 = time.time()
    norm = "LOWER(TRIM(REGEXP_REPLACE(COALESCE(x, ''), '[^A-Za-z0-9]', '', 'g')))"
    con.execute(f"""
      CREATE TABLE dg_pip AS
      WITH p AS (
        SELECT ROWID AS rid, district, dg_lat, dg_lon FROM j
        WHERE dg_lat IS NOT NULL
      )
      SELECT p.rid,
             ANY_VALUE({norm.replace('x','d.dtname')}) AS dg_pip_dist
      FROM p
      LEFT JOIN read_parquet('{DIST}') d
        ON p.dg_lon BETWEEN d.xmin AND d.xmax AND p.dg_lat BETWEEN d.ymin AND d.ymax
        AND ST_Intersects(d.geometry, ST_Point(p.dg_lon, p.dg_lat))
      GROUP BY p.rid
    """)
    con.execute(f"""
      CREATE TABLE isb_pip AS
      WITH p AS (
        SELECT ROWID AS rid, district, isb_lat, isb_lon FROM j
        WHERE isb_lat IS NOT NULL
      )
      SELECT p.rid,
             ANY_VALUE({norm.replace('x','d.dtname')}) AS isb_pip_dist
      FROM p
      LEFT JOIN read_parquet('{DIST}') d
        ON p.isb_lon BETWEEN d.xmin AND d.xmax AND p.isb_lat BETWEEN d.ymin AND d.ymax
        AND ST_Intersects(d.geometry, ST_Point(p.isb_lon, p.isb_lat))
      GROUP BY p.rid
    """)
    print(f"[{time.time()-t0:4.1f}s] district PIP done for both sources")

    t0 = time.time()
    con.execute(f"""
      CREATE TABLE resolved AS
      SELECT j.*, j.ROWID AS rid,
             {norm.replace('x','j.district')} AS claim_dist,
             dg_pip_dist, isb_pip_dist,
             {norm.replace('x','j.district')} = dg_pip_dist AS dg_ok,
             {norm.replace('x','j.district')} = isb_pip_dist AS isb_ok
      FROM j
      LEFT JOIN dg_pip  ON dg_pip.rid  = j.ROWID
      LEFT JOIN isb_pip ON isb_pip.rid = j.ROWID
    """)
    con.execute("""
      CREATE TABLE final AS
      SELECT *,
        CASE
          WHEN isb_ok  AND dg_ok  THEN 'isb'
          WHEN isb_ok  AND NOT dg_ok THEN 'isb'
          WHEN dg_ok   AND NOT isb_ok THEN 'data.gov.in'
          WHEN isb_lat IS NOT NULL AND dg_lat IS NULL THEN 'isb'
          WHEN dg_lat  IS NOT NULL AND isb_lat IS NULL THEN 'data.gov.in'
          WHEN isb_lat IS NOT NULL AND dg_lat IS NOT NULL THEN 'isb'
          WHEN dg_lat  IS NOT NULL THEN 'data.gov.in'
          ELSE 'none'
        END AS coord_source
      FROM resolved
    """)
    counts = con.execute("""
      SELECT coord_source, COUNT(*) FROM final GROUP BY 1 ORDER BY 2 DESC
    """).fetchall()
    print("[coord source picks]")
    for s, n in counts:
        print(f"  {s:15} {n:>8,}")

    t0 = time.time()
    con.execute(f"""
      COPY (
        SELECT circlename, regionname, divisionname, officename, pincode,
               officetype, delivery, district, statename,
               dg_lat_raw AS latitude,  dg_lon_raw AS longitude,
               CASE coord_source WHEN 'isb' THEN isb_lat
                                 WHEN 'data.gov.in' THEN dg_lat
                                 ELSE NULL END AS latitude_final,
               CASE coord_source WHEN 'isb' THEN isb_lon
                                 WHEN 'data.gov.in' THEN dg_lon
                                 ELSE NULL END AS longitude_final,
               coord_source,
               office_id, office_class, ho_name, so_name,
               working_hours, working_days
        FROM final
      ) TO '{args.out}' (HEADER, DELIMITER ',')
    """)
    print(f"[{time.time()-t0:4.1f}s] wrote {args.out}")


if __name__ == "__main__":
    main()

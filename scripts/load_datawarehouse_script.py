# scripts/load_datawarehouse_script.py
"""
Load transformed listings into Data Warehouse dw_real_estate
Works with transformed CSV that has columns:
listing_id,title,price_raw,area_raw,address,link,source,fetched_at,price_clean,area_clean

Author: adjusted for DuyAnh
"""

import os
import json
import csv
import hashlib
from datetime import datetime, date
import pandas as pd
import numpy as np
import mysql.connector
from mysql.connector import Error

# ---------------- paths & files ----------------
CONFIG_DB = "config/db_connection.json"
TRANSFORMED_DIR = "data/transformed"
LOG_DIR = "logs"
DW_DUMP_DIR = "datawarehouse_dump"

WAREHOUSE_LOG = os.path.join(LOG_DIR, "warehouse_log.csv")
ERROR_LOG = os.path.join(LOG_DIR, "error_log.csv")

os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(DW_DUMP_DIR, exist_ok=True)

# ---------------- helper logging ----------------
def write_csv_row(path, header, row):
    exists = os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=header)
        if not exists:
            writer.writeheader()
        writer.writerow(row)

def log_warehouse(batch_id, file_name, staging_count, inserted, status, message=""):
    header = ["timestamp","batch_id","file","staging_count","inserted","status","message"]
    row = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "batch_id": batch_id,
        "file": file_name,
        "staging_count": staging_count,
        "inserted": inserted,
        "status": status,
        "message": message
    }
    write_csv_row(WAREHOUSE_LOG, header, row)

def log_error(batch_id, message):
    header = ["timestamp","batch_id","message"]
    row = {"timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "batch_id": batch_id, "message": message}
    write_csv_row(ERROR_LOG, header, row)

# ---------------- load config ----------------
def load_db_cfg(path=CONFIG_DB):
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    if "warehouse_db" not in cfg:
        raise KeyError("config/db_connection.json missing 'warehouse_db'")
    return cfg["warehouse_db"]

# ---------------- find latest transformed file ----------------
def find_latest_transformed():
    if not os.path.isdir(TRANSFORMED_DIR):
        return None
    files = [f for f in os.listdir(TRANSFORMED_DIR) if f.startswith("combined_listings") and f.endswith(".csv")]
    if not files:
        return None
    files.sort()
    return os.path.join(TRANSFORMED_DIR, files[-1])

# ---------------- db connect ----------------
def connect_dw(cfg):
    try:
        conn = mysql.connector.connect(
            host=cfg.get("host","localhost"),
            port=cfg.get("port",3306),
            user=cfg.get("user"),
            password=cfg.get("password",""),
            database=cfg.get("database"),
            auth_plugin=cfg.get("auth_plugin","mysql_native_password"),
            autocommit=False
        )
        return conn
    except Error as e:
        raise Exception(f"DW connection error: {e}")

# ---------------- validate schema exists (no create) ----------------
REQUIRED_TABLES = ["dim_date","dim_location","dim_property_type","dim_price_band","dim_legal_status","fact_listings"]
def validate_schema(conn):
    cur = conn.cursor()
    cur.execute("SHOW TABLES;")
    existing = {r[0] for r in cur.fetchall()}
    missing = [t for t in REQUIRED_TABLES if t not in existing]
    if missing:
        raise Exception(f"Missing DW tables: {missing}")

# ---------------- utilities: parse/clean ----------------
def parse_price(value, fallback=None):
    try:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return fallback
        return float(value)
    except Exception:
        s = str(value).lower()
        import re
        m = re.search(r"([\d\.]+)\s*tỷ", s)
        if m: return float(m.group(1)) * 1_000_000_000
        m = re.search(r"([\d\.]+)\s*triệu", s)
        if m: return float(m.group(1)) * 1_000_000
        digits = re.sub(r"[^\d]", "", s)
        return float(digits) if digits else fallback

def parse_area(value, fallback=None):
    try:
        if value is None or (isinstance(value, float) and np.isnan(value)):
            return fallback
        return float(value)
    except Exception:
        import re
        s = str(value)
        m = re.search(r"[\d\.]+", s)
        return float(m.group(0)) if m else fallback

def parse_listing_date(fetched_at):
    try:
        if isinstance(fetched_at, (date, datetime)):
            return fetched_at.date() if isinstance(fetched_at, datetime) else fetched_at
        dt = pd.to_datetime(fetched_at, dayfirst=False, errors="coerce")
        if pd.isna(dt):
            return None
        return dt.date()
    except Exception:
        return None

def split_address(raw_addr):
    if raw_addr is None or (isinstance(raw_addr, float) and np.isnan(raw_addr)):
        return {"street":None,"ward":None,"district":None,"city":None,"full_address":None}
    s = str(raw_addr).strip()
    s = s.lstrip("·").strip()
    parts = [p.strip() for p in s.split(",") if p.strip()]
    city = parts[-1] if len(parts)>=1 else None
    district = None; ward = None; street = None
    for p in parts:
        low = p.lower()
        if "quận" in low or "huyện" in low or "tp" in low:
            district = p
        if "phường" in low or "xã" in low:
            ward = p
    if len(parts) >= 2:
        for p in parts:
            low = p.lower()
            if ("quận" not in low) and ("huyện" not in low) and ("phường" not in low) and ("xã" not in low) and (p != city):
                street = p
                break
    full_address = s
    return {"street":street,"ward":ward,"district":district,"city":city,"full_address":full_address}

def detect_property_type(title):
    if title is None or (isinstance(title, float) and np.isnan(title)): return None
    t = str(title).lower()
    if ("căn hộ" in t) or ("chung cư" in t): return "Căn hộ"
    if ("nhà" in t and "phố" in t) or ("nhà" in t and "mặt tiền" in t) or ("nhà" in t and "ngõ" in t): return "Nhà"
    if "đất" in t: return "Đất"
    return "Khác"

def detect_legal_status(title, address=None):
    x = (str(title or "") + " " + str(address or "")).lower()
    if "sổ đỏ" in x or "sổ hồng" in x or "sổ" in x:
        return "Sổ đỏ/Hồng"
    if "giấy tay" in x:
        return "Giấy tay"
    return "Không rõ"

def compute_location_hash(city,district,ward,street,full_address):
    raw = "|".join([
        (city or "").strip().lower(),
        (district or "").strip().lower(),
        (ward or "").strip().lower(),
        (street or "").strip().lower(),
        (full_address or "").strip().lower()
    ])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

# ---------------- sanitize values before DB insert ----------------
def sanitize(v):
    if v is None:
        return None
    if isinstance(v, (float,)) and np.isnan(v):
        return None
    if pd.isna(v):
        return None
    try:
        if isinstance(v, (pd.Timestamp,)):
            if pd.isna(v):
                return None
            return v.to_pydatetime()
    except Exception:
        pass
    return v
# ---------------- DIM upsert & FACT insert ----------------

def upsert_dim_date(conn, cursor, dt: date):
    if dt is None:
        return None
    date_str = dt.strftime("%Y-%m-%d")
    cursor.execute("SELECT date_id FROM dim_date WHERE date=%s", (date_str,))
    res = cursor.fetchone()
    if res:
        return res[0]
    quarter = (dt.month - 1) // 3 + 1
    day_of_week = dt.isoweekday()
    week_of_year = dt.isocalendar()[1]
    cursor.execute(
        """INSERT INTO dim_date (date, day, month, quarter, year, day_of_week, week_of_year)
           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        (date_str, dt.day, dt.month, quarter, dt.year, day_of_week, week_of_year)
    )
    conn.commit()
    return cursor.lastrowid

def upsert_dim_location(conn, cursor, city, district, ward, street, full_address):
    hash_key = hashlib.sha256(
        "|".join([str(city or ""), str(district or ""), str(ward or ""), str(street or ""), str(full_address or "")]).encode("utf-8")
    ).hexdigest()
    cursor.execute("SELECT location_id FROM dim_location WHERE hash_key=%s", (hash_key,))
    res = cursor.fetchone()
    if res:
        return res[0]
    cursor.execute(
        """INSERT INTO dim_location (city, district, ward, street, full_address, hash_key)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        (city, district, ward, street, full_address, hash_key)
    )
    conn.commit()
    return cursor.lastrowid

def find_price_band(cursor, price):
    if price is None:
        return None
    cursor.execute(
        "SELECT price_band_id FROM dim_price_band WHERE min_vnd<=%s AND max_vnd>=%s LIMIT 1",
        (price, price)
    )
    res = cursor.fetchone()
    return res[0] if res else None



def upsert_dim_property_type(conn, cursor, property_type):
    """
    Upsert property type into dim_property_type, return id
    """
    if property_type is None:
        property_type = "Khác"
    cursor.execute("SELECT property_type_id FROM dim_property_type WHERE type_name=%s", (property_type,))
    res = cursor.fetchone()
    if res:
        return res[0]
    cursor.execute(
        "INSERT INTO dim_property_type (type_name) VALUES (%s)", (property_type,)
    )
    conn.commit()
    return cursor.lastrowid

def upsert_dim_legal_status(conn, cursor, legal_status):
    """
    Upsert legal status into dim_legal_status, return id
    """
    if legal_status is None:
        legal_status = "Không rõ"
    cursor.execute("SELECT legal_status_id FROM dim_legal_status WHERE status_name=%s", (legal_status,))
    res = cursor.fetchone()
    if res:
        return res[0]
    cursor.execute(
        "INSERT INTO dim_legal_status (status_name) VALUES (%s)", (legal_status,)
    )
    conn.commit()
    return cursor.lastrowid


def insert_fact(cursor, fact_row: dict, mappings: dict):
    """
    Insert one row into fact_listings
    fact_row: dict containing listing_id, price, area_m2, price_per_m2, bedrooms, bathrooms, floors, is_price_missing, fetched_at, ingest_batch_id
    mappings: dict containing date_id, location_id, property_type_id, price_band_id, legal_status_id
    """
    columns = [
        "listing_id","price","price_per_m2","area_m2","bedrooms","bathrooms","floors",
        "date_id","location_id","property_type_id","price_band_id","legal_status_id",
        "is_price_missing","fetched_at","ingest_batch_id"
    ]
    values = [
        fact_row.get("listing_id"),
        fact_row.get("price"),
        fact_row.get("price_per_m2"),
        fact_row.get("area_m2"),
        fact_row.get("bedrooms"),
        fact_row.get("bathrooms"),
        fact_row.get("floors"),
        mappings.get("date_id"),
        mappings.get("location_id"),
        mappings.get("property_type_id"),
        mappings.get("price_band_id"),
        mappings.get("legal_status_id"),
        fact_row.get("is_price_missing"),
        fact_row.get("fetched_at"),
        fact_row.get("ingest_batch_id")
    ]
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO fact_listings ({','.join(columns)}) VALUES ({placeholders})"
    cursor.execute(sql, values)
    return 1  # inserted count


def dump_dw(conn):
    """
    Dump all DW tables to CSV in DW_DUMP_DIR
    """
    tables = ["dim_date", "dim_location", "dim_property_type", "dim_price_band", "dim_legal_status", "fact_listings"]
    for tbl in tables:
        df = pd.read_sql(f"SELECT * FROM {tbl}", conn)
        outp = os.path.join(DW_DUMP_DIR, f"{tbl}.csv")
        df.to_csv(outp, index=False, encoding="utf-8")

# from sqlalchemy import create_engine

# def dump_dw(cfg):
#     """
#     Dump all DW tables to CSV in DW_DUMP_DIR using SQLAlchemy engine
#     """
#     tables = ["dim_date", "dim_location", "dim_property_type", "dim_price_band", "dim_legal_status", "fact_listings"]

#     # Tạo SQLAlchemy engine
#     engine = create_engine(
#         f"mysql+mysqlconnector://{cfg['user']}:{cfg['password']}@{cfg['host']}:{cfg.get('port',3306)}/{cfg['database']}"
#     )

#     for tbl in tables:
#         try:
#             df = pd.read_sql(f"SELECT * FROM {tbl}", engine)
#             outp = os.path.join(DW_DUMP_DIR, f"{tbl}.csv")
#             df.to_csv(outp, index=False, encoding="utf-8")
#             print(f"Dumped table {tbl} -> {outp}")
#         except Exception as e:
#             print(f"Failed to dump {tbl}: {e}")




# ---------------- DIM upsert functions ----------------
# ... [giữ nguyên các hàm upsert_dim_date, upsert_dim_location, upsert_dim_property_type, upsert_dim_legal_status, find_price_band, insert_fact, dump_dw] ...

# ---------------- main run ----------------
def run_load_datawarehouse():
    batch_id = datetime.now().strftime("%Y%m%d%H%M%S")
    filep = find_latest_transformed()
    if not filep:
        msg = "No transformed file found in data/transformed"
        print(msg); log_error(batch_id, msg); return

    print(f"Đã load transformed file: {filep}")
    df = pd.read_csv(filep)
    staging_count = len(df)

    # --- Normalize numeric columns safely ---
    if "price_clean" in df.columns:
        df["price"] = pd.to_numeric(df["price_clean"], errors="coerce")
    else:
        df["price"] = df["price_raw"].apply(parse_price)
    df["price"] = df["price"].where(pd.notna(df["price"]), None)

    if "area_clean" in df.columns:
        df["area_m2"] = pd.to_numeric(df["area_clean"], errors="coerce")
    else:
        df["area_m2"] = df["area_raw"].apply(parse_area)
    df["area_m2"] = df["area_m2"].where(pd.notna(df["area_m2"]), None)

    def calc_ppm(r):
        try:
            if pd.notna(r["price"]) and pd.notna(r["area_m2"]) and r["area_m2"] > 0:
                return int(float(r["price"]) / float(r["area_m2"]))
        except Exception:
            return None
    df["price_per_m2"] = df.apply(calc_ppm, axis=1)

    for col in ["bedrooms","bathrooms","floors"]:
        df[col] = pd.to_numeric(df.get(col, pd.Series([None]*len(df))), errors="coerce")
        df[col] = df[col].where(pd.notna(df[col]), None)

    df["listing_date"] = df["fetched_at"].apply(lambda x: parse_listing_date(x) or None)
    df["fetched_at"] = df["fetched_at"].apply(lambda x: str(x) if pd.notna(x) else None)

    addr_parsed = df["address"].apply(split_address)
    df["street"] = addr_parsed.apply(lambda x: x["street"])
    df["ward"] = addr_parsed.apply(lambda x: x["ward"])
    df["district"] = addr_parsed.apply(lambda x: x["district"])
    df["city"] = addr_parsed.apply(lambda x: x["city"])
    df["full_address"] = addr_parsed.apply(lambda x: x["full_address"])

    df["property_type"] = df["title"].apply(detect_property_type)
    df["legal_status"] = df.apply(lambda r: detect_legal_status(r["title"], r["address"]), axis=1)

    df["is_price_missing"] = df["price"].isna()
    ingest_batch = os.path.basename(filep).replace("combined_listings_","").replace(".csv","")
    df["ingest_batch_id"] = ingest_batch

    required = ["listing_id","price","area_m2","listing_date","city","district","ward","street","full_address","property_type","legal_status","ingest_batch_id"]
    missing_cols = [c for c in required if c not in df.columns]
    if missing_cols:
        msg = f"Transformed missing required cols: {missing_cols}"
        print(msg); log_error(batch_id, msg); return

    try:
        cfg = load_db_cfg()
        conn = connect_dw(cfg)
        validate_schema(conn)
        cursor = conn.cursor()
    except Exception as e:
        msg = f"Connection/Schema error: {e}"
        print(msg); log_error(batch_id, msg); return

    inserted = 0
    try:
        for idx, row in df.iterrows():
            if row["listing_date"] is None:
                log_error(batch_id, f"Row {idx} skip: invalid listing_date -> {row.get('fetched_at')}")
                continue
            ld = row["listing_date"]
            if isinstance(ld, str):
                try:
                    ld = pd.to_datetime(ld, errors="coerce")
                    ld = None if pd.isna(ld) else ld.date()
                except Exception:
                    ld = None
            if ld is None:
                log_error(batch_id, f"Row {idx} skip after parsing date -> {row.get('fetched_at')}")
                continue

            date_id = upsert_dim_date(conn, cursor, ld)
            loc_id = upsert_dim_location(conn, cursor, row["city"], row["district"], row["ward"], row["street"], row["full_address"])
            prop_id = upsert_dim_property_type(conn, cursor, row["property_type"])
            legal_id = upsert_dim_legal_status(conn, cursor, row["legal_status"])
            price_band_id = find_price_band(cursor, sanitize(row["price"]))

            mappings = {
                "date_id": date_id,
                "location_id": loc_id,
                "property_type_id": prop_id,
                "price_band_id": price_band_id,
                "legal_status_id": legal_id
            }

            clean_row = {
                "listing_id": sanitize(row.get("listing_id")),
                "price": sanitize(row.get("price")),
                "price_per_m2": sanitize(row.get("price_per_m2")),
                "area_m2": sanitize(row.get("area_m2")),
                "bedrooms": sanitize(row.get("bedrooms")),
                "bathrooms": sanitize(row.get("bathrooms")),
                "floors": sanitize(row.get("floors")),
                "is_price_missing": bool(row.get("is_price_missing", False)),
                "fetched_at": sanitize(row.get("fetched_at")),
                "ingest_batch_id": sanitize(row.get("ingest_batch_id"))
            }

            try:
                inserted += insert_fact(cursor, clean_row, mappings)
            except Exception as e:
                log_error(batch_id, f"Row {idx} insert error: {e}")
                continue

        conn.commit()

        if inserted != staging_count:
            conn.rollback()
            msg = f"Batch mismatch: staging_count={staging_count}, inserted={inserted}. Rolled back."
            print(msg)
            log_error(batch_id, msg)
            log_warehouse(batch_id, os.path.basename(filep), staging_count, inserted, "FAIL", msg)
            return

        log_warehouse(batch_id, os.path.basename(filep), staging_count, inserted, "SUCCESS", "DW load completed")
        print(f" DW load OK. Inserted={inserted}")

        dump_dw(conn)

        today = datetime.now().strftime("%Y-%m-%d")
        archive_dir = os.path.join("data/archive", today)
        os.makedirs(archive_dir, exist_ok=True)
        dst = os.path.join(archive_dir, os.path.basename(filep))
        if not os.path.exists(dst):
            os.replace(filep, dst)
        else:
            os.remove(filep)

    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        msg = f"Error during DW load: {e}"
        print(msg)
        log_error(batch_id, msg)
        log_warehouse(batch_id, os.path.basename(filep), staging_count, inserted, "FAIL", msg)
    finally:
        try:
            conn.close()
        except:
            pass

if __name__ == "__main__":
    run_load_datawarehouse()

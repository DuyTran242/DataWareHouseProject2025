# utils/extract_utils.py
import os
import json
import hashlib
import pandas as pd
from datetime import datetime
import requests
from bs4 import BeautifulSoup
import mysql.connector
from mysql.connector import Error
import time

import os
import json
import hashlib
import pandas as pd
from datetime import datetime
from mysql.connector import Error
import mysql.connector
from selenium_crawlers import crawl_data_selenium   # ✅ import mới

# ==============================
# Load config
# ==============================

def load_config(config_path="config/config.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return config

def load_db_connection(db_path="config/db_connection.json"):
    with open(db_path, "r", encoding="utf-8") as f:
        db_config = json.load(f)
    return db_config

# ==============================
# Prepare folders
# ==============================
def prepare_folders(paths):
   """
    Tạo các thư mục cần thiết cho ETL.
    - Nếu thư mục đã tồn tại -> giữ nguyên
    - Nếu chưa tồn tại -> tạo mới
    """
   for key in ["raw", "archive", "logs"]:
        folder_path = paths[key]

        # Nếu chưa tồn tại thì tạo mới
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
            print(f"Created folder: {folder_path}")
        else:
            print(f"Folder already exists: {folder_path}")

# ==============================
# Connect Staging DB
# ==============================
def connect_staging(db_config):
    cfg = db_config["staging_db"]
    try:
        conn = mysql.connector.connect(
            host=cfg["host"],
            port=cfg["port"],
            user=cfg["user"],
            password=cfg["password"],
            database=cfg["database"]
        )
        print("Connected to Staging DB")
        return conn
    except Error as e:
        raise Exception(f"Cannot connect to Staging DB: {e}")

# ==============================
# Validate CSV
# ==============================
def validate_csv(df, required_columns):
    missing_cols = [col for col in required_columns if col not in df.columns]
    if missing_cols:
        raise Exception(f"Missing columns in DataFrame: {missing_cols}")

# ==============================
# Backup CSV + MD5
# ==============================
def backup_csv(file_path, archive_dir):
    os.makedirs(archive_dir, exist_ok=True)
    base_name = os.path.basename(file_path)
    archive_path = os.path.join(archive_dir, base_name)
    # Copy file
    pd.read_csv(file_path).to_csv(archive_path, index=False)
    # MD5 checksum
    md5_hash = hashlib.md5()
    with open(archive_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            md5_hash.update(chunk)
    print(f"Backup saved to {archive_path}, MD5={md5_hash.hexdigest()}")

# ==============================
# Log extract
# ==============================
def log_extract(paths, file_name, num_records):
    log_file = os.path.join(paths["logs"], "extract_log.csv")
    os.makedirs(paths["logs"], exist_ok=True)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_df = pd.DataFrame([{
        "timestamp": now,
        "file_name": file_name,
        "num_records": num_records
    }])
    if os.path.exists(log_file):
        log_df.to_csv(log_file, mode='a', header=False, index=False)
    else:
        log_df.to_csv(log_file, index=False)
    print(f" Extract log updated: {log_file}")



# def run_extract():
#     config = load_config()
#     db_config = load_db_connection()
#     paths = config["paths"]
    
#     # Prepare folders
#     prepare_folders(paths)
    
#     # Connect staging DB
#     conn = connect_staging(db_config)
#     conn.close()
    
#     # Crawl data bằng Selenium
#     df = crawl_data_selenium(max_records=config["extract"]["max_records"])
    
#     # Validate
#     required_columns = ["listing_id","title","price_raw","area_raw","address","link","source","fetched_at"]
#     validate_csv(df, required_columns)
    
#     # Save CSV
#     today = datetime.now().strftime("%Y-%m-%d")
#     raw_file = os.path.join(paths["raw"], f"listings_{today}.csv")
#     df.to_csv(raw_file, index=False)
#     print(f"✅ CSV saved: {raw_file}, records: {len(df)}")
    
#     # Backup
#     archive_dir = os.path.join(paths["archive"], today)
#     backup_csv(raw_file, archive_dir)
    
#     # Log extract
#     log_extract(paths, os.path.basename(raw_file), len(df))

def run_extract():
    #  6.1.1. Load config.json & db_connection.json
 #    - Lấy paths.raw, paths.archive
 #       - Lấy max_records
 #       - Kiểm tra cấu hình hợp lệ
    config = load_config()
    db_config = load_db_connection()
    paths = config["paths"]
# 6.1.2 Chuẩn bị thư mục làm việc (prepare_folders)
#        - Xóa file dump cũ
#       - Tạo thư mục raw/, archive/YYYY-MM-DD/
    # 1️ Chuẩn bị thư mục
    prepare_folders(paths)
# 6.1.3. Kiểm tra kết nối DB Staging
#    - connect_staging()
#        - Nếu lỗi → STOP
    # 2️ Kết nối Staging DB
    conn = connect_staging(db_config)
    conn.close()
# 6.1.4. Crawl dữ liệu bằng Selenium
# - crawl_data_selenium()
#   - Trả về:
#   df_bds (Batdongsan)
#  df_alo (Alonhadat)
# df_mb (Muaban)
#   df_all (hợp nhất)
    # 3️ Crawl data bằng Selenium
    df_all, df_bds, df_alo = crawl_data_selenium(max_records=config["extract"]["max_records"])

    today = datetime.now().strftime("%Y-%m-%d")
#     6.1.5. Lưu file RAW theo từng nguồn
#  raw/batdongsan_YYYY-MM-DD.csv
#  raw/alonhadat_YYYY-MM-DD.csv
# raw/muaban_YYYY-MM-DD.csv

    # Lưu từng file riêng
    raw_bds = os.path.join(paths["raw"], f"batdongsan_{today}.csv")
    raw_alo = os.path.join(paths["raw"], f"alonhadat_{today}.csv")

    df_bds.to_csv(raw_bds, index=False)
    df_alo.to_csv(raw_alo, index=False)

    print(f" Saved: {raw_bds} ({len(df_bds)})")
    print(f" Saved: {raw_alo} ({len(df_alo)})")
#     6.1.6. Validate schema của file tổng hợp
#  validate_csv(df_all, required_columns)
# Nếu thiếu cột / sai format → STOP 

    # Gộp để validate và backup
    validate_csv(df_all, ["listing_id", "title", "price_raw", "area_raw", "address", "link", "source", "fetched_at"])
#     6.1.7. Lưu file tổng hợp listings_all_YYYY-MM-DD.csv
#  - Phục vụ transform & staging

    raw_all = os.path.join(paths["raw"], f"listings_all_{today}.csv")
    df_all.to_csv(raw_all, index=False)
    print(f" Combined CSV: {raw_all} ({len(df_all)} records)")
# 6.1.8. Backup file tổng hợp
#   archive/YYYY-MM-DD/listings_all_*.csv
# - Tính checksum SHA256
    # Backup
    archive_dir = os.path.join(paths["archive"], today)
    backup_csv(raw_all, archive_dir)
#     6.1.9. Ghi log extract
#  - extract_log.csv
#  - file name
#  - số record
#   - timestamp

    # Log extract
    log_extract(paths, os.path.basename(raw_all), len(df_all))

# # ==============================
# # Run
# # ==============================
if __name__ == "__main__":
    run_extract()

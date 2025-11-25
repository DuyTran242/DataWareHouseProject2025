# scripts/load_staging_script.py
import os
import json
import pandas as pd
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import glob
import hashlib
import shutil

# =========================================================
# 1. Load config
# =========================================================
def load_config(path="config/config.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_db_connection(path="config/db_connection.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# =========================================================
# 2. MySQL connector
# =========================================================
def connect_mysql(db_cfg):
    try:
        conn = mysql.connector.connect(
            host=db_cfg["host"],
            port=db_cfg["port"],
            user=db_cfg["user"],
            password=db_cfg["password"],
            database=db_cfg["database"]
        )
        return conn
    except Error as e:
        raise Exception(f"MySQL connection error: {e}")

# =========================================================
# 3. Process Log (control.process_log)
# =========================================================
def start_process_log(control_db, process_code, batch_id):
    conn = connect_mysql(control_db)
    cursor = conn.cursor()
    sql = """
    INSERT INTO process_log (process_code, status, start_time, message)
    VALUES (%s, 'PS', NOW(), %s)
    """
    cursor.execute(sql, (process_code, f"Batch {batch_id} started"))
    conn.commit()
    process_id = cursor.lastrowid
    cursor.close()
    conn.close()
    return process_id


def end_process_log(control_db, process_id, status, msg):
    conn = connect_mysql(control_db)
    cursor = conn.cursor()
    sql = """
    UPDATE process_log
    SET status=%s, end_time=NOW(), message=%s
    WHERE id=%s
    """
    cursor.execute(sql, (status, msg, process_id))
    conn.commit()
    cursor.close()
    conn.close()

# =========================================================
# 4. Error Log
# =========================================================
def write_error_log(control_db, batch_id, message):
    conn = connect_mysql(control_db)
    cursor = conn.cursor()
    sql = """
    INSERT INTO error_log (job_id, error_message)
    VALUES (%s, %s)
    """
    cursor.execute(sql, (batch_id, message))
    conn.commit()
    cursor.close()
    conn.close()

# =========================================================
# 5. Utility: Lấy file CSV mới nhất
# =========================================================
def get_latest_csv(raw_path, prefix):
    pattern = os.path.join(raw_path, f"{prefix}_*.csv")
    files = glob.glob(pattern)
    if not files:
        return None
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]

# =========================================================
# 6. Backup / Archive
# =========================================================
def save_to_staging(csv_path, source_name):
    staging_dir = "data/staging"
    os.makedirs(staging_dir, exist_ok=True)
    staging_path = os.path.join(staging_dir, f"{source_name}_clean.csv")
    shutil.copy(csv_path, staging_path)
    print(f"[STAGING] Saved cleaned file → {staging_path}")
    return staging_path

def save_to_archive(csv_path, source_name):
    today = datetime.now().strftime("%Y-%m-%d")
    archive_dir = f"data/archive/{today}"
    os.makedirs(archive_dir, exist_ok=True)
    archive_path = os.path.join(archive_dir, f"{source_name}_raw.csv")
    shutil.copy(csv_path, archive_path)
    print(f"[ARCHIVE] Archived raw file → {archive_path}")
    return archive_path

# =========================================================
# 7. Generate ETL HTML report
# =========================================================
def generate_etl_report(batch_id, processed_files, errors):
    today = datetime.now().strftime("%Y-%m-%d")
    archive_dir = f"data/archive/{today}"
    os.makedirs(archive_dir, exist_ok=True)
    report_path = os.path.join(archive_dir, "etl_report.html")
    html = f"""
    <html>
        <head><title>ETL Report - {today}</title></head>
        <body>
            <h2>ETL Summary Report - Batch {batch_id}</h2>
            <h3>Processed Files</h3>
            <ul>
                {''.join([f"<li>{f}</li>" for f in processed_files])}
            </ul>
            <h3>Errors</h3>
            <ul>
                {''.join([f"<li>{e}</li>" for e in errors])}
            </ul>
            <p><b>Generated at:</b> {datetime.now()}</p>
        </body>
    </html>
    """
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[REPORT] Generated ETL report → {report_path}")

# =========================================================
# 8. Load CSV vào staging_db
# =========================================================
def load_csv_to_staging(staging_db, file_path, batch_id):
    print(f"▶ Loading file: {file_path}")
    df = pd.read_csv(file_path)
    required = ["listing_id","title","price_raw","area_raw",
                "address","link","source","fetched_at"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise Exception(f"Missing columns: {missing}")

    conn = connect_mysql(staging_db)
    cursor = conn.cursor()
    insert_sql = """
        INSERT INTO stg_real_estate (
            listing_id, title, price_raw, area_raw, address, link,
            source, fetched_at, ingest_batch_id
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            title=VALUES(title),
            price_raw=VALUES(price_raw),
            area_raw=VALUES(area_raw),
            address=VALUES(address),
            link=VALUES(link),
            source=VALUES(source),
            fetched_at=VALUES(fetched_at),
            ingest_batch_id=VALUES(ingest_batch_id)
    """
    count = 0
    for _, row in df.iterrows():
        cursor.execute(insert_sql, (
            row["listing_id"], row["title"], row["price_raw"], row["area_raw"],
            row["address"], row["link"], row["source"], row["fetched_at"], batch_id
        ))
        count += 1
    conn.commit()
    cursor.close()
    conn.close()
    print(f"  ✔ Loaded {count} records")
    return count

# =========================================================
# 9. Main Run
# =========================================================
def run_load_staging():
#     6.3.1. Load config.json & db_connection.json
#   - Đọc đường dẫn raw/
#  - Lấy thông tin staging_db và controller_db
    print("========== LOAD TO STAGING START ==========")
    config = load_config()
    db_cfg = load_db_connection()

    raw_path = config["paths"]["raw"]
    staging_db = db_cfg["staging_db"]
    control_db = db_cfg["controller_db"]  # chú ý phải có control_db trong db_connection.json
    # 6.3.2. Sinh batch_id = YYYYMMDDHHMMSS

    batch_id = datetime.now().strftime("%Y%m%d%H%M%S")
#     6.3.3. Ghi log START vào db.controller
#  start_process_log("LOAD_STAGING")
#  status = PS (Processing)
    process_id = start_process_log(control_db, "LOAD_STAGING", batch_id)

    processed_files = []
    errors = []

#     6.3.4. Tìm file CSV mới nhất của từng nguồn
# - get_latest_csv(raw_path, "batdongsan")
#  - get_latest_csv(raw_path, "alonhadat")
#   - Nếu không có file → ghi error_log
#  - Nếu không có file nào → STOP

    try:
        file_bds = get_latest_csv(raw_path, "batdongsan")
        file_ahn = get_latest_csv(raw_path, "alonhadat")

        csv_files = []
        if file_bds: csv_files.append(file_bds)
        else: write_error_log(control_db, batch_id, "Không tìm thấy file batdongsan_*")

        if file_ahn: csv_files.append(file_ahn)
        else: write_error_log(control_db, batch_id, "Không tìm thấy file alonhadat_*")

        if not csv_files:
            raise Exception("Không tìm thấy CSV nào để load lên staging")
#         6.3.5. Lặp qua danh sách CSV cần load FOR each file IN csv_files: 
# - load_csv_to_staging(staging_db, file, batch_id)
#  → Insert batch từng row
#  - save_to_staging(file, source
#  → Copy file vào data/staging/
# - save_to_archive(file, source)
#   → Copy file vào data/archive/source/DATE/

        total_loaded = 0
        for file in csv_files:
            total_loaded += load_csv_to_staging(staging_db, file, batch_id)
            source_name = os.path.basename(file).split("_")[0]
            processed_files.append(save_to_staging(file, source_name))
            save_to_archive(file, source_name)
#             6.3.6. Ghi log SUCCESS
# end_process_log(status="SU", message="Loaded X records")

        end_process_log(control_db, process_id, "SU", f"Loaded {total_loaded} records")
#         6.3.7. Sinh báo cáo ETL
# generate_etl_report(batch_id, processed_files, errors)
        generate_etl_report(batch_id, processed_files, errors)
        print("========== LOAD TO STAGING DONE ==========")

    except Exception as e:
        errors.append(str(e))
        write_error_log(control_db, batch_id, str(e))
        end_process_log(control_db, process_id, "ER", str(e))
        generate_etl_report(batch_id, processed_files, errors)
        print("ERROR:", e)
        print("========== LOAD TO STAGING FAILED ==========")

# =========================================================
# RUN
# =========================================================
if __name__ == "__main__":
    run_load_staging()

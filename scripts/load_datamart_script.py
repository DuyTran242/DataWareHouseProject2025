import os
import sys
import pandas as pd
from datetime import datetime
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from utils.db_utils import get_connection
from utils.log_utils import log_datamart

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGGREGATE_DIR = os.path.join(BASE_DIR, "data", "aggregate")
DATAMART_DIR = os.path.join(BASE_DIR, "data", "datamart")
ARCHIVE_DIR = os.path.join(BASE_DIR, "data", "archive")

os.makedirs(DATAMART_DIR, exist_ok=True)


# -----------------------------
# 1. Lấy ngày mới nhất từ 5 file aggregate
# -----------------------------
def extract_date_from_filename(filename):
    try:
        date_str = filename.split("_")[-1].replace(".csv", "")
        return datetime.strptime(date_str, "%Y-%m-%d")
    except:
        return None


# def detect_latest_aggregate_date():
#     files = os.listdir(AGGREGATE_DIR)
#     dated_files = [
#         (f, extract_date_from_filename(f)) for f in files if f.endswith(".csv")
#     ]
#     dated_files = [(f, d) for f, d in dated_files if d is not None]

#     if not dated_files:
#         raise ValueError("Không có file aggregate hợp lệ!")

#     latest_file, latest_date = max(dated_files, key=lambda x: x[1])
#     return latest_date.strftime("%Y-%m-%d")


# -----------------------------
# 1. Lấy ngày mới nhất và 5 file aggregate
# -----------------------------
def get_latest_aggregate_files():
    files = os.listdir(AGGREGATE_DIR)
    dated_files = [(f, extract_date_from_filename(f)) for f in files if f.endswith(".csv")]
    dated_files = [(f, d) for f, d in dated_files if d is not None]

    if not dated_files:
        raise ValueError("Không có file aggregate hợp lệ!")

    # Lấy ngày mới nhất
    latest_date = max(dated_files, key=lambda x: x[1])[1]
    latest_date_str = latest_date.strftime("%Y-%m-%d")

    # Lấy tất cả file của ngày mới nhất
    latest_files = [f for f, d in dated_files if d == latest_date]
    return latest_date_str, latest_files


# -----------------------------
# 2. Load file CSV vào DataMart
# -----------------------------
def load_price_summary(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"avg_price_by_district_{date_str}.csv")
    df = pd.read_csv(path)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM price_summary WHERE report_date = %s", (date_str,))
    conn.commit()

    for _, row in df.iterrows():
        cursor.execute("""
            INSERT INTO price_summary(district, avg_price, median_price, count_listing, area_range, report_date)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            row["district"],
            row["avg_price"],
            row["median_price"],
            row["count_listing"],
            row.get("area_range", None),
            date_str
        ))

    conn.commit()


def load_trend_analysis(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"trend_analysis_{date_str}.csv")
    df = pd.read_csv(path)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM trend_analysis")
    conn.commit()

    for _, row in df.iterrows():
        cursor.execute("""
            INSERT INTO trend_analysis(district, month, year, avg_price, price_change_pct)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            row["district"],
            row["month"],
            row["year"],
            row["avg_price"],
            row["price_change_pct"]
        ))

    conn.commit()


def load_district_overview(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"district_overview_{date_str}.csv")
    df = pd.read_csv(path)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM district_overview")
    conn.commit()

    for _, row in df.iterrows():
        cursor.execute("""
            INSERT INTO district_overview(district, total_listings, avg_area, avg_price, avg_price_per_m2)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            row["district"],
            row["total_listings"],
            row["avg_area"],
            row["avg_price"],
            row["avg_price_per_m2"]
        ))

    conn.commit()


def load_data_mart_summary(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"data_mart_summary_{date_str}.csv")
    df = pd.read_csv(path)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM data_mart_summary")
    conn.commit()

    for _, row in df.iterrows():
        cursor.execute("""
            INSERT INTO data_mart_summary(city, price_band, cnt, updated_at)
            VALUES (%s, %s, %s, %s)
        """, (
            row["city"],
            row["price_band"],
            row["cnt"],
            datetime.now()
        ))

    conn.commit()


# -----------------------------
# 3. Backup Snapshot vào archive/
# -----------------------------
def backup_snapshot(date_str):
    snapshot_dir = os.path.join(ARCHIVE_DIR, date_str, "datamart")
    os.makedirs(snapshot_dir, exist_ok=True)

    for f in os.listdir(AGGREGATE_DIR):
        if date_str in f:
            src = os.path.join(AGGREGATE_DIR, f)
            dst = os.path.join(snapshot_dir, f)
            pd.read_csv(src).to_csv(dst, index=False)


# -----------------------------
# 4. MAIN
# -----------------------------
def main():
    try:
        date_str = get_latest_aggregate_files()
        conn = get_connection("datamart_db")

        load_price_summary(date_str, conn)
        load_trend_analysis(date_str, conn)
        load_district_overview(date_str, conn)
        load_data_mart_summary(date_str, conn)

        backup_snapshot(date_str)

        log_datamart("SUCCESS", f"Load DataMart thành công cho ngày {date_str}")
        conn.close()
        print(f"Load DataMart thành công ({date_str})")

    except Exception as e:
        log_datamart("FAILED", str(e))
        print(f"Load DataMart FAILED: {e}")


if __name__ == "__main__":
    main()

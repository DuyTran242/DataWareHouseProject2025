import os
import sys
import shutil
import pandas as pd
from datetime import datetime
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
from utils.db_utils import get_connection
from utils.log_utils import log_datamart
from scripts.loader_summary import load_price_summary3, load_trend_analysis3, load_district_overview3, load_data_mart_summary3

from datetime import datetime  # import class datetime trực tiếp

from monitoring_script import finalize_etl
from utils.log_utils import update_process_log, write_error_log

AGGREGATE_DIR = "D:/DW_RealEstate_ETL/data/aggregate"
DATAMART_DIR = os.path.join(BASE_DIR, "data", "datamart")
ARCHIVE_DIR = os.path.join(BASE_DIR, "data", "archive")

os.makedirs(DATAMART_DIR, exist_ok=True)


# -----------------------------
# 1. Lấy ngày mới nhất từ 5 file aggregate
# -----------------------------
def extract_date_from_filename2(filename):
    """
    Trích phần ngày cuối cùng dạng YYYY-MM-DD từ tên file kiểu ..._YYYY-MM-DD.csv
    trả về datetime.date (hoặc None nếu không khớp)
    """
    try:
        date_str = filename.split("_")[-1].replace(".csv", "")
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None

import os
from datetime import datetime



# -----------------------------
# 1. Lấy ngày mới nhất từ 5 file aggregate
# -----------------------------
def extract_date_from_filename(filename):
    """
    Trích phần ngày cuối cùng dạng YYYY-MM-DD từ tên file kiểu ..._YYYY-MM-DD.csv
    trả về datetime.date (hoặc None nếu không khớp)
    """
    try:
        date_str = filename.split("_")[-1].replace(".csv", "")
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None


def get_latest_aggregate_files():
    """
    Trả về (latest_date_str, list_of_files_on_that_date)
    latest_date_str là 'YYYY-MM-DD' (string)
    """
    print("oooooo")
    if not os.path.exists(AGGREGATE_DIR):
        raise FileNotFoundError(f"Folder aggregate không tồn tại: {AGGREGATE_DIR}")

    files = [f for f in os.listdir(AGGREGATE_DIR) if f.endswith(".csv")]
    dated_files = [(f, extract_date_from_filename(f)) for f in files]
    #print(dated_files)
   # print(files)
    dated_files = [(f, d) for f, d in dated_files if d is not None]

    if not dated_files:
        raise ValueError("Không có file aggregate hợp lệ (pattern _YYYY-MM-DD.csv) trong data/aggregate!")

    # Lấy ngày mới nhất
    latest_date = max(dated_files, key=lambda x: x[1])[1]  # datetime.date
   # print(latest_date)
    latest_date_str = latest_date.strftime("%Y-%m-%d")
    #print(latest_date_str)

    # Lấy danh sách file của ngày đó
    latest_files = [f for f, d in dated_files if d == latest_date]
    #print(latest_files)
    return latest_date_str, latest_files




# -----------------------------
# 2. Load file CSV vào DataMart
# -----------------------------
def _ensure_file_exists(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing aggregate file: {path}")


def load_price_summary(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"avg_price_by_district_{date_str}.csv")
    _ensure_file_exists(path)
    df = pd.read_csv(path)

    cur = conn.cursor()
    # delete previous snapshot for this date
    cur.execute("DELETE FROM price_summary WHERE report_date = %s", (date_str,))
    conn.commit()

    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO price_summary(district, avg_price, median_price, count_listing, area_range, report_date)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            row.get("district"),
            int(row.get("avg_price")) if pd.notna(row.get("avg_price")) else None,
            int(row.get("median_price")) if pd.notna(row.get("median_price")) else None,
            int(row.get("count_listing")) if pd.notna(row.get("count_listing")) else None,
            row.get("area_range", None),
            date_str
        ))
    conn.commit()
    cur.close()


def load_trend_analysis(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"trend_analysis_{date_str}.csv")
    _ensure_file_exists(path)
    df = pd.read_csv(path)

    cur = conn.cursor()
    cur.execute("DELETE FROM trend_analysis")
    conn.commit()

    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO trend_analysis(district, month, year, avg_price, price_change_pct)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            row.get("district"),
            int(row.get("month")) if pd.notna(row.get("month")) else None,
            int(row.get("year")) if pd.notna(row.get("year")) else None,
            int(row.get("avg_price")) if pd.notna(row.get("avg_price")) else None,
            float(row.get("price_change_pct")) if pd.notna(row.get("price_change_pct")) else None
        ))
    conn.commit()
    cur.close()


def load_district_overview(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"district_overview_{date_str}.csv")
    _ensure_file_exists(path)
    df = pd.read_csv(path)

    cur = conn.cursor()
    cur.execute("DELETE FROM district_overview")
    conn.commit()

    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO district_overview(district, total_listings, avg_area, avg_price, avg_price_per_m2)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            row.get("district"),
            int(row.get("total_listings")) if pd.notna(row.get("total_listings")) else None,
            float(row.get("avg_area")) if pd.notna(row.get("avg_area")) else None,
            int(row.get("avg_price")) if pd.notna(row.get("avg_price")) else None,
            int(row.get("avg_price_per_m2")) if pd.notna(row.get("avg_price_per_m2")) else None
        ))
    conn.commit()
    cur.close()


def load_data_mart_summary(date_str, conn):
    path = os.path.join(AGGREGATE_DIR, f"data_mart_summary_{date_str}.csv")
    _ensure_file_exists(path)
    df = pd.read_csv(path)

    cur = conn.cursor()
    cur.execute("DELETE FROM data_mart_summary")
    conn.commit()

    for _, row in df.iterrows():
        cur.execute("""
            INSERT INTO data_mart_summary(city, price_band, cnt, updated_at)
            VALUES (%s, %s, %s, %s)
        """, (
            row.get("city"),
            row.get("price_band"),
            int(row.get("cnt")) if pd.notna(row.get("cnt")) else None,
            datetime.now()
        ))
    conn.commit()
    cur.close()


# -----------------------------
# 3. Backup Snapshot vào archive/
# -----------------------------
def backup_snapshot(date_str):
    snapshot_dir = os.path.join(ARCHIVE_DIR, date_str, "datamart")
    os.makedirs(snapshot_dir, exist_ok=True)

    for f in os.listdir(AGGREGATE_DIR):
        if date_str in f and f.endswith(".csv"):
            src = os.path.join(AGGREGATE_DIR, f)
            dst = os.path.join(snapshot_dir, f)
            shutil.copy2(src, dst)

def export_datamart_files(date_str):
    """
    Xuất 5 file aggregate sang thư mục data/datamart/
    """
    export_map = [
        f"avg_price_by_district_{date_str}.csv",
        f"trend_analysis_{date_str}.csv",
        f"district_overview_{date_str}.csv",
        f"data_mart_summary_{date_str}.csv",
        f"avg_price_all_{date_str}.csv"
    ]

    os.makedirs(DATAMART_DIR, exist_ok=True)

    for fname in export_map:
        src = os.path.join(AGGREGATE_DIR, fname)
        dst = os.path.join(DATAMART_DIR, fname)
        if os.path.exists(src):
            shutil.copy2(src, dst)  # copy nguyên file
        else:
            raise FileNotFoundError(f"Thiếu file aggregate để export: {src}")
        

import pandas as pd
from datetime import datetime
from utils.db_utils import get_connection
from utils.log_utils import log_datamart
from loader_summary import (
    load_price_summary3,
    load_trend_analysis3,
    load_district_overview3,
    load_data_mart_summary3
)
from scripts.aggregate_helper import export_datamart_files, backup_snapshot

def run_load_datamart(batch_id=None):
    print("eeeee")
    stats = {
        "batch_id": batch_id,
        "date": None,
        "status": "FAILED",
        "price_summary_rows": 0,
        "trend_analysis_rows": 0,
        "district_overview_rows": 0,
        "data_mart_summary_rows": 0,
        "error": None
    }
    print("xxxxxxx")

    try:
        print("qqqqqqqqq")
        # Lấy ngày và danh sách file mới nhất
        date_str, latest_files = get_latest_aggregate_files()
        print("xxxxxaaaa")
        stats["date"] = date_str
        date_obj = pd.to_datetime(date_str).date()

        # --- Load CSV thành DataFrame từ latest_files ---
        df_dict = {}  # lưu DataFrame theo loại
        for f in latest_files:
            path = os.path.join(AGGREGATE_DIR, f)
            print(f)
            df = pd.read_csv(path)

            if f.startswith("avg_price_by_district"):
                df_dict["price_summary"] = df
            elif f.startswith("trend_analysis"):
                df_dict["trend_analysis"] = df
            elif f.startswith("district_overview"):
                df_dict["district_overview"] = df
            elif f.startswith("data_mart_summary"):
                df_dict["data_mart_summary"] = df
            else:
                # nếu có file khác, có thể log hoặc bỏ qua
                log_datamart("INFO", f"Bỏ qua file không cần load: {f}")

        # --- Kết nối DB ---
        conn = get_connection("datamart_db")
        if conn is None:
            raise ConnectionError("Không lấy được connection tới datamart database")
        cursor = conn.cursor()

        # --- Load vào DB ---
        print("uuuuu")
        if "price_summary" in df_dict:
            stats["price_summary_rows"] = load_price_summary3(cursor, df_dict["price_summary"], date_obj)
            print("zzzzz1")
        if "trend_analysis" in df_dict:
            stats["trend_analysis_rows"] = load_trend_analysis3(cursor, df_dict["trend_analysis"])
            print("zzzzz2")
        if "district_overview" in df_dict:
            stats["district_overview_rows"] = load_district_overview3(cursor, df_dict["district_overview"])
            print("zzzzz3")
        if "data_mart_summary" in df_dict:
            stats["data_mart_summary_rows"] = load_data_mart_summary3(cursor, df_dict["data_mart_summary"], date_obj)
            print("zzzzz4")

        # Commit + close
        conn.commit()
        cursor.close()
        conn.close()

        # Export + backup
       # export_datamart_files(date_str)
        #backup_snapshot(date_str)
        print("eeeeellll")

        stats["status"] = "SUCCESS"
        log_datamart("SUCCESS", f"Load DataMart thành công cho ngày {date_str}")

    except Exception as e:
        stats["error"] = str(e)
        log_datamart("FAILED", str(e))

    return stats


        

def run_load_datamart3(batch_id=None):
    stats = {
        "batch_id": batch_id,
        "date": None,
        "status": "FAILED",
        "price_summary_rows": 0,
        "trend_analysis_rows": 0,
        "district_overview_rows": 0,
        "data_mart_summary_rows": 0,
        "error": None
    }

    try:
        date_str, latest_files = get_latest_aggregate_files()
        stats["date"] = date_str

        required_files = [
            f"avg_price_by_district_{date_str}.csv",
            f"trend_analysis_{date_str}.csv",
            f"district_overview_{date_str}.csv",
            f"data_mart_summary_{date_str}.csv",
            f"avg_price_all_{date_str}.csv"
        ]
        missing = [f for f in required_files if f not in latest_files]
        if missing:
            raise FileNotFoundError(f"Thiếu file aggregate cho ngày {date_str}: {missing}")

        # Open connection
        try:
            conn = get_connection("datamart_db")
        except TypeError:
            conn = get_connection()

        if conn is None:
            raise ConnectionError("Không lấy được connection tới datamart database")

        # === LOAD TABLES ===
        stats["price_summary_rows"] = load_price_summary3(date_str, conn)
        stats["trend_analysis_rows"] = load_trend_analysis3(date_str, conn)
        stats["district_overview_rows"] = load_district_overview3(date_str, conn)
        stats["data_mart_summary_rows"] = load_data_mart_summary3(date_str, conn)

        # Export + backup
        export_datamart_files(date_str)
        backup_snapshot(date_str)

        log_datamart("SUCCESS", f"Load DataMart thành công cho ngày {date_str}")
        conn.close()

        stats["status"] = "SUCCESS"
        return stats

    except Exception as e:
        stats["error"] = str(e)
        try:
            log_datamart("FAILED", str(e))
        except:
            pass

        return stats

# -----------------------------
# 4. MAIN
# -----------------------------
def run_load_datamart2():
    try:
        date_str, latest_files = get_latest_aggregate_files()

        # ensure required file set exists (you can adapt if you want partial loads)
        required_files = [
            f"avg_price_by_district_{date_str}.csv",
            f"trend_analysis_{date_str}.csv",
            f"district_overview_{date_str}.csv",
            f"data_mart_summary_{date_str}.csv",
            f"avg_price_all_{date_str}.csv"
        ]
        missing = [f for f in required_files if f not in latest_files]
        if missing:
            raise FileNotFoundError(f"Thiếu file aggregate cho ngày {date_str}: {missing}")

        # mở connection tới db datamart (key tuỳ implement của bạn)
        try:
            conn = get_connection("datamart_db")
        except TypeError:
            conn = get_connection()

        if conn is None:
            raise ConnectionError("Không lấy được connection tới datamart database (get_connection trả về None)")

        # load data vào datamart
        load_price_summary(date_str, conn)
        load_trend_analysis(date_str, conn)
        load_district_overview(date_str, conn)
        load_data_mart_summary(date_str, conn)

           # ⬇ NEW – ghi file vào thư mục datamart/
        export_datamart_files(date_str)

        # backup snapshot
        backup_snapshot(date_str)

        log_datamart("SUCCESS", f"Load DataMart thành công cho ngày {date_str}")
        conn.close()
        print(f"Load DataMart thành công ({date_str})")

    except Exception as e:
        # log_datamart log the error
        try:
            log_datamart("FAILED", str(e))
        except Exception:
            print("Log error failed:", e)
        print(f"Load DataMart FAILED: {e}")


if __name__ == "__main__":
   # Tạo process_code duy nhất cho batch
    process_code = "BATCH_" + datetime.now().strftime("%Y%m%d%H%M")

    try:
        # Chạy ETL
        stats = run_load_datamart(process_code)  # trả về tổng số record, thời gian,...
        print(stats)

        # Hoàn tất ETL (ví dụ ghi log thành công, finalize stats)
        finalize_etl(process_code, stats)

        # Cập nhật trạng thái process_log là SUccess
        update_process_log(process_code, "SU", f"ETL completed successfully, stats: {stats}")

    except Exception as e:
        # Ghi lỗi vào error_log
        write_error_log(process_code, f"MAIN_ETL: {str(e)}")

        # Cập nhật process_log là Error
        update_process_log(process_code, "ER", str(e))

    # date_str, latest_files = get_latest_aggregate_files()
    # print(date_str)
    # print(latest_files)


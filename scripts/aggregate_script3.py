import os
import sys
import pandas as pd
from datetime import datetime
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from utils.db_utils import get_connection, execute_query
from utils.file_utils import ensure_dir
from utils.log_utils import write_log


# ======================================================
# 1. PATH
# ======================================================
TRANSFORMED_DIR = os.path.join(BASE_DIR, "data", "transformed")
AGGREGATE_DIR = os.path.join(BASE_DIR, "data", "aggregate")
LOG_FILE = os.path.join(BASE_DIR, "logs", "datamart_log.csv")

ensure_dir(AGGREGATE_DIR)


# ======================================================
# 2. HÀM TÁCH DISTRICT
# ======================================================
def extract_district(address):
    if pd.isna(address):
        return None

    parts = [p.strip() for p in address.split(",")]
    for p in parts:
        if "Quận" in p or "Huyện" in p or "District" in p:
            return p
    return None


# ======================================================
# 3. LOAD transformed file mới nhất
# ======================================================
# def load_transformed_data():
#     files = [f for f in os.listdir(TRANSFORMED_DIR) if f.startswith("combined_listings")]
#     if not files:
#         raise FileNotFoundError("Không tìm thấy file transformed nào!")

#     latest_file = sorted(files)[-1]
#     df = pd.read_csv(os.path.join(TRANSFORMED_DIR, latest_file))

#     # thêm district nếu chưa có
#     if "district" not in df.columns:
#         df["district"] = df["address"].apply(extract_district)

#     return df, latest_file

def load_transformed_data():
    files = [
        f for f in os.listdir(TRANSFORMED_DIR) 
        if f.startswith("combined_listings") and f.endswith(".csv")
    ]

    if not files:
        raise FileNotFoundError("Không tìm thấy file transformed nào!")

    #  Tách ngày từ tên file
    def extract_date(fname):
        try:
            date_str = fname.replace("combined_listings_", "").replace(".csv", "")
            return datetime.strptime(date_str, "%Y-%m-%d")
        except:
            return None

    # Tạo danh sách (file, date)
    dated_files = [(f, extract_date(f)) for f in files]
    dated_files = [(f, d) for f, d in dated_files if d is not None]

    if not dated_files:
        raise ValueError("Không có file transformed nào có format ngày hợp lệ!")

    #  Chọn file có ngày mới nhất
    latest_file, latest_date = max(dated_files, key=lambda x: x[1])

    df = pd.read_csv(os.path.join(TRANSFORMED_DIR, latest_file))

    # thêm district nếu chưa có
    if "district" not in df.columns:
        df["district"] = df["address"].apply(extract_district)

    return df, latest_file



# ======================================================
# 4. AGGREGATE – price_summary
# ======================================================
def aggregate_price_summary(df):
    df_clean = df.dropna(subset=["district", "price_clean"])

    result = df_clean.groupby("district").agg(
        avg_price=("price_clean", "mean"),
        median_price=("price_clean", "median"),
        count_listing=("price_clean", "count")
    ).reset_index()

    result["area_range"] = "all"
    result["report_date"] = datetime.now().date()

    return result


# ======================================================
# 5. AGGREGATE – trend_analysis
# ======================================================
def aggregate_trend_analysis(df):
    df = df.copy()
    df["month"] = pd.to_datetime(df["fetched_at"]).dt.month
    df["year"] = pd.to_datetime(df["fetched_at"]).dt.year

    df_clean = df.dropna(subset=["district", "price_clean"])

    monthly = df_clean.groupby(["district", "year", "month"]).agg(
        avg_price=("price_clean", "mean")
    ).reset_index()

    monthly["price_change_pct"] = monthly.groupby("district")["avg_price"].pct_change() * 100

    return monthly


# ======================================================
# 6. AGGREGATE – district_overview
# ======================================================
def aggregate_district_overview(df):
    df_clean = df.dropna(subset=["district", "price_clean", "area_clean"])

    result = df_clean.groupby("district").agg(
        total_listings=("listing_id", "count"),
        avg_area=("area_clean", "mean"),
        avg_price=("price_clean", "mean")
    ).reset_index()

    result["avg_price_per_m2"] = result["avg_price"] / result["avg_area"]

    return result


# ======================================================
# 7. AGGREGATE – data_mart_summary
# ======================================================
def aggregate_data_mart_summary(df):
    df_clean = df.dropna(subset=["price_clean", "address"])

    def extract_city(addr):
        if pd.isna(addr):
            return None
        parts = [p.strip() for p in addr.split(",")]
        return parts[-1] if len(parts) > 1 else None

    df_clean["city"] = df_clean["address"].apply(extract_city)

    def price_band(p):
        if p < 1e9: return "<1 tỷ"
        if p < 3e9: return "1–3 tỷ"
        if p < 5e9: return "3–5 tỷ"
        if p < 10e9: return "5–10 tỷ"
        return ">10 tỷ"

    df_clean["price_band"] = df_clean["price_clean"].apply(price_band)

    result = df_clean.groupby(["city", "price_band"]).size().reset_index(name="cnt")
    result["updated_at"] = datetime.now()

    return result


# ======================================================
# 8. INSERT AGGREGATE RECORD INTO DB CONTROL
# ======================================================
# def insert_aggregate_record(name, file_path, source_file):
#     sql = """
#         INSERT INTO aggregate_table (name, file_path, config, last_run)
#         VALUES (%s, %s, %s, NOW())
#     """
#     config_json = {"source": source_file}

#     execute_query(sql, (name, file_path, str(config_json)))
# ======================================================
# 8. INSERT AGGREGATE RECORD INTO DB CONTROL
# ======================================================
def insert_aggregate_record(name, file_path, source_file):
    """
    Ghi 1 dòng metadata vào bảng aggregate_table trong DB control.
    Sử dụng get_connection(...) để lấy connection, thực hiện insert, commit và đóng connection.
    """
    sql = """
        INSERT INTO aggregate_table (name, file_path, config, last_run)
        VALUES (%s, %s, %s, NOW())
    """
    config_json = json.dumps({"source": source_file}, ensure_ascii=False)

    # *** Điều quan trọng: dùng get_connection để lấy connection object ***
    # Tham số chuỗi cho get_connection tuỳ vào implement của bạn (ví dụ: "controller_db" hoặc "control").
    # Nếu get_connection của bạn không cần tham số, gọi get_connection() thay vì get_connection("controller_db").
    try:
        # nếu get_connection in your utils expects a key name like "controller_db", thay đổi tham số tương ứng
        conn = get_connection("controller_db")
    except TypeError:
        # fallback: nếu get_connection không nhận tham số
        conn = get_connection()

    if conn is None:
        # nếu vẫn không có connection thì log và trả về
        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "insert_aggregate_record",
            "status": "FAILED",
            "error": "get_connection(...) trả về None"
        })
        return

    try:
        cursor = conn.cursor()
        cursor.execute(sql, (name, file_path, config_json))
        conn.commit()
        cursor.close()
    except Exception as e:
        # log lỗi chi tiết
        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "insert_aggregate_record",
            "status": "FAILED",
            "error": str(e),
            "name": name,
            "file_path": file_path
        })
    finally:
        try:
            conn.close()
        except Exception:
            pass


# ======================================================
# 9. SAVE CSV
# ======================================================
def save_file(df, filename):
    path = os.path.join(AGGREGATE_DIR, filename)
    df.to_csv(path, index=False)
    return path


# ======================================================
# 10. MAIN PROCESS
# ======================================================
def run_aggregate():
    try:
        df, source_file = load_transformed_data()
        today = datetime.now().strftime("%Y-%m-%d")

        # ========== TẠO 5 FILE AGGREGATE ==========

        # 1) avg_price_all
        avg_price_all = pd.DataFrame([{
            "metric": "avg_price_all",
            "value": df["price_clean"].dropna().mean()
        }])
        f1 = save_file(avg_price_all, f"avg_price_all_{today}.csv")
        insert_aggregate_record("avg_price_all", f1, source_file)

        # 2) price_summary
        f2 = save_file(aggregate_price_summary(df), f"avg_price_by_district_{today}.csv")
        insert_aggregate_record("avg_price_by_district", f2, source_file)

        # 3) district overview
        f3 = save_file(aggregate_district_overview(df), f"district_overview_{today}.csv")
        insert_aggregate_record("district_overview", f3, source_file)

        # 4) trend analysis
        f4 = save_file(aggregate_trend_analysis(df), f"trend_analysis_{today}.csv")
        insert_aggregate_record("trend_analysis", f4, source_file)

        # 5) data mart summary
        f5 = save_file(aggregate_data_mart_summary(df), f"data_mart_summary_{today}.csv")
        insert_aggregate_record("data_mart_summary", f5, source_file)

        # LOGGING
        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "aggregate",
            "status": "SUCCESS",
            "source": source_file,
            "files": [f1, f2, f3, f4, f5]
        })

        print("✔ Aggregate HOÀN TẤT – ĐÃ SINH ĐỦ 5 FILE")

    except Exception as e:
        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "aggregate",
            "status": "FAILED",
            "error": str(e)
        })
        print(" Aggregate FAILED:", e)


# ======================================================
# 11. RUN
# ======================================================
if __name__ == "__main__":
    run_aggregate()

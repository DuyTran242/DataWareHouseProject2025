import os
import sys
import pandas as pd
from datetime import datetime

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
def load_transformed_data():
    files = [f for f in os.listdir(TRANSFORMED_DIR) if f.startswith("combined_listings")]
    if not files:
        raise FileNotFoundError("Không tìm thấy file transformed nào!")

    latest_file = sorted(files)[-1]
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
# 8. SAVE CSV
# ======================================================
def save_file(df, filename):
    path = os.path.join(AGGREGATE_DIR, filename)
    df.to_csv(path, index=False)
    return path


# ======================================================
# 9. MAIN PROCESS
# ======================================================
def run_aggregate():
    try:
        df, source_file = load_transformed_data()

        price_summary = aggregate_price_summary(df)
        trend_analysis = aggregate_trend_analysis(df)
        district_overview = aggregate_district_overview(df)
        dm_summary = aggregate_data_mart_summary(df)

        today = datetime.now().strftime("%Y-%m-%d")

        files_out = {
            "avg_price_by_district.csv": price_summary,
            "trend_analysis.csv": trend_analysis,
            "district_overview.csv": district_overview,
            "data_mart_summary.csv": dm_summary
        }

        for fname, data in files_out.items():
            save_file(data, fname)

        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "aggregate",
            "status": "SUCCESS",
            "source": source_file,
            "files": list(files_out.keys())
        })

        print("✔ Aggregate HOÀN TẤT – ĐÃ SINH ĐỦ FILE")

    except Exception as e:
        write_log(LOG_FILE, {
            "timestamp": datetime.now().isoformat(),
            "task": "aggregate",
            "status": "FAILED",
            "error": str(e)
        })
        print(" Aggregate FAILED:", e)


# ======================================================
# 10. RUN
# ======================================================
if __name__ == "__main__":
    run_aggregate()

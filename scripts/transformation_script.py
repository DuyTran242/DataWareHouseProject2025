# scripts/transformation_script.py
import os
import pandas as pd
import shutil
from datetime import datetime
from ydata_profiling import ProfileReport

# ==============================
# 1. Paths & Utils
# ==============================
RAW_STAGING_PATH = "data/staging"
TRANSFORMED_PATH = "data/transformed"
ARCHIVE_PATH = "data/archive"
REPORT_PATH = "reports"
LOG_PATH = "logs"

os.makedirs(TRANSFORMED_PATH, exist_ok=True)
os.makedirs(REPORT_PATH, exist_ok=True)
os.makedirs(LOG_PATH, exist_ok=True)

TRANSFORM_LOG = os.path.join(LOG_PATH, "transform_log.csv")
ETL_SUMMARY_LOG = os.path.join(LOG_PATH, "etl_summary.log")


def log_transform(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(TRANSFORM_LOG, "a", encoding="utf-8") as f:
        f.write(f"{timestamp},{message}\n")


def log_summary(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(ETL_SUMMARY_LOG, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} - {message}\n")


# ==============================
# 2. Load staging CSV
# ==============================
def load_staging_csv():
    files = []
    for file in os.listdir(RAW_STAGING_PATH):
        if file.endswith("_clean.csv"):
            files.append(os.path.join(RAW_STAGING_PATH, file))
    if not files:
        raise Exception("No staging CSV files found!")
    df_list = [pd.read_csv(f) for f in files]
    df = pd.concat(df_list, ignore_index=True)
    print(f"Loaded {len(df)} records from {len(files)} file(s)")
    log_transform(f"Loaded {len(df)} records from {len(files)} file(s)")
    return df, files


# ==============================
# 3. Transform & Clean
# ==============================
def clean_transform(df):
    initial_count = len(df)
    # Loại bỏ null id, trim, lower case các text columns
    text_cols = ["listing_id", "title", "address", "link", "source"]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Loại bỏ bản ghi thiếu listing_id hoặc title
    df = df.dropna(subset=["listing_id", "title"])
    
    # Chuẩn hóa giá & diện tích
    df["price_clean"] = df["price_raw"].replace('[^0-9]', '', regex=True).astype(float, errors='ignore')
    df["area_clean"] = df["area_raw"].replace('[^0-9\.]', '', regex=True).astype(float, errors='ignore')

    # Loại bỏ duplicate
    df = df.drop_duplicates(subset=["listing_id"])

    final_count = len(df)
    print(f"[TRANSFORM] {final_count} records after cleaning & transformation")
    log_transform(f"Transformed {final_count} records (before: {initial_count})")
    return df


# ==============================
# 4. Save transformed CSV
# ==============================
def save_transformed(df):
    today = datetime.now().strftime("%Y-%m-%d")
    os.makedirs(TRANSFORMED_PATH, exist_ok=True)
    transformed_file = os.path.join(
        TRANSFORMED_PATH, f"combined_listings_{today}.csv"
    )
    df.to_csv(transformed_file, index=False, encoding="utf-8-sig")
    print(f"[TRANSFORMED] CSV saved: {transformed_file}")
    log_transform(f"Saved transformed CSV: {transformed_file}")
    return transformed_file


# ==============================
# 5. Archive clean files
# ==============================
def archive_clean_files(files):
    today = datetime.now().strftime("%Y-%m-%d")
    archive_dir = os.path.join(ARCHIVE_PATH, today)
    os.makedirs(archive_dir, exist_ok=True)
    for f in files:
        shutil.copy(f, archive_dir)
        print(f"  ↪ Archived {os.path.basename(f)} to {archive_dir}")
        log_transform(f"Archived {os.path.basename(f)} to {archive_dir}")


# ==============================
# 6. Profiling report
# ==============================
from ydata_profiling import ProfileReport
import os
from datetime import datetime

def generate_profiling_report(df, report_dir="data/reports"):
    """
    Generate ydata-profiling report with safe settings 
    (No WordCloud config — compatible with new profiling versions)
    """
    os.makedirs(report_dir, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    report_file = os.path.join(report_dir, f"profile_report_{today}.html")

    if df.empty:
        print(" DataFrame is empty. Skipping profiling.")
        return None

    try:
        profile = ProfileReport(
            df,
            title="Data Profiling Report",
            minimal=True,         # tránh lỗi wordcloud / correlation lớn
            explorative=False,    # nhẹ hơn, tránh lỗi hình ảnh
            pool_size=1           # tránh lỗi đa luồng
        )

        #  KHÔNG cấu hình wordcloud — bản mới không hỗ trợ
        # profile.config.html.use_wordcloud = False  #  LOẠI BỎ
        # profile.config.variables.wordcloud = False #  LOẠI BỎ

        profile.to_file(report_file)
        print(f"[REPORT] Profiling report generated → {report_file}")
        return report_file

    except Exception as e:
        print(f" Profiling report generation failed: {e}")
        return None


# ==============================
# 7. Main Run
# ==============================
def run_transformation():
    print("========== TRANSFORMATION START ==========")
    try:
        df, staging_files = load_staging_csv()
        df_transformed = clean_transform(df)
        transformed_file = save_transformed(df_transformed)
        archive_clean_files(staging_files)
        generate_profiling_report(df_transformed)
        log_summary(f"Transformation completed: {len(df_transformed)} records")
        print("========== TRANSFORMATION DONE ==========")
    except Exception as e:
        print(" ERROR:", e)
        log_summary(f"Transformation FAILED: {e}")


# ==============================
# RUN
# ==============================
if __name__ == "__main__":
    run_transformation()

import os
import sys
import pandas as pd
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from utils.db_utils import get_connection, execute_query
from utils.file_utils import ensure_dir
from utils.log_utils import write_log


# ============================
# 1. THƯ MỤC
# ============================
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
TRANSFORMED_DIR = os.path.join(BASE_DIR, "data", "transformed")
AGGREGATE_DIR = os.path.join(BASE_DIR, "data", "aggregate")
LOG_FILE = os.path.join(BASE_DIR, "logs", "datamart_log.csv")

ensure_dir(AGGREGATE_DIR)


# ============================
# 2. LOAD FILE TRANSFORMED
# ============================
def load_transformed_data():
    files = [f for f in os.listdir(TRANSFORMED_DIR) if f.startswith("combined_listings")]
    if not files:
        raise FileNotFoundError("Không tìm thấy file transformed nào!")

    latest_file = sorted(files)[-1]
    file_path = os.path.join(TRANSFORMED_DIR, latest_file)

    df = pd.read_csv(file_path)
    return df, latest_file


# ============================
# 3. AGGREGATE: GIÁ TB TOÀN BỘ
# ============================
def aggregate_avg_price(df):
    """
    Tính giá trung bình toàn bộ listings.
    """
    df_clean = df.dropna(subset=["price_clean"])
    
    avg_price = df_clean["price_clean"].mean()

    result = pd.DataFrame([{
        "metric": "avg_price_all",
        "value": avg_price
    }])

    return result


# ============================
# 4. LƯU FILE AGGREGATE
# ============================
def save_aggregate_file(df, filename):
    output_path = os.path.join(AGGREGATE_DIR, filename)
    df.to_csv(output_path, index=False)
    return output_path


# ============================
# 5. GHI METADATA VÀO DB.control
# ============================
def insert_aggregate_metadata(name, file_path, config_json):
    conn = get_connection("controller_db")
    cursor = conn.cursor()

    sql = """
        INSERT INTO aggregate_table (name, file_path, config, last_run)
        VALUES (%s, %s, %s, %s)
    """

    cursor.execute(sql, (name, file_path, config_json, datetime.now()))

    conn.commit()
    cursor.close()
    conn.close()


# ============================
# 6. CHẠY AGGREGATE
# ============================
def run_aggregate():
    try:
        df, transformed_filename = load_transformed_data()

        # Aggregate
        df_avg = aggregate_avg_price(df)

        today = datetime.now().strftime("%Y-%m-%d")
        output_name = f"avg_price_all_{today}.csv"

        # Save file
        output_path = save_aggregate_file(df_avg, output_name)

        # Insert metadata
        insert_aggregate_metadata(
            name="avg_price_all",
            file_path=output_path,
            config_json=f'{{"source":"{transformed_filename}"}}'
        )

        # Log
        write_log(LOG_FILE, {
            "timestamp": datetime.now(),
            "task": "aggregate",
            "file": output_name,
            "status": "SUCCESS"
        })

        print(" Aggregate OK →", output_name)

    except Exception as e:
        write_log(LOG_FILE, {
            "timestamp": datetime.now(),
            "task": "aggregate",
            "error": str(e),
            "status": "FAILED"
        })
        print(" Aggregate FAILED:", e)


# ============================
# 7. CHẠY TRỰC TIẾP
# ============================
if __name__ == "__main__":
    run_aggregate()

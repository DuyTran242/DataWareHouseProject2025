# scripts/aggregate_helper.py
import os
import shutil
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AGGREGATE_DIR = os.path.join(BASE_DIR, "aggregate")
DATAMART_EXPORT_DIR = os.path.join(BASE_DIR, "datamart_exports")
SNAPSHOT_DIR = os.path.join(BASE_DIR, "snapshot")

os.makedirs(DATAMART_EXPORT_DIR, exist_ok=True)
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

def get_latest_aggregate_files():
    """
    Lấy ngày mới nhất trong folder aggregate và danh sách file của ngày đó.
    Trả về: date_str (YYYY-MM-DD), list_files (tên file)
    """
    all_files = os.listdir(AGGREGATE_DIR)
    # Lọc file CSV theo pattern *_YYYY-MM-DD.csv
    csv_files = [f for f in all_files if f.endswith(".csv") and "_" in f]
    if not csv_files:
        raise FileNotFoundError("Không tìm thấy file aggregate nào trong folder 'aggregate/'")

    # Lấy ngày mới nhất
    dates = []
    for f in csv_files:
        try:
            date_part = f.split("_")[-1].replace(".csv","")
            datetime.strptime(date_part, "%Y-%m-%d")
            dates.append(date_part)
        except:
            continue

    if not dates:
        raise FileNotFoundError("Không tìm thấy file aggregate hợp lệ theo định dạng *_YYYY-MM-DD.csv")

    latest_date = max(dates)
    latest_files = [f for f in csv_files if latest_date in f]

    return latest_date, latest_files


def export_datamart_files(date_str):
    """
    Xuất dữ liệu DataMart ra folder datamart_exports theo ngày.
    """
    export_dir = os.path.join(DATAMART_EXPORT_DIR, date_str)
    os.makedirs(export_dir, exist_ok=True)

    # Copy tất cả file aggregate của ngày date_str vào export_dir
    for f in os.listdir(AGGREGATE_DIR):
        if date_str in f and f.endswith(".csv"):
            shutil.copy2(os.path.join(AGGREGATE_DIR, f), os.path.join(export_dir, f))


def backup_snapshot(date_str):
    """
    Backup toàn bộ file aggregate sang folder snapshot/YYYY-MM-DD/
    """
    backup_dir = os.path.join(SNAPSHOT_DIR, date_str)
    os.makedirs(backup_dir, exist_ok=True)

    for f in os.listdir(AGGREGATE_DIR):
        if date_str in f and f.endswith(".csv"):
            shutil.copy2(os.path.join(AGGREGATE_DIR, f), os.path.join(backup_dir, f))

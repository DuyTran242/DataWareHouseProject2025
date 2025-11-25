import os
import json
import uuid
from datetime import datetime

# ============================================================
#  Hàm 1: Đọc file config (config.json)
# ============================================================
def load_config(config_path="config/config.json"):
    """
    Đọc file cấu hình JSON của ETL project.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return config


# ============================================================
#  Hàm 2: Sinh job_id và batch_id duy nhất
# ============================================================
def generate_ids():
    """
    Sinh job_id và batch_id duy nhất dùng UUID.
    """
    job_id = f"JOB_{uuid.uuid4().hex[:8].upper()}"
    batch_id = f"BATCH_{uuid.uuid4().hex[:8].upper()}"
    return job_id, batch_id


# ============================================================
#  Hàm 3: Ghi log khởi tạo job
# ============================================================
def log_job_start(job_id, batch_id, log_file="logs/etl_log.txt"):
    """
    Ghi thông tin khởi tạo job vào file log.
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        log_line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]  ETL Job Started | job_id={job_id} | batch_id={batch_id}\n"
        f.write(log_line)
    print(log_line.strip())


# ============================================================
#  Hàm chính: Bắt đầu tiến trình ETL
# ============================================================
def start_etl():
    """
    Bước 1️: Khởi tạo tiến trình ETL
    - Đọc config
    - Sinh job_id, batch_id
    - Ghi log
    """
    print(" Starting ETL Job...")
    config = load_config()
    job_id, batch_id = generate_ids()
    log_job_start(job_id, batch_id)

    # 🔹 Trả về để các bước ETL tiếp theo (Extract, Transform, Load) sử dụng
    return {
        "config": config,
        "job_id": job_id,
        "batch_id": batch_id,
        "start_time": datetime.now()
    }


# ============================================================
#  Entry point (khi chạy trực tiếp file này)
# ============================================================
if __name__ == "__main__":
    etl_context = start_etl()

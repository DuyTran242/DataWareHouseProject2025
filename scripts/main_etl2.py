# scripts/main_etl.py
import os
import sys
from datetime import datetime  # import class datetime trực tiếp
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from scripts.load_datamart_script2 import run_load_datamart
from scripts.monitoring_script import finalize_etl
from utils.log_utils import update_process_log, write_error_log

# Tạo process_code duy nhất cho batch
process_code = "BATCH_" + datetime.now().strftime("%Y%m%d%H%M")

try:
    # Chạy ETL
    stats = run_load_datamart(process_code)  # trả về tổng số record, thời gian,...

    # Hoàn tất ETL (ví dụ ghi log thành công, finalize stats)
    finalize_etl(process_code, stats)

    # Cập nhật trạng thái process_log là SUccess
    update_process_log(process_code, "SU", f"ETL completed successfully, stats: {stats}")

except Exception as e:
    # Ghi lỗi vào error_log
    write_error_log(process_code, f"MAIN_ETL: {str(e)}")

    # Cập nhật process_log là Error
    update_process_log(process_code, "ER", str(e))

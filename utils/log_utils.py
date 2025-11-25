import sys
import os
from datetime import datetime
import pandas as pd
from utils.db_utils import get_connection

def update_process_log(process_code, status, message=""):
    """
    Cập nhật trạng thái process trong bảng process_log.
    
    Args:
        process_code (str): mã/tên job (VD: "ETL_REAL_ESTATE_DAILY")
        status (str): 'PS', 'SU', 'ER'
        message (str): ghi chú nếu cần
    """
    try:
        conn = get_connection("controller_db")
        cursor = conn.cursor()

        query = """
            UPDATE process_log
            SET status = %s,
                end_time = %s,
                message = %s
            WHERE process_code = %s
        """
        cursor.execute(query, (status, datetime.now(), message, process_code))
        conn.commit()
    except Exception as e:
        print(f"[ERROR] update_process_log: {e}")
    finally:
        cursor.close()
        conn.close()


def write_error_log(job_id, error_message):
    """
    Ghi lỗi vào bảng error_log.
    
    Args:
        job_id (str): tên hoặc mã job gây lỗi
        error_message (str): chi tiết lỗi
    """
    try:
        conn = get_connection("controller_db")
        cursor = conn.cursor()

        query = """
            INSERT INTO error_log(job_id, error_message)
            VALUES (%s, %s)
        """
        cursor.execute(query, (job_id, error_message))
        conn.commit()
    except Exception as e:
        print(f"[ERROR] write_error_log: {e}")
    finally:
        cursor.close()
        conn.close()


import os
from datetime import datetime

# Thư mục lưu log

LOG_DIR = "d:/DW_RealEstate_ETL/logs"

def log_datamart(status, message):
    """
    Ghi log quá trình Load DataMart.

    Args:
        status (str): "SUCCESS" hoặc "FAILED"
        message (str): Nội dung log
    """
    # Tên file log theo ngày
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = os.path.join(LOG_DIR, f"datamart_{today}.log")

    # Thời gian hiện tại
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Nội dung log
    log_line = f"[{timestamp}] [{status}] {message}\n"

    # Ghi vào file log
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_line)

    # In ra console
    print(log_line.strip())

import mysql.connector
from datetime import datetime

def check_and_start_process(db_config, process_code):
    """
     Kiểm tra trạng thái job trong bảng process_log.
    Nếu có job đang chạy (status='PS') → báo lỗi và dừng.
    Nếu không → ghi log bắt đầu process (status='PS').
    """
    conn = None
    cursor = None

    try:
        # 1️ Kết nối tới database control
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()

        # 2️ Kiểm tra xem có job nào đang chạy không
        cursor.execute("""
            SELECT process_code, start_time FROM process_log
            WHERE status = 'PS' ORDER BY start_time DESC LIMIT 1;
        """)
        running_job = cursor.fetchone()

        if running_job:
            print(f" Process đang chạy: {running_job[0]} (bắt đầu lúc {running_job[1]})")
            return False

        # 3️ Ghi log bắt đầu process mới
        start_time = datetime.now()
        cursor.execute("""
            INSERT INTO process_log (process_code, status, start_time)
            VALUES (%s, 'PS', %s);
        """, (process_code, start_time))
        conn.commit()

        print(f" Bắt đầu process: {process_code} lúc {start_time}")
        return True

    except mysql.connector.Error as e:
        print(" Lỗi MySQL:", e)
        return False

    finally:
        if cursor: cursor.close()
        if conn: conn.close()


from config_loader import load_config

if __name__ == "__main__":
    config = load_config("config/config.json")
    db_config = {
        "host": "localhost",
        "user": "root",
        "password": "",
        "database": "control"
    }

    process_code = "ETL_REAL_ESTATE_DAILY"

    # 🔹 Bước 1: kiểm tra & ghi log bắt đầu process
    if not check_and_start_process(db_config, process_code):
        exit(" Dừng ETL vì process khác đang chạy")

    # 🔹 Bước 2: Tiếp tục pipeline ETL...
    print(" Tiến hành Extract → Transform → Load...")

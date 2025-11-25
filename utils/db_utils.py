import mysql.connector
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config", "db_connection.json")


# =============================
# Load cấu hình DB từ JSON
# =============================
def load_db_config(db_key):
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    if db_key not in data:
        raise ValueError(f"Không tìm thấy cấu hình DB: {db_key}")

    return data[db_key]


# =============================
# Kết nối MySQL
# db_key: controller / staging / warehouse / data_mart
# =============================
def get_connection(db_key):
    cfg = load_db_config(db_key)

    conn = mysql.connector.connect(
        host=cfg["host"],
        user=cfg["user"],
        password=cfg["password"],
        database=cfg["database"],
        port=cfg.get("port", 3306)
    )
    return conn


# =============================
# Thực thi câu lệnh INSERT/UPDATE/DELETE
# =============================
def execute_query(conn, sql, params=None):
    cursor = conn.cursor()
    cursor.execute(sql, params)
    conn.commit()
    cursor.close()

"""
config_loader.py
-----------------------------------------
 Chức năng:
- Đọc file cấu hình (config.json)
- Validate các phần chính: project_info, source, paths, extract, validate, transform, load, aggregate, datamart, monitoring, report
- Nếu lỗi: in "Không load được config: <lý do>" và dừng ETL

 Sử dụng:
    from config.config_loader import load_and_validate_config
    config = load_and_validate_config("config/config.json")
"""

import os
import json
import sys
from datetime import datetime

# ============================================
# 1️ Hàm chính: Load & Validate config
# ============================================



# ============================================================
def load_config(config_path="config/config.json"):
    """
    Đọc file cấu hình JSON của ETL project.
    """
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return config

def load_and_validate_config(config_path: str = "config/config.json") -> dict:
    """
    Đọc file config.json và kiểm tra các trường bắt buộc.
    Nếu lỗi -> in "Không load được config" và sys.exit(1)
    """
    # --- Kiểm tra file tồn tại ---
    if not os.path.exists(config_path):
        print(f" Không load được config: File không tồn tại ({config_path})")
        sys.exit(1)

    try:
        # --- Đọc file JSON ---
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

        # --- Validate tổng thể ---
        validate_main_structure(config)

        # --- Validate chi tiết từng phần ---
        validate_project_info(config["project_info"])
        validate_source(config["source"])
        validate_paths(config["paths"])
        validate_extract(config["extract"])
        validate_validate(config["validate"])
        validate_transform(config["transform"])
        validate_load(config["load"])
        validate_monitoring(config["monitoring"])

        print(" Load config thành công!")
        return config

    except Exception as e:
        print(f" Không load được config: {e}")
        sys.exit(1)

# ============================================
# 2️ Validate tổng thể cấu trúc
# ============================================

def validate_main_structure(cfg: dict):
    required_sections = [
        "project_info", "source", "paths", "extract",
        "validate", "transform", "load",
        "aggregate", "datamart", "monitoring", "report"
    ]
    for section in required_sections:
        if section not in cfg:
            raise ValueError(f"Thiếu phần cấu hình: '{section}'")

# ============================================
# 3️ Validate từng phần
# ============================================

def validate_project_info(project_info: dict):
    keys = ["project_name", "version", "author", "description"]
    for k in keys:
        if k not in project_info or not project_info[k]:
            raise ValueError(f"Thiếu thông tin project_info: {k}")

def validate_source(source: dict):
    required = ["type", "websites", "retry_attempts", "timeout_seconds"]
    for k in required:
        if k not in source:
            raise ValueError(f"Thiếu thông tin source: {k}")
    if not isinstance(source["websites"], list) or len(source["websites"]) == 0:
        raise ValueError("Phần source.websites phải là list và không được rỗng")
    if not isinstance(source["retry_attempts"], int) or source["retry_attempts"] < 0:
        raise ValueError("retry_attempts phải là số nguyên >= 0")

def validate_paths(paths: dict):
    """
    Kiểm tra các thư mục trong paths, tạo nếu chưa tồn tại.
    """
    for key, folder in paths.items():
        if not folder or not isinstance(folder, str):
            raise ValueError(f"Đường dẫn paths.{key} không hợp lệ")
        os.makedirs(folder, exist_ok=True)  # đảm bảo có thể ghi file log, data,...

def validate_extract(extract: dict):
    if "enabled" not in extract or not isinstance(extract["enabled"], bool):
        raise ValueError("extract.enabled phải là True/False")
    if "schedule" not in extract:
        raise ValueError("Thiếu extract.schedule")
    if "run_time" in extract:
        try:
            datetime.strptime(extract["run_time"], "%H:%M")
        except:
            raise ValueError("extract.run_time phải có định dạng HH:MM (ví dụ 03:00)")

def validate_validate(validate_cfg: dict):
    if "schema_file" in validate_cfg:
        if not os.path.exists(validate_cfg["schema_file"]):
            print(f" Cảnh báo: File schema không tồn tại ({validate_cfg['schema_file']})")

def validate_transform(transform: dict):
    if "enabled" not in transform or not isinstance(transform["enabled"], bool):
        raise ValueError("transform.enabled phải là True/False")

def validate_load(load_cfg: dict):
    required = ["enabled", "batch_size", "staging_table", "warehouse_schema"]
    for k in required:
        if k not in load_cfg:
            raise ValueError(f"Thiếu cấu hình load: {k}")
    if not isinstance(load_cfg["batch_size"], int) or load_cfg["batch_size"] <= 0:
        raise ValueError("load.batch_size phải là số nguyên dương")

def validate_monitoring(monitoring: dict):
    if "log_file" in monitoring:
        log_dir = os.path.dirname(monitoring["log_file"])
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
    if "email_alerts" in monitoring and monitoring["email_alerts"]:
        if "alert_recipients" not in monitoring or not monitoring["alert_recipients"]:
            raise ValueError("Nếu bật email_alerts thì phải có alert_recipients")

# ============================================
# 4️ Test thử trực tiếp
# ============================================
# if __name__ == "__main__":
#     config = load_and_validate_config("config/config.json")

#     # Ẩn email và user-agent khi in ra console
#     config["source"]["user_agent"] = "***hidden***"
#     config["monitoring"]["alert_recipients"] = ["***hidden***"]

#     print("\n===== CONFIG SUMMARY =====")
#     print(json.dumps(config, indent=2, ensure_ascii=False))


import os
import shutil
import pandas as pd
from datetime import datetime


# =============================
# Tạo thư mục nếu chưa tồn tại
# =============================
def ensure_dir(path):
    if not os.path.exists(path):
        os.makedirs(path)


# =============================
# Sao lưu file cũ vào thư mục archive
# =============================
def backup_file(src_path, archive_dir):
    """
    Copy file sang thư mục archive/YYYY-MM-DD/
    """
    ensure_dir(archive_dir)

    date_folder = datetime.now().strftime("%Y-%m-%d")
    target_dir = os.path.join(archive_dir, date_folder)
    ensure_dir(target_dir)

    filename = os.path.basename(src_path)
    shutil.copy(src_path, os.path.join(target_dir, filename))

    return os.path.join(target_dir, filename)


# utils/file_utils.py
import os
import shutil
import hashlib


def ensure_dir2(path):
    """
    Tạo thư mục nếu chưa tồn tại.
    """
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def file_checksum2(file_path, method="md5"):
    """
    Tính checksum của file (md5 hoặc sha256)
    """

    if method == "md5":
        hash_func = hashlib.md5()
    elif method == "sha256":
        hash_func = hashlib.sha256()
    else:
        raise ValueError("Method phải là md5 hoặc sha256")

    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_func.update(chunk)

    return hash_func.hexdigest()


def backup_file2(source_path, dest_dir):
    """
    Sao lưu file vào thư mục dest_dir.
    """
    ensure_dir(dest_dir)
    file_name = os.path.basename(source_path)
    dest_path = os.path.join(dest_dir, file_name)
    shutil.copy2(source_path, dest_path)
    return dest_path

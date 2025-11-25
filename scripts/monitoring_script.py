# # scripts/monitoring_script.py
# import os
# import pandas as pd
# import datetime
# import sys
# BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# sys.path.append(BASE_DIR)
# from utils.log_utils import update_process_log, write_error_log
# from utils.email_utils import send_email_to_admin
# from utils.file_utils import ensure_dir2
# from datetime import datetime, date


# def generate_etl_report(batch_id, stats):
#     """
#     stats gồm:
#     {
#         "total_records": 12000,
#         "success_records": 11850,
#         "error_records": 150,
#         "duration": "32s",
#         "status": "SUCCESS"
#     }
#     """

#     date_str = datetime.date.today().isoformat()
#     report_path = f"reports/etl_report_{date_str}.html"

#     html = f"""
#     <html>
#     <head><title>ETL Report - {date_str}</title></head>
#     <body>
#         <h2>ETL Report - Batch {batch_id}</h2>
#         <p><b>Ngày chạy:</b> {date_str}</p>
#         <p><b>Tổng record:</b> {stats['total_records']}</p>
#         <p><b>Thành công:</b> {stats['success_records']}</p>
#         <p><b>Lỗi:</b> {stats['error_records']} ({round(stats['error_records']/stats['total_records']*100,2)}%)</p>
#         <p><b>Thời gian chạy:</b> {stats['duration']}</p>
#         <p><b>Trạng thái:</b> {stats['status']}</p>
#     </body>
#     </html>
#     """

#     ensure_dir2("reports")
#     with open(report_path, "w", encoding="utf-8") as f:
#         f.write(html)

#     return report_path


# def finalize_etl(batch_id, stats):
#     """
#     Hàm được gọi ở cuối ETL (sau khi load Data Mart thật sự thành công)
#     """
#     try:
#         # 1) Cập nhật log
#         update_process_log(batch_id, stats["status"], "ETL completed")
#         print("bobobobo")
#         print("222222222")

#         # 2) Sinh báo cáo
#         report_file = generate_etl_report(batch_id, stats)
#         print("bibibibi")

#         # 3) Gửi email cho Admin
#         subject = f"[ETL Report] Batch {batch_id} - {stats['status']}"
#         message = f"""
#         Batch {batch_id} đã hoàn tất.

#         • Tổng record: {stats['total_records']}
#         • Thành công: {stats['success_records']}
#         • Lỗi: {stats['error_records']}
#         • Thời gian: {stats['duration']}
#         • Báo cáo: {report_file}
#         """

#         send_email_to_admin(subject, message)
#         print("alaloaoaoa")

#         print("✔ ETL Finalization Completed")

#     except Exception as e:
#         write_error_log(batch_id, "FINALIZE", str(e))
#         update_process_log(batch_id, "FAIL", f"Finalization Error: {e}")
#         raise e



# if __name__ == "__main__":
#     process_code = "BATCH_" + datetime.now().strftime("%Y%m%d%H%M")
#     e = {'batch_id': 'BATCH_202511240105', 'date': '2025-11-17', 'status': 'FAILED', 'price_summary_rows': 8, 'trend_analysis_rows': 8, 'district_overview_rows': 8, 'data_mart_summary_rows': 5, 'error': None}
#     report_file = generate_etl_report(process_code, e)
#     print(report_file)


# scripts/monitoring_script.py
import os
import pandas as pd
import datetime
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from utils.log_utils import update_process_log, write_error_log
from utils.email_utils import send_email_to_admin
from utils.file_utils import ensure_dir2


def generate_etl_report(batch_id, stats):
    """
    stats gồm:
    {
        "batch_id": "...",
        "date": "2025-11-17",
        "status": "FAILED",
        "price_summary_rows": 8,
        "trend_analysis_rows": 8,
        "district_overview_rows": 8,
        "data_mart_summary_rows": 5,
        "error": None
    }
    """

    # Ngày sinh báo cáo
    date_str = datetime.date.today().isoformat()
    report_path = f"reports/etl_report_{date_str}.html"

    # Tổng số record load được
    total_rows = (
        stats.get("price_summary_rows", 0)
        + stats.get("trend_analysis_rows", 0)
        + stats.get("district_overview_rows", 0)
        + stats.get("data_mart_summary_rows", 0)
    )

    html = f"""
    <html>
    <head><title>ETL Report - {date_str}</title></head>
    <body>
        <h2>ETL Report - Batch {batch_id}</h2>

        <p><b>Ngày chạy ETL:</b> {stats.get('date')}</p>
        <p><b>Trạng thái:</b> {stats.get('status')}</p>
        <p><b>Error Message:</b> {stats.get('error')}</p>

        <h3> Số lượng record load vào các bảng</h3>
        <ul>
            <li>price_summary: {stats.get('price_summary_rows', 0)}</li>
            <li>trend_analysis: {stats.get('trend_analysis_rows', 0)}</li>
            <li>district_overview: {stats.get('district_overview_rows', 0)}</li>
            <li>data_mart_summary: {stats.get('data_mart_summary_rows', 0)}</li>
        </ul>

        <p><b>Tổng record:</b> {total_rows}</p>
    </body>
    </html>
    """

    ensure_dir2("reports")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    return report_path


# def finalize_etl(batch_id, stats):

#     """
#     Hàm được gọi ở cuối ETL (sau khi load Data Mart thật sự thành công)
#     """
#     try:
#         # 1) Cập nhật log
#         update_process_log(batch_id, stats["status"], "ETL completed")
#         print("xlxlxl")
#         print(batch_id)
#         print(stats)

#         # 2) Sinh báo cáo
#         report_file = generate_etl_report(batch_id, stats)
#         print("vxvxvxvxvx")

#         # 3) Email Admin
#         subject = f"[ETL Report] Batch {batch_id} - {stats['status']}"
#         message = f"""
#         Batch {batch_id} đã hoàn tất.

#         • Tổng record: {stats['total_records']}
#         • Thành công: {stats['success_records']}
#         • Lỗi: {stats['error_records']}
#         • Thời gian: {stats['duration']}
#         • Báo cáo: {report_file}
#         """
#         print("puuuuuuooo")

#         send_email_to_admin(subject, message)
#         print("mâmmamama")

#         print("✔ ETL Finalization Completed")

#     except Exception as e:
#         write_error_log(batch_id, "FINALIZE", str(e))
#         update_process_log(batch_id, "FAIL", f"Finalization Error: {e}")
#         raise e
    

def finalize_etl(batch_id, stats):
    """
    Hàm được gọi ở cuối ETL (sau khi load Data Mart thật sự thành công)
    """

    try:
        # 1) Cập nhật log
        update_process_log(batch_id, stats["status"], "ETL completed")
        print("xlxlxl")
        print(batch_id)
        print(stats)

        # 2) Sinh báo cáo
        report_file = generate_etl_report(batch_id, stats)
        print("vxvxvxvxvx")

        #  Tổng số rows trên toàn bộ DataMart
        total_rows = (
            stats.get("price_summary_rows", 0)
            + stats.get("trend_analysis_rows", 0)
            + stats.get("district_overview_rows", 0)
            + stats.get("data_mart_summary_rows", 0)
        )

        # 3) Email Admin
        subject = f"[ETL Report] Batch {batch_id} - {stats['status']}"
        message = f"""
        Batch {batch_id} đã hoàn tất.

        • Ngày chạy ETL: {stats.get('date')}
        • Trạng thái: {stats.get('status')}

        • Tổng số dòng được load vào DataMart: {total_rows}

        Chi tiết từng bảng:
            - price_summary_rows: {stats.get('price_summary_rows')}
            - trend_analysis_rows: {stats.get('trend_analysis_rows')}
            - district_overview_rows: {stats.get('district_overview_rows')}
            - data_mart_summary_rows: {stats.get('data_mart_summary_rows')}

        • Lỗi (nếu có): {stats.get('error')}

        • File báo cáo HTML: {report_file}
        """

        print("puuuuuuooo")

        send_email_to_admin(subject, message)
        print("mâmmamama")

        print("✔ ETL Finalization Completed")

    except Exception as e:
        write_error_log(batch_id, "FINALIZE", str(e))
        update_process_log(batch_id, "FAIL", f"Finalization Error: {e}")
        raise e



if __name__ == "__main__":

    # FIX: dùng đúng module datetime
    process_code = "BATCH_" + datetime.datetime.now().strftime("%Y%m%d%H%M")

    e = {'batch_id': 'BATCH_202511240118', 'date': '2025-11-17', 'status': 'FAILED', 'price_summary_rows': 8, 'trend_analysis_rows': 8, 'district_overview_rows': 8, 'data_mart_summary_rows': 5, 'error': None}

    report_file = generate_etl_report(process_code, e)
    print(report_file)

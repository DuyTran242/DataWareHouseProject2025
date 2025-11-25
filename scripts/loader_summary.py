# # loader_summary.py
# # Chứa các hàm load dữ liệu tóm tắt vào Data Mart
# # Mỗi hàm trả về số record đã insert

# from datetime import datetime

# def load_price_summary3(cursor, df_price, date_obj):
#     """
#     Load vào bảng price_summary và trả về số record insert.
#     date_obj: datetime.date
#     """
#     try:
#         # Xóa dữ liệu cũ theo ngày
#         cursor.execute(
#             "DELETE FROM price_summary WHERE report_date = %s",
#             (date_obj,)
#         )

#         insert_sql = """
#             INSERT INTO price_summary(
#                 district, avg_price, median_price, count_listing, area_range, report_date
#             )
#             VALUES (%s,%s,%s,%s,%s,%s)
#         """

#         insert_count = 0

#         for _, row in df_price.iterrows():
#             cursor.execute(insert_sql, (
#                 row["district"],
#                 row["avg_price"],
#                 row.get("median_price", None),
#                 row.get("count_listing", 0),
#                 row.get("area_range", None),
#                 date_obj
#             ))
#             insert_count += 1

#         return insert_count

#     except Exception as e:
#         print(f"[ERROR] load_price_summary: {e}")
#         return 0


# def load_trend_analysis3(cursor, df_trend):
#     """
#     Load vào bảng trend_analysis và trả về số record insert.
#     """
#     try:
#         cursor.execute("DELETE FROM trend_analysis")

#         insert_sql = """
#             INSERT INTO trend_analysis(
#                 district, month, year, avg_price, price_change_pct
#             )
#             VALUES (%s,%s,%s,%s,%s)
#         """

#         insert_count = 0

#         for _, row in df_trend.iterrows():
#             cursor.execute(insert_sql, (
#                 row["district"],
#                 row["month"],
#                 row["year"],
#                 row["avg_price"],
#                 row.get("price_change_pct", 0.0)
#             ))
#             insert_count += 1

#         return insert_count

#     except Exception as e:
#         print(f"[ERROR] load_trend_analysis: {e}")
#         return 0


# def load_district_overview3(cursor, df_overview):
#     """
#     Load vào bảng district_overview và trả về số record insert.
#     """
#     try:
#         cursor.execute("DELETE FROM district_overview")

#         insert_sql = """
#             INSERT INTO district_overview(
#                 district, total_listings, avg_area, avg_price, avg_price_per_m2
#             )
#             VALUES (%s,%s,%s,%s,%s)
#         """

#         insert_count = 0

#         for _, row in df_overview.iterrows():
#             cursor.execute(insert_sql, (
#                 row["district"],
#                 row.get("total_listings", 0),
#                 row.get("avg_area", 0.0),
#                 row.get("avg_price", 0),
#                 row.get("avg_price_per_m2", 0)
#             ))
#             insert_count += 1

#         return insert_count

#     except Exception as e:
#         print(f"[ERROR] load_district_overview: {e}")
#         return 0


# def load_data_mart_summary3(cursor, df_summary):
#     """
#     Load vào bảng data_mart_summary và trả về số record insert.
#     """
#     try:
#         cursor.execute("DELETE FROM data_mart_summary")

#         insert_sql = """
#             INSERT INTO data_mart_summary(
#                 city, price_band, cnt, updated_at
#             )
#             VALUES (%s,%s,%s,%s)
#         """

#         insert_count = 0
#         now = datetime.now()

#         for _, row in df_summary.iterrows():
#             cursor.execute(insert_sql, (
#                 row.get("city", None),
#                 row.get("price_band", None),
#                 row.get("cnt", 0),
#                 now
#             ))
#             insert_count += 1

#         return insert_count

#     except Exception as e:
#         print(f"[ERROR] load_data_mart_summary: {e}")
#         return 0


from datetime import datetime

def load_price_summary3(cursor, df_price, date_obj):
    """Load price_summary và trả về số record insert."""
    insert_sql = """
        INSERT INTO price_summary(
            district, avg_price, median_price, count_listing, area_range, report_date
        )
        VALUES (%s,%s,%s,%s,%s,%s)
    """
    try:
        cursor.execute("DELETE FROM price_summary WHERE report_date = %s", (date_obj,))
        count = 0
        for _, row in df_price.iterrows():
            cursor.execute(insert_sql, (
                row["district"],
                row["avg_price"],
                row.get("median_price", None),
                row.get("count_listing", 0),
                row.get("area_range", None),
                date_obj
            ))
            count += 1
        return count
    except Exception as e:
        print(f"[ERROR] load_price_summary3: {e}")
        return 0


def load_trend_analysis3(cursor, df_trend):
    """Load trend_analysis và trả về số record insert."""
    insert_sql = """
        INSERT INTO trend_analysis(district, month, year, avg_price, price_change_pct)
        VALUES (%s,%s,%s,%s,%s)
    """
    try:
        cursor.execute("DELETE FROM trend_analysis")
        count = 0
        for _, row in df_trend.iterrows():
            cursor.execute(insert_sql, (
                row["district"],
                row["month"],
                row["year"],
                row["avg_price"],
                row.get("price_change_pct", 0.0)
            ))
            count += 1
        return count
    except Exception as e:
        print(f"[ERROR] load_trend_analysis3: {e}")
        return 0


def load_district_overview3(cursor, df_overview):
    """Load district_overview và trả về số record insert."""
    insert_sql = """
        INSERT INTO district_overview(
            district, total_listings, avg_area, avg_price, avg_price_per_m2
        )
        VALUES (%s,%s,%s,%s,%s)
    """
    try:
        cursor.execute("DELETE FROM district_overview")
        count = 0
        for _, row in df_overview.iterrows():
            cursor.execute(insert_sql, (
                row["district"],
                row.get("total_listings", 0),
                row.get("avg_area", 0.0),
                row.get("avg_price", 0),
                row.get("avg_price_per_m2", 0)
            ))
            count += 1
        return count
    except Exception as e:
        print(f"[ERROR] load_district_overview3: {e}")
        return 0


def load_data_mart_summary3(cursor, df_summary, date_obj):
    """Load data_mart_summary và trả về số record insert."""
    insert_sql = """
        INSERT INTO data_mart_summary(city, price_band, cnt, updated_at)
        VALUES (%s,%s,%s,%s)
    """
    try:
        cursor.execute("DELETE FROM data_mart_summary WHERE updated_at = %s", (date_obj,))
        count = 0
        for _, row in df_summary.iterrows():
            cursor.execute(insert_sql, (
                row.get("city", None),
                row.get("price_band", None),
                row.get("cnt", 0),
                date_obj
            ))
            count += 1
        return count
    except Exception as e:
        print(f"[ERROR] load_data_mart_summary3: {e}")
        return 0


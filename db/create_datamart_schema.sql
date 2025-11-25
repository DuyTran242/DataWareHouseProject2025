-- db/create_datamart_schema.sql
CREATE DATABASE IF NOT EXISTS datamart_real_estate;
USE datamart_real_estate;

-- Bảng price_summary
CREATE TABLE IF NOT EXISTS price_summary (
    summary_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(100),
    avg_price BIGINT,
    median_price BIGINT,
    count_listing INT,
    area_range VARCHAR(50),
    report_date DATE
);

-- Bảng trend_analysis
CREATE TABLE IF NOT EXISTS trend_analysis (
    trend_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(100),
    month INT,
    year INT,
    avg_price BIGINT,
    price_change_pct DECIMAL(5,2)
);

-- Bảng district_overview
CREATE TABLE IF NOT EXISTS district_overview (
    overview_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    district VARCHAR(100),
    total_listings INT,
    avg_area DECIMAL(10,2),
    avg_price BIGINT,
    avg_price_per_m2 BIGINT
);
CREATE TABLE data_mart_summary (
    id INT(11) NOT NULL AUTO_INCREMENT,
    city VARCHAR(200) COLLATE utf8mb4_general_ci DEFAULT NULL,
    price_band VARCHAR(100) COLLATE utf8mb4_general_ci DEFAULT NULL,
    cnt INT(11) DEFAULT NULL,
    updated_at DATETIME DEFAULT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;


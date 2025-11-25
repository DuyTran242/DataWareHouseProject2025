-- db/create_staging_schema.sql
CREATE DATABASE IF NOT EXISTS staging_db;
USE staging_db;

-- Bảng staging để lưu dữ liệu raw từ ETL
CREATE TABLE IF NOT EXISTS stg_real_estate (
    listing_id VARCHAR(50) PRIMARY KEY,
    title VARCHAR(500),
    price_raw VARCHAR(50),
    area_raw VARCHAR(50),
    address VARCHAR(500),
    link VARCHAR(500),
    source VARCHAR(50),
    fetched_at DATETIME,
    ingest_batch_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
--> file create_staging_schema.sql
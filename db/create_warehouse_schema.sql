-- db/create_warehouse_schema.sql
CREATE DATABASE IF NOT EXISTS dw_real_estate;
USE dw_real_estate;

-- ========================
-- 2.1 DIM_DATE
-- ========================
CREATE TABLE IF NOT EXISTS dim_date (
    date_id INT PRIMARY KEY,
    date DATE,
    day SMALLINT,
    month SMALLINT,
    quarter SMALLINT,
    year SMALLINT,
    day_of_week SMALLINT,
    week_of_year SMALLINT
);

-- ========================
-- 2.2 DIM_LOCATION
-- ========================
CREATE TABLE IF NOT EXISTS dim_location (
    location_id INT PRIMARY KEY,
    city VARCHAR(100),
    district VARCHAR(100),
    ward VARCHAR(100),
    street VARCHAR(200),
    full_address VARCHAR(500),
    hash_key VARCHAR(64) UNIQUE
);

-- ========================
-- 2.3 DIM_PROPERTY_TYPE
-- ========================
CREATE TABLE IF NOT EXISTS dim_property_type (
    property_type_id INT PRIMARY KEY,
    type_name VARCHAR(100) UNIQUE
);

-- ========================
-- 2.4 DIM_PRICE_BAND
-- ========================
CREATE TABLE IF NOT EXISTS dim_price_band (
    price_band_id INT PRIMARY KEY,
    min_vnd BIGINT,
    max_vnd BIGINT,
    range_label VARCHAR(100)
);

-- ========================
-- 2.5 DIM_LEGAL_STATUS
-- ========================
CREATE TABLE IF NOT EXISTS dim_legal_status (
    legal_status_id INT PRIMARY KEY,
    status_name VARCHAR(100) UNIQUE
);

-- ========================
-- 2.6 FACT_LISTINGS
-- ========================
CREATE TABLE IF NOT EXISTS fact_listings (
    fact_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    listing_id VARCHAR(50),
    date_id INT,
    location_id INT,
    property_type_id INT,
    price_band_id INT,
    legal_status_id INT,
    price BIGINT,
    price_per_m2 BIGINT,
    area_m2 DECIMAL(10,2),
    bedrooms SMALLINT,
    bathrooms SMALLINT,
    floors SMALLINT,
    is_price_missing BOOLEAN,
    fetched_at TIMESTAMP,
    ingest_batch_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
    FOREIGN KEY (location_id) REFERENCES dim_location(location_id),
    FOREIGN KEY (property_type_id) REFERENCES dim_property_type(property_type_id),
    FOREIGN KEY (price_band_id) REFERENCES dim_price_band(price_band_id),
    FOREIGN KEY (legal_status_id) REFERENCES dim_legal_status(legal_status_id)
);
--- file create_warehouse_schema.sql
-- Tạo database control
CREATE DATABASE control;

-- Sử dụng database vừa tạo
USE control;

-- Tạo bảng process_log
CREATE TABLE process_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    process_code VARCHAR(100) NOT NULL,
    status ENUM('PS', 'SU', 'ER') NOT NULL,   -- PS: Processing, SU: Success, ER: Error
    start_time DATETIME,
    end_time DATETIME,
    message TEXT
);
--process_code: tên hoặc mã của job (VD: "ETL_REAL_ESTATE_DAILY")

--status: trạng thái tiến trình (PS = đang chạy, SU = thành công, ER = lỗi)

--start_time / end_time: thời gian bắt đầu / kết thúc job

--message: ghi chú hoặc mô tả log

-- Bảng error_log
USE control;
CREATE TABLE IF NOT EXISTS error_log (
    error_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    job_id VARCHAR(50),
    error_message TEXT,
    error_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

---> file init_control.db
# utils/email_utils.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

# ---------------------------
# CẤU HÌNH SMTP
# ---------------------------
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "trananhduyvlm@gmail.com"      # Thay email của bạn
SMTP_PASSWORD = "fczk tigq ogbh bvpk"     # App Password (không dùng mật khẩu login)

ADMIN_EMAIL = "22130063@st.hcmuaf.edu.vn"         # Email nhận thông báo


def send_email_to_admin(subject, message, attachments=None):
    """
    Gửi email thông báo cho Admin.
    attachments: list các file path muốn gửi kèm
    """
    print("send email")

    msg = MIMEMultipart()
    msg["From"] = SMTP_USER
    msg["To"] = ADMIN_EMAIL
    msg["Subject"] = subject

    # Nội dung email
    msg.attach(MIMEText(message, "plain", "utf-8"))

    # Đính kèm file (nếu có)
    if attachments:
        for file_path in attachments:
            try:
                with open(file_path, "rb") as f:
                    part = MIMEApplication(f.read(), Name=file_path.split("/")[-1])
                part["Content-Disposition"] = f'attachment; filename="{file_path.split("/")[-1]}"'
                msg.attach(part)
            except Exception as e:
                print(f"[Email] Không thể đính kèm file: {file_path} - {e}")

    # Gửi email
    try:
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(SMTP_USER, ADMIN_EMAIL, msg.as_string())
        server.quit()

        print(" Email đã gửi thành công!")
    except Exception as e:
        print(f" Lỗi gửi email: {e}")
        raise e

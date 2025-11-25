# etl/crawlers/selenium_crawlers.py
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from datetime import datetime
import time, random, pandas as pd

# ==============================
# Khởi tạo trình duyệt Selenium
# ==============================
def init_driver():
    options = Options()
    options.add_argument("--headless")  # ẩn trình duyệt
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("window-size=1920x1080")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/127.0.0.0 Safari/537.36")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    return driver


# ==============================
# Crawl batdongsan.com.vn
# ==============================
def crawl_batdongsan_selenium(pages=2):
    base_url = "https://batdongsan.com.vn/ban-can-ho-chung-cu-tp-hcm"
    rows = []
    driver = init_driver()

    for page in range(1, pages + 1):
        url = f"{base_url}/p{page}"
        print(f"[Batdongsan] Crawling page {page}: {url}")
        driver.get(url)
        time.sleep(random.uniform(4, 7))

        soup = BeautifulSoup(driver.page_source, "lxml")
        listings = soup.select("div.js__card")
        print(f"  -> Found {len(listings)} listings")

        for item in listings:
            title = item.select_one("h3")
            price = item.select_one(".re__card-config-price")
            area = item.select_one(".re__card-config-area")
            address = item.select_one(".re__card-location")
            a = item.select_one("a")

            rows.append({
                "listing_id": a["href"].split("-")[-1] if a else None,
                "title": title.get_text(strip=True) if title else None,
                "price_raw": price.get_text(strip=True) if price else None,
                "area_raw": area.get_text(strip=True) if area else None,
                "address": address.get_text(strip=True) if address else None,
                "link": "https://batdongsan.com.vn" + a["href"] if a else None,
                "source": "batdongsan",
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        time.sleep(random.uniform(2, 5))

    driver.quit()
    print(f"[Batdongsan] Done. Total {len(rows)} listings.")
    return pd.DataFrame(rows)


# ==============================
# Crawl alonhadat.com.vn
# ==============================
def crawl_alonhadat_selenium(pages=2):
    base_url = "https://alonhadat.com.vn/nha-dat/can-ban/can-ho-chung-cu-tp-hcm.html"
    rows = []
    driver = init_driver()

    for page in range(1, pages + 1):
        url = base_url if page == 1 else f"https://alonhadat.com.vn/nha-dat/can-ban/can-ho-chung-cu-tp-hcm/trang-{page}.html"
        print(f"[AloNhaDat] Crawling page {page}: {url}")
        driver.get(url)
        time.sleep(random.uniform(4, 7))

        soup = BeautifulSoup(driver.page_source, "lxml")
        listings = soup.select("div.content-item")

        print(f"  -> Found {len(listings)} listings")
        for item in listings:
            title = item.select_one("div.ct_title a")
            price = item.select_one("span.price")
            area = item.select_one("span.square")
            address = item.select_one("div.ct_dt")
            a = item.select_one("div.ct_title a")

            rows.append({
                "listing_id": a["href"].split('-')[-1].replace('.html', '') if a else None,
                "title": title.get_text(strip=True) if title else None,
                "price_raw": price.get_text(strip=True) if price else None,
                "area_raw": area.get_text(strip=True) if area else None,
                "address": address.get_text(strip=True) if address else None,
                "link": "https://alonhadat.com.vn" + a["href"] if a else None,
                "source": "alonhadat",
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        time.sleep(random.uniform(2, 5))

    driver.quit()
    print(f"[AloNhaDat] Done. Total {len(rows)} listings.")
    return pd.DataFrame(rows)


# ==============================
# Hàm tổng crawl Selenium
# ==============================
def crawl_data_selenium(max_records=200):
    df_bds = crawl_batdongsan_selenium(pages=3)
    df_alo = crawl_alonhadat_selenium(pages=3)

    # Giới hạn bản ghi nếu cần
    df_bds = df_bds.head(max_records)
    df_alo = df_alo.head(max_records)

    # Gộp tất cả
    df_all = pd.concat([df_bds, df_alo], ignore_index=True)
    return df_all, df_bds, df_alo

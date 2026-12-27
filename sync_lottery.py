import json
import re
import time
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

MONTH_MAP = {
    "ม.ค.": "มกราคม", "ก.พ.": "กุมภาพันธ์", "มี.ค.": "มีนาคม", "เม.ย.": "เมษายน",
    "พ.ค.": "พฤษภาคม", "มิ.ย.": "มิถุนายน", "ก.ค.": "กรกฎาคม", "ส.ค.": "สิงหาคม",
    "ก.ย.": "กันยายน", "ต.ค.": "ตุลาคม", "พ.ย.": "พฤศจิกายน", "ธ.ค.": "ธันวาคม"
}

def clean_date_str(raw_text):
    match = re.search(r'(\d{1,2})\s*([\u0e00-\u0e7f\.]+)\s*(\d{2,4})', raw_text)
    if match:
        day, month, year = match.groups()
        if len(year) == 2:
            year = "25" + year
        if month in MONTH_MAP:
            month = MONTH_MAP[month]
        return f"{int(day)} {month} {year}"
    return None

def scrape_sanook_archive(max_pages=8):
    all_results = []
    seen_dates = set()

    print(f"🚀 เริ่มดึงข้อมูลสลากย้อนหลัง 3 ปีจาก Sanook Archive ({max_pages} หน้า)...")

    for page in range(1, max_pages + 1):
        url = f"https://news.sanook.com/lotto/archive/page/{page}/" if page > 1 else "https://news.sanook.com/lotto/archive/"
        
        try:
            res = requests.get(url, headers=HEADERS, timeout=10)
            res.encoding = 'utf-8'
            if res.status_code != 200:
                print(f"⚠️ Page {page} Status: {res.status_code}")
                continue

            soup = BeautifulSoup(res.text, 'html.parser')
            page_text = soup.get_text(" ", strip=True)

            # ตัดแบ่งเนื้อหาทั้งหน้าออกเป็นบล็อกรายงวด
            blocks = re.split(r'ตรวจสลากกินแบ่งรัฐบาล|ตรวจหวย|งวดวันที่', page_text)
            page_count = 0

            for block in blocks:
                if not block.strip():
                    continue

                date_match = re.search(r'(\d{1,2}\s*[\u0e00-\u0e7f\.]+\s*\d{2,4})', block)
                if not date_match:
                    continue

                date_str = clean_date_str(date_match.group(1))
                if not date_str or date_str in seen_dates:
                    continue

                # 1. รางวัลที่ 1 (6 หลัก)
                p1 = re.search(r'รางวัลที่\s*1[^\d]*(\d{6})', block)
                first_prize = p1.group(1) if p1 else ""

                # 2. เลขท้าย 2 ตัว (2 หลัก)
                l2 = re.search(r'(?:เลขท้าย\s*2\s*ตัว|2\s*ตัว)[^\d]*(\d{2})', block)
                last_two = l2.group(1) if l2 else ""

                # 3. เลขหน้า 3 ตัว
                f3 = re.search(r'(?:เลขหน้า\s*3\s*ตัว|3\s*ตัวหน้า)[^\d]*(\d{3})\s*(\d{3})', block)
                front_three = [f3.group(1), f3.group(2)] if f3 else []

                # 4. เลขท้าย 3 ตัว
                l3 = re.search(r'(?:เลขท้าย\s*3\s*ตัว|3\s*ตัวท้าย)[^\d]*(\d{3})\s*(\d{3})', block)
                last_three = [l3.group(1), l3.group(2)] if l3 else []

                if first_prize and last_two and len(first_prize) == 6 and len(last_two) == 2:
                    all_results.append({
                        "date": date_str,
                        "first_prize": first_prize,
                        "front_three": front_three,
                        "last_three": last_three,
                        "last_two": last_two
                    })
                    seen_dates.add(date_str)
                    page_count += 1

            print(f"[Page {page}] Scraped {page_count} draws (Total: {len(all_results)})")
            time.sleep(0.3)

        except Exception as e:
            print(f"Error Page {page}: {e}")
            continue

    return all_results

def main():
    data = scrape_sanook_archive(max_pages=8)
    output = {
        "status": "online",
        "total_records": len(data),
        "history": data
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"\nSUCCESS: Saved {len(data)} records to data.json!")

main()
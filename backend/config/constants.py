import os

# Domain tin tức Việt Nam
VIETNAMESE_NEWS_DOMAINS = [
    "vnexpress.net", "tuoitre.vn", "thanhnien.vn", "vietnamnet.vn", 
    "vtv.vn", "vov.vn", "nhandan.vn", "dantri.com.vn"
]

# Nguồn y tế uy tín để lọc kết quả search
TRUSTED_MEDICAL_SOURCES = [
    # Việt Nam
    "moh.gov.vn",      # Bộ Y tế
    "bachmai.gov.vn",   # Bệnh viện Bạch Mai
    "benhvien108.vn",  # Bệnh viện 108
    "vinmec.com",      # Vinmec
    "hellobacsi.com",  # Hello Bacsi (phổ biến)
    "medlatec.vn",     # Medlatec
    
    # Quốc tế
    "who.int",         # WHO
    "cdc.gov",         # CDC
    "mayoclinic.org",  # Mayo Clinic
    "healthline.com",  # Healthline
    "webmd.com",       # WebMD
    "medicalnewstoday.com"
]

# TODO: Thêm cấu hình cho API keys và các hằng số khác ở đây

import os

import dotenv

# Đường dẫn tuyệt đối đến thư mục `backend`
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Load .env file từ thư mục backend
dotenv.load_dotenv(os.path.join(BACKEND_ROOT, ".env"))

# Đường dẫn tuyệt đối đến thư mục `data` (cùng cấp với backend)
PROJECT_ROOT = os.path.abspath(os.path.join(BACKEND_ROOT, ".."))
# Allow override via environment variable (but fallback if empty)
DATA_DIR = os.environ.get("DATA_DIR") or os.path.join(PROJECT_ROOT, "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Đường dẫn thư mục logs (có thể override bằng environment variable)
LOGS_DIR = os.environ.get("LOGS_DIR") or os.path.join(PROJECT_ROOT, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)

def get_root_path():
    """
    Return the absolute path to the backend root directory.
    """
    return BACKEND_ROOT


def get_project_root():
    """
    Return the absolute path to the project root directory.
    """
    return PROJECT_ROOT


def get_data_dir():
    """
    Return the absolute path to the data directory (project_root/data).
    """
    return DATA_DIR


def get_logs_dir():
    """
    Return the absolute path to the logs directory (project_root/logs).
    """
    return LOGS_DIR


# Hàm tạo đường dẫn tuyệt đối cho llm_config.json
def get_llm_config_path() -> str:
    """
    Return the absolute path to the llm_config.json file.
    """
    return os.path.join(BACKEND_ROOT, "config", "llm_config.json")
# Đường dẫn file lưu trữ dữ liệu
MEDICAL_DATA_FILE = os.path.join(DATA_DIR, "medical_data.json")
EVENTS_DATA_FILE = os.path.join(DATA_DIR, "events_data.json")
NOTES_DATA_FILE = os.path.join(DATA_DIR, "notes_data.json")
CHAT_HISTORY_FILE = os.path.join(DATA_DIR, "chat_history.json")
SESSIONS_DATA_FILE = os.path.join(DATA_DIR, "sessions_data.json")

# Thư mục lưu trữ tạm thời
TEMP_DIR = os.path.join(DATA_DIR, "temp_files")
os.makedirs(TEMP_DIR, exist_ok=True)

# Đường dẫn database
DATABASE_DIR = DATA_DIR  # Database cũng lưu trong thư mục data
DATABASE_FILE = os.path.join(DATABASE_DIR, "conversations.db")

# API Keys
OPENAI_API_KEY_ENV = os.getenv("OPENAI_API_KEY", "")
TAVILY_API_KEY_ENV = os.getenv("TAVILY_API_KEY", "")
SERP_API_KEY_ENV = os.getenv("SERP_API_KEY", "")
SEARCH_ENGINE_TYPE = os.getenv("SEARCH_ENGINE_TYPE", "serp")

# Azure OpenAI Configuration (Primary)
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "https://digit-maccatc4-eastus.cognitiveservices.azure.com/")
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")
AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")



# Azure GPT-5 Configuration (New)
AZURE_GPT5_ENDPOINT = os.getenv("AZURE_GPT5_ENDPOINT", "https://digit-maccatc4-eastus2.cognitiveservices.azure.com/")
AZURE_GPT5_API_KEY = os.getenv("AZURE_GPT5_API_KEY", "")
AZURE_GPT5_API_VERSION = os.getenv("AZURE_GPT5_API_VERSION", "2025-04-01-preview")
AZURE_GPT5_DEPLOYMENT = os.getenv("AZURE_GPT5_DEPLOYMENT", "gpt-5-nano")

# Backend Database
BACKEND_DB_SERVICE_URL_ENV = os.getenv("BACKEND_DB_SERVICE_URL_ENV", "")
BACKEND_DB_SERVICE_USER_ENV = os.getenv("BACKEND_DB_SERVICE_USER_ENV", "")
BACKEND_DB_SERVICE_PASS_ENV = os.getenv("BACKEND_DB_SERVICE_PASS_ENV", "")


openai_model = AZURE_OPENAI_DEPLOYMENT  # Sử dụng tên deployment thay vì tên mô hình



# Retrieval API Configuration
RETRIEVAL_API_URL = os.getenv("RETRIEVAL_API_URL", "http://localhost:8010")

# Domain tin tức Việt Nam - Phân loại theo lĩnh vực
VIETNAMESE_NEWS_DOMAINS = [
    # Báo chính thống và tổng hợp
    "vnexpress.net",      # VnExpress - Báo điện tử đầu tiên của Việt Nam
    "tuoitre.vn",         # Báo Tuổi Trẻ
    "thanhnien.vn",       # Báo Thanh Niên
    "vietnamnet.vn",      # VietNamNet
    "vtv.vn",             # Đài Truyền hình Việt Nam
    "vov.vn",             # Đài Tiếng nói Việt Nam
    "nhandan.vn",         # Báo Nhân Dân
    "qdnd.vn",            # Báo Quân đội nhân dân
    "baochinhphu.vn",     # Báo điện tử Chính phủ
    
    # Báo kinh tế - tài chính
    "cafef.vn",           # CafeF - Thông tin tài chính
    "thoibaotaichinhvietnam.vn",  # Thời báo Tài chính Việt Nam
    "baodautu.vn",        # Báo Đầu tư
    "enternews.vn",       # Báo Kinh tế & Đô thị
    "viettimes.vn",       # Thời báo Kinh tế Việt Nam
    
    # Báo công nghệ
    "genk.vn",            # GenK - Tin công nghệ
    "ictnews.vietnamnet.vn", # ICTnews
    "tinhte.vn",          # Tinh tế
    "techz.vn",           # TechZ
    "congnghe.tuoitre.vn",# Tuổi Trẻ Công nghệ
    
    # Báo thể thao
    "bongda24h.vn",       # Bóng đá 24h
    "thethao247.vn",      # Thể thao 247
    "thethaovanhoa.vn",   # Thể thao & Văn hóa
    "thethao.thanhnien.vn", # Thanh Niên Thể thao
    "sport5.vn",          # Sport5
    
    # Báo giáo dục
    "giaoduc.net.vn",     # Báo Giáo dục
    "dantri.com.vn",      # Dân trí
    "giaoduc.edu.vn",     # Báo Giáo dục & Thời đại
    "giaoducthoidai.vn",  # Giáo dục Thời đại
    
    # Báo pháp luật
    "phapluatplus.vn",    # Pháp luật Plus
    "baophapluat.vn",     # Báo Pháp luật
    "anninhthudo.vn",     # An ninh Thủ đô
    "cand.com.vn",        # Công an Nhân dân
]

TRUSTED_MEDICAL_SOURCES = [
    # Nguồn chính thức Việt Nam
    "moh.gov.vn",  # Bộ Y tế
    "pasteurhcm.gov.vn",  # Viện Pasteur TP.HCM
    "nhtd.org.vn",  # Bệnh viện Nhiệt đới Trung ương
    "benhvienk.vn",  # Bệnh viện K
    "bvcr.vn",  # Bệnh viện Chợ Rẫy
    "nhidong.org.vn",  # Bệnh viện Nhi Đồng
    "bachmai.gov.vn",  # Bệnh viện Bạch Mai
    "benhvien108.vn",  # Bệnh viện 108
    "choray.vn",  # Bệnh viện Chợ Rẫy
    "vinmec.com",  # Vinmec
    "vinmec.com.vn",  # Vinmec
    "alodoc.vn",  # AloDc

    # Nguồn quốc tế uy tín
    "who.int",  # Tổ chức Y tế Thế giới
    "cdc.gov",  # Trung tâm Kiểm soát và Phòng ngừa Dịch bệnh Hoa Kỳ
    "nih.gov",  # Viện Y tế Quốc gia Hoa Kỳ
    "mayoclinic.org",  # Mayo Clinic
    "clevelandclinic.org",  # Cleveland Clinic
    "health.harvard.edu",  # Harvard Health
    "medlineplus.gov",  # MedlinePlus
    "webmd.com",  # WebMD
    "healthline.com",  # Healthline
    "medicalnewstoday.com",  # Medical News Today
    "ncbi.nlm.nih.gov",  # PubMed/NCBI
    "hopkinsmedicine.org",  # Johns Hopkins Medicine
    "nhs.uk",  # National Health Service (UK)
]



# Ánh xạ thứ trong tuần tiếng Việt
VIETNAMESE_WEEKDAY_MAP = {
    "thứ 2": 0, "thứ hai": 0, "t2": 0,
    "thứ 3": 1, "thứ ba": 1, "t3": 1,
    "thứ 4": 2, "thứ tư": 2, "t4": 2,
    "thứ 5": 3, "thứ năm": 3, "t5": 3,
    "thứ 6": 4, "thứ sáu": 4, "t6": 4,
    "thứ 7": 5, "thứ bảy": 5, "t7": 5,
    "chủ nhật": 6, "cn": 6,
}

# Từ khóa tuần tới
NEXT_WEEK_KEYWORDS = ["tuần sau", "tuần tới", "next week"]

# Từ khóa lặp lại 
RECURRING_KEYWORDS = [
    "hàng ngày", "mỗi ngày", "hàng tuần", "mỗi tuần", "hàng tháng", "mỗi tháng",
    "hàng năm", "mỗi năm", "định kỳ", "lặp lại",
    "mỗi sáng thứ", "mỗi trưa thứ", "mỗi chiều thứ", "mỗi tối thứ",
    "thứ 2 hàng tuần", "mỗi thứ 2", "mỗi t2", "thứ 3 hàng tuần", "mỗi thứ 3", "mỗi t3",
    "thứ 4 hàng tuần", "mỗi thứ 4", "mỗi t4", "thứ 5 hàng tuần", "mỗi thứ 5", "mỗi t5",
    "thứ 6 hàng tuần", "mỗi thứ 6", "mỗi t6", "thứ 7 hàng tuần", "mỗi thứ 7", "mỗi t7",
    "chủ nhật hàng tuần", "mỗi chủ nhật", "mỗi cn",
    "daily", "every day", "weekly", "every week", "monthly", "every month",
    "yearly", "annually", "every year", "recurring", "repeating",
    "every monday", "every tuesday", "every wednesday", "every thursday",
    "every friday", "every saturday", "every sunday",
    # Thêm từ khóa mới
    # "tất cả", "mọi", "các", "tất cả thứ", "mọi thứ", "các thứ",
    # "tất cả tối thứ", "mọi tối thứ", "các tối thứ",
    # "tất cả sáng thứ", "mọi sáng thứ", "các sáng thứ",
    # "tất cả chiều thứ", "mọi chiều thứ", "các chiều thứ",
    # "vào các", "vào tất cả", "vào mọi"
]

# Phân loại sự kiện
EVENT_CATEGORIES = {
    "Health": ["khám sức khỏe", "uống thuốc", "bác sĩ", "nha sĩ", "tái khám", "tập luyện", "gym", "yoga", "chạy bộ",
               "thể dục"],
    "Study": ["học", "lớp học", "ôn tập", "bài tập", "deadline", "thuyết trình", "seminar", "workshop", "thi",
              "kiểm tra"],
    "Meeting": ["họp", "hội nghị", "phỏng vấn", "gặp mặt", "trao đổi", "thảo luận", "team sync", "standup", "meeting"],
    "Travel": ["bay", "chuyến bay", "tàu", "xe", "đi công tác", "du lịch", "sân bay", "ga tàu", "di chuyển", "check-in",
               "check-out"],
    "Event": ["sinh nhật", "kỷ niệm", "lễ", "tiệc", "liên hoan", "đám cưới", "đám hỏi", "ăn mừng", "tụ tập", "sum họp",
              "event"],
    "Personal": ["riêng tư", "cá nhân", "sở thích", "đọc sách", "xem phim", "thời gian riêng", "cắt tóc", "spa",
                 "làm đẹp"],
    "Reminder": ["nhắc", "nhớ", "mua", "gọi điện", "thanh toán", "đặt lịch", "nộp", "đến hạn", "chuyển tiền", "lấy đồ"],
    "Break": ["nghỉ ngơi", "thư giãn", "giải lao", "ăn trưa", "ăn tối", "ngủ trưa", "nghỉ phép"],
    # Thêm một category mặc định cuối cùng
    "General": []  # Dùng làm fallback
}

# Ưu tiên các category cụ thể hơn
CATEGORY_PRIORITY = [
    "Health", "Study", "Meeting", "Travel", "Reminder", "Event", "Personal", "Break", "General"
]

# Cache dữ liệu toàn cục
cached_medical_data = {}
cached_events_data = {}

# Medical Agent Configuration
SYMPTOM_MEMORY_CACHE_DIR = os.getenv("SYMPTOM_MEMORY_CACHE_DIR", os.path.join(DATA_DIR, "symptom_cache.json"))

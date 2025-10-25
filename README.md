# Medical Agent Workflow Service

Dự án xây dựng AI Agent hỗ trợ tư vấn y tế thông minh.

## Mục tiêu
- Xây dựng workflow xử lý yêu cầu y tế.
- Tích hợp LLM để phân tích triệu chứng và tư vấn.
- Hệ thống quản lý hội thoại và lịch sử y tế.

## Cấu trúc thư mục
- `backend/`: Mã nguồn server FastAPI.
- `data/`: Lưu trữ dữ liệu chat và tri thức y tế.
- `logs/`: Lưu vết hoạt động hệ thống.

## Cài đặt
1. Tạo môi trường ảo: `python -m venv venv`
2. Kích hoạt: `.\venv\Scripts\activate` (Windows)
3. Cài đặt dependencies: `pip install -r requirements.txt`

> **Lưu ý về Dependency**: Hiện tại chúng tôi đang dùng `pydantic<2.0.0` để tương thích với phiên bản LangChain hiện tại. Nếu gặp lỗi `ImportError` liên quan đến pydantic, hãy kiểm tra lại phiên bản đã cài đặt.
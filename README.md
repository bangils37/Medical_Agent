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

## Cấu hình Search Engine
Dự án sử dụng Tavily Search để tìm kiếm thông tin y tế thời gian thực.
1. Đăng ký tài khoản tại [Tavily](https://tavily.com/).
2. Lấy API Key.
3. Thiết lập biến môi trường:
   ```powershell
   $env:TAVILY_API_KEY="your-api-key-here"
   ```
   Hoặc thêm vào file `.env` (sẽ hỗ trợ load tự động sau).

### Lọc nguồn tin cậy
Để đảm bảo chất lượng tư vấn, hệ thống mặc định lọc kết quả từ các nguồn y tế uy tín (Bộ Y tế, WHO, Mayo Clinic, ...). Danh sách này được định nghĩa tại `backend/config/constants.py`.

### Xử lý giới hạn API (Rate Limit)
Hệ thống đã tích hợp cơ chế **Exponential Backoff Retry**. Nếu gặp lỗi `429 Too Many Requests` từ phía Tavily, API sẽ tự động thử lại tối đa 3 lần với thời gian chờ tăng dần (2s, 4s, 8s).

> **Lưu ý về Dependency**: Hiện tại chúng tôi đang dùng `pydantic<2.0.0` để tương thích với phiên bản LangChain hiện tại. Nếu gặp lỗi `ImportError` liên quan đến pydantic, hãy kiểm tra lại phiên bản đã cài đặt.
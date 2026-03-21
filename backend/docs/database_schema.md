# Thiết kế Cơ sở dữ liệu (Database Schema)

Hệ thống sử dụng SQLite để lưu trữ lịch sử tư vấn và các thông tin liên quan.

## Bảng: `consultations`

Lưu trữ thông tin chi tiết về mỗi lượt tương tác giữa người dùng và AI.

| Trường | Kiểu dữ liệu | Mô tả |
| :--- | :--- | :--- |
| `id` | Integer | Khóa chính (Primary Key) |
| `user_id` | String | ID của người dùng (hiện tại là `anonymous_user`) |
| `query` | Text | Câu hỏi gốc của người dùng |
| `response` | Text | Phản hồi của hệ thống |
| `intent_category` | String | Danh mục ý định (symptoms, medication, ...) |
| `urgency_level` | String | Mức độ khẩn cấp (low, medium, high) |
| `created_at` | DateTime | Thời gian tạo bản ghi (UTC) |

## Cấu hình Engine
Để đảm bảo hiệu năng và tránh lỗi timeout khi có nhiều yêu cầu đồng thời, cấu hình connection pool đã được tối ưu:
- `pool_size`: 20
- `max_overflow`: 10
- `pool_timeout`: 30 giây

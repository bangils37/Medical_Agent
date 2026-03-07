# Quy trình Xử lý Cấp cứu (Emergency Handling Workflow)

Hệ thống tích hợp cơ chế phát hiện khẩn cấp tự động để đưa ra phản hồi nhanh nhất (Fast-path).

## 1. Phát hiện (Detection)
LLM phân tích câu hỏi của người dùng và gán nhãn:
- `urgency`: "high"
- `category`: "emergency"

## 2. Điều hướng (Routing)
Nếu `urgency == "high"`, hệ thống sẽ bỏ qua các bước lập luận phức tạp hoặc tìm kiếm thông tin chuyên sâu để phản hồi ngay lập tức.

## 3. Phản hồi Nhanh (Fast-path Response)
Nội dung phản hồi mặc định cho các ca khẩn cấp:
> "CẢNH BÁO: Tình trạng của bạn có vẻ rất khẩn cấp. Vui lòng gọi ngay 115 hoặc đến cơ sở y tế gần nhất!"

## 4. Sơ đồ luồng
1. Người dùng nhập câu hỏi.
2. `MedicalService.detect_medical_intent` -> Trả về JSON intent.
3. `MedicalService.get_routing_action` -> Trả về "emergency_alert".
4. API trả về thông báo cảnh báo ngay lập tức.

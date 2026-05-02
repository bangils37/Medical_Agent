# Hướng dẫn Tích hợp Backend Medical-Workflow-Service cho Frontend

Tài liệu này cung cấp các thông tin cần thiết để đội ngũ Frontend tích hợp với Medical-Workflow-Service API, bao gồm cách chạy server local và xử lý dữ liệu streaming.

## 1. Cách chạy Backend locally để Test

### Yêu cầu hệ thống
- Python 3.10 trở lên.
- Đã cài đặt `pip`.

### Các bước khởi chạy
1. **Cài đặt thư viện**:
   Mở terminal tại thư mục `backend/` và chạy:
   ```bash
   pip install -r backend_requirements.txt
   ```

2. **Cấu hình môi trường**:
   Đảm bảo file `.env` trong thư mục `backend/` đã có các API Key cần thiết (Google, Tavily, etc.).

3. **Chạy Server**:
   Từ thư mục gốc của repository (ai-workflow), chạy lệnh sau:
   ```bash
   # Windows
   $env:PYTHONPATH="."; python backend/app/app.py --host 127.0.0.1 --port 8000

   # Linux/Mac
   export PYTHONPATH="."; python3 backend/app/app.py --host 127.0.0.1 --port 8000
   ```
   Server sẽ chạy tại: `http://127.0.0.1:8000`

---

## 2. Các Endpoint Chat quan trọng

Sử dụng Endpoint Versioned để có kết quả ổn định nhất:

**URL**: `POST /api/{version}/chat/{chat_type}`

- **version**: `v1` (mặc định), `demo`, `dev`.
- **chat_type**:
    - `text`: Trả về dữ liệu được format cho giao diện Web/App (HTML/Markdown).
    - `voice`: Trả về dữ liệu dạng VocalScript (tối ưu cho TTS).

### Cấu trúc Request Body:
```json
{
  "session_id": "string_unique_session",
  "app_user_id": 1,
  "messages": [
    {
      "role": "user",
      "content": "Tôi đang bị đau đầu"
    }
  ],
  "content_type": "text",
  "stream": true
}
```

---

## 3. Tích hợp Real-time Streaming (stream=true)

Khi `stream: true`, server sẽ trả về nội dung theo dạng **Server-Sent Events (SSE)**.

### Cách xử lý phía Frontend (Javascript/React):

```javascript
const handleChatStream = async () => {
  const response = await fetch("http://127.0.0.1:8000/api/v1/chat/text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: "session_123",
      app_user_id: 1,
      messages: [{ role: "user", content: "Triệu chứng sốt xuất huyết là gì?" }],
      stream: true
    })
  });

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let fullResponse = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    const chunk = decoder.decode(value, { stream: true });
    
    // Server trả về các chunk token. 
    // Lưu ý: Đôi khi một chunk chứa nhiều ký tự hoặc định dạng đặc biệt.
    fullResponse += chunk;
    
    // Update state UI tại đây
    setMessages((prev) => updateLastMessage(prev, fullResponse));
  }
};
```

### Lưu ý về dữ liệu trả về:
- Các token được stream về là **nội dung text thuần túy** (đã được bóc tách từ AIMessageChunk).
- Token cuối cùng thường sẽ đi kèm với dữ liệu meta-data ẩn hoặc signal kết thúc (tùy cấu hình LangGraph).

---

## 4. Debug và Tracing

- **X-Trace-ID**: Mỗi request sẽ trả về một header `X-Trace-ID`. Hãy log ID này lại khi gặp lỗi để Backend có thể tra cứu trên LangSmith.
- **Log Phướng (Phases)**: Backend log chi tiết thời gian của các phase (Query Analysis, Reasoning). Nếu thấy TTFT (Time To First Token) chậm, hãy kiểm tra log server để biết node nào đang bị bottleneck.

## 5. Các Endpoint bổ trợ khác
- `GET /chat_history/{app_user_id}`: Lấy lịch sử chat của user.
- `GET /chat_history/session/{session_id}`: Lấy lịch sử theo session.
- `GET /health`: Kiểm tra trạng thái server.

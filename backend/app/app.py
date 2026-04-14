from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import uvicorn
import asyncio
from backend.services.tavily_service import TavilyService
from backend.services.medical_service import MedicalService
from backend.services.database_service import log_consultation, init_db
from backend.utils.enhanced_logging import setup_enhanced_logging
import os

# Setup enhanced logging
logger = setup_enhanced_logging()

# Initialize database
init_db()

# Tạm thời để API key ở đây để test nhanh, sau này sẽ chuyển sang config/.env
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "tvly-placeholder-key")
tavily_service = TavilyService(api_key=TAVILY_API_KEY)

app = FastAPI(title="Medical Agent API", description="API cho ứng dụng tư vấn y tế")

@app.get("/")
async def root():
    return {"message": "Welcome to Medical Agent API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/chat")
async def chat(message: str):
    """
    Endpoint xử lý chat chính, tích hợp phân loại khẩn cấp.
    """
    # 1. Phân loại ý định & mức độ khẩn cấp
    intent_data = await MedicalService.detect_medical_intent(message)
    action = MedicalService.get_routing_action(intent_data)

    # 2. Xử lý Fast-path cho cấp cứu (BYPASS LLM)
    emergency_response = MedicalService.handle_emergency_response(intent_data)
    if emergency_response:
        logger.info(f"EMERGENCY DETECTED: {message}", extra={"event_type": "EMERGENCY"})
        return {
            "response": emergency_response,
            "intent": intent_data,
            "fast_path": True,
            "hotline_suggestion": "115"
        }

    # 3. Xử lý thông thường (giả lập)
    # FIX: Đảm bảo disclaimer luôn được nối vào cuối, không để LLM tự sinh/sửa text này
    llm_response_raw = f"Hệ thống đã nhận câu hỏi về {intent_data.get('category', 'general_health')}. Đang xử lý..."
    llm_response_html = MedicalService._add_basic_html_formatting(llm_response_raw)
    
    disclaimer = MedicalService._get_medical_disclaimer(intent_data.get('category', 'general_health'))
    response_text = f"{llm_response_html}\n\n{disclaimer}"
    
    # 4. Lưu log vào database
    log_consultation(
        user_id="anonymous_user", # TODO: Lấy từ auth
        query=message,
        response=response_text,
        intent_data=intent_data
    )

    return {
        "response": response_text,
        "intent": intent_data,
        "fast_path": False
    }

@app.post("/chat-stream")
async def chat_stream(message: str):
    """
    Endpoint streaming (VẤP NGÃ 2): Cố tình split chunk nhỏ làm vỡ thẻ HTML.
    """
    # Giả lập response có HTML
    full_response = "<div class='medical-response'><p>Hệ thống đang phân tích <b>triệu chứng</b> của bạn...</p></div>"
    
    async def generator():
        # FIX (Vấp ngã 2): Dùng buffer để đảm bảo không yield khi đang ở giữa thẻ HTML
        buffer = ""
        in_tag = False
        for char in full_response:
            buffer += char
            if char == '<':
                in_tag = True
            elif char == '>':
                in_tag = False
            
            # Nếu không ở trong tag, hoặc vừa đóng tag, thì mới yield
            if not in_tag:
                yield buffer
                buffer = ""
                await asyncio.sleep(0.02)
        
        if buffer:
            yield buffer
            
    return StreamingResponse(generator(), media_type="text/event-stream")

@app.get("/test-search")
async def test_search(q: str):
    """Endpoint để test nhanh Tavily search."""
    if not q:
        return {"error": "Query 'q' is required"}
    
    logger.info(f"Tavily search triggered: {q}", extra={"event_type": "SEARCH"})
    results = await tavily_service.search(q)
    return results

if __name__ == "__main__":
    uvicorn.run("backend.app.app:app", host="0.0.0.0", port=8000, reload=True)

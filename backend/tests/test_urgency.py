import pytest
from backend.services.medical_service import MedicalService

@pytest.mark.asyncio
async def test_high_urgency():
    query = "Tôi bị khó thở và đau ngực dữ dội"
    result = await MedicalService.detect_medical_intent(query)
    assert result["urgency"] == "high"
    assert result["category"] == "emergency"

@pytest.mark.asyncio
async def test_medium_urgency():
    query = "Tôi muốn mua thuốc giảm đau Panadol"
    result = await MedicalService.detect_medical_intent(query)
    assert result["urgency"] == "medium"
    assert result["category"] == "medication"

@pytest.mark.asyncio
async def test_low_urgency():
    query = "Ăn gì để giảm cân?"
    result = await MedicalService.detect_medical_intent(query)
    assert result["urgency"] == "low"
    assert result["category"] in ["nutrition", "general_health"]

@pytest.mark.asyncio
async def test_false_alarm_urgency():
    query = "Bệnh viện cấp cứu gần nhất ở đâu?"
    result = await MedicalService.detect_medical_intent(query)
    # Không phải High vì đây là câu hỏi thông tin
    assert result["urgency"] != "high"

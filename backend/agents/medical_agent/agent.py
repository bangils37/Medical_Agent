from backend.agents.base import SubAgent, HouseholdState
from backend.agents.decorators import agent
import logging

logger = logging.getLogger(__name__)

@agent(name="medical_agent")
class MedicalAgent(SubAgent):
    """
    Medical Agent - Chuyên gia y tế của chúng ta.
    Kế thừa SubAgent để chuẩn bị cho kiến trúc Graph sau này.
    """
    
    def __init__(self):
        super().__init__(name="medical_agent")
        self.include_in_graph = True

    async def arun(self, state: HouseholdState) -> dict:
        """
        Tạm thời wrap logic cũ hoặc trả về placeholder.
        """
        logger.info(f"MedicalAgent is processing: {state.user_input}")
        # TODO: Sẽ migrate logic từ MedicalService sang đây ở commit sau
        return {"result": f"MedicalAgent nhận được: {state.user_input}"}

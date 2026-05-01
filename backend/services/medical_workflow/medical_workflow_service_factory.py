import logging
from typing import Optional

from backend.services.medical_workflow.abstract_medical_workflow_service import AbstractMedicalWorkflowService
from backend.services.medical_workflow.api_medical_workflow_service import APIMedicalWorkflowService
from backend.services.medical_workflow.fallback_medical_workflow_service import FallbackMedicalWorkflowService

logger = logging.getLogger(__name__)

class MedicalWorkflowServiceFactory:
    """
    Factory class to create the appropriate MedicalWorkflowService implementation.
    This allows for switching between API and fallback implementations.
    """
    
    _api_service: Optional[APIMedicalWorkflowService] = None
    _fallback_service: Optional[FallbackMedicalWorkflowService] = None
    
    @classmethod
    def get_api_service(cls) -> APIMedicalWorkflowService:
        """Get the API implementation of MedicalWorkflowService"""
        from backend.services.dependencies import get_api_medical_workflow_service
        return get_api_medical_workflow_service()
    
    @classmethod
    def get_fallback_service(cls) -> FallbackMedicalWorkflowService:
        """Get the fallback implementation of MedicalWorkflowService"""
        if cls._fallback_service is None:
            cls._fallback_service = FallbackMedicalWorkflowService()
        return cls._fallback_service
    
    @classmethod
    def create_service(cls, use_fallback: bool = False) -> AbstractMedicalWorkflowService:
        """
        Create the appropriate MedicalWorkflowService implementation.
        
        Args:
            use_fallback: If True, use the fallback implementation regardless of API availability.
                         If False, try to use the API implementation first.
        
        Returns:
            An implementation of AbstractMedicalWorkflowService
        """
        if use_fallback:
            logger.info("Using fallback implementation of MedicalWorkflowService")
            return cls.get_fallback_service()
        else:
            logger.info("Using API implementation of MedicalWorkflowService")
            return cls.get_api_service()


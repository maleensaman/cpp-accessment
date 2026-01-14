from functools import lru_cache

from app.config import Settings
from app.config import get_settings as config_get_settings
from app.services.analysis_service import AnalysisService
from app.services.llm_service import LLMService


@lru_cache
def get_llm_service() -> LLMService:
    """Get cached LLM service instance."""
    settings = config_get_settings()
    return LLMService(settings)


@lru_cache
def get_analysis_service() -> AnalysisService:
    """Get cached analysis service instance."""
    settings = config_get_settings()
    llm_service = get_llm_service()
    return AnalysisService(llm_service, settings)


def get_settings() -> Settings:
    """Get settings instance for FastAPI dependency injection."""
    return config_get_settings()

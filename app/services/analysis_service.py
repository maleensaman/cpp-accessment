"""
Analysis Service - Core business logic.
Orchestrates the analysis process, separating concerns from AI and API layers.
"""

import logging
import time
from typing import Any

from app.config import Settings
from app.models.schemas import (
    AnalysisMetadata,
    AnalysisRequest,
    AnalysisResponse,
    KeyPoint,
    NextAction,
)
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class AnalysisService:
    """
    Service for performing analysis on structured data and notes.
    Acts as the orchestration layer between API and LLM service.
    """

    def __init__(self, llm_service: LLMService, settings: Settings):
        self.llm_service = llm_service
        self.settings = settings

    async def analyze_data(self, request: AnalysisRequest) -> AnalysisResponse:
        logger.info("Starting analysis")
        start_time = time.time()

        try:
            llm_response, tokens_used = await self.llm_service.analyze(
                structured_data=request.structured_data,
                notes=request.notes,
                context=request.context,
            )

            processing_time_ms = (time.time() - start_time) * 1000

            response = self._build_response(
                llm_response=llm_response,
                processing_time_ms=processing_time_ms,
                tokens_used=tokens_used,
            )

            logger.info(f"Analysis completed in {processing_time_ms:.2f}ms")
            return response

        except Exception as e:
            logger.error(f"Analysis failed: {e}", exc_info=True)
            raise

    def _build_response(
        self, llm_response: dict[str, Any], processing_time_ms: float, tokens_used: int
    ) -> AnalysisResponse:
        """
        Build the final AnalysisResponse from LLM output.
        Performs data transformation and validation.
        """
        key_points = [
            KeyPoint(
                point=kp.get("point", ""),
                category=kp.get("category"),
                importance=kp.get("importance"),
            )
            for kp in llm_response.get("key_points", [])
        ]

        next_actions = [
            NextAction(
                action=action.get("action", ""),
                priority=action.get("priority"),
                deadline=action.get("deadline"),
            )
            for action in llm_response.get("next_actions", [])
        ]

        metadata = AnalysisMetadata(
            model_version=self.settings.llm_model,
            confidence_score=llm_response.get("confidence_score", 0.5),
            processing_time_ms=processing_time_ms,
            tokens_used=tokens_used,
        )

        response = AnalysisResponse(
            summary=llm_response.get("summary", ""),
            key_points=key_points,
            next_actions=next_actions,
            metadata=metadata,
        )

        self._log_quality_metrics(response)

        return response

    def _log_quality_metrics(self, response: AnalysisResponse):
        """
        Log quality metrics for monitoring and evaluation.
        This helps track output quality over time.
        """
        metrics = {
            "confidence_score": response.metadata.confidence_score,
            "num_key_points": len(response.key_points),
            "num_next_actions": len(response.next_actions),
            "summary_length": len(response.summary),
            "processing_time_ms": response.metadata.processing_time_ms,
            "tokens_used": response.metadata.tokens_used,
        }

        logger.info(f"Quality metrics: {metrics}")

        if response.metadata.confidence_score < 0.5:
            logger.warning(f"Low confidence score: {response.metadata.confidence_score}")

        if len(response.key_points) == 0:
            logger.warning("No key points generated")

        if len(response.next_actions) == 0:
            logger.warning("No next actions generated")

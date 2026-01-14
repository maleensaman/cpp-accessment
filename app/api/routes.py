import logging

from anthropic import APIError, APITimeoutError
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_analysis_service, get_settings
from app.models.schemas import AnalysisRequest, AnalysisResponse, ErrorResponse, HealthResponse
from app.services.analysis_service import AnalysisService

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid request"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
        504: {"model": ErrorResponse, "description": "LLM timeout"},
    },
    summary="Analyze structured data and notes",
    description="Analyzes structured business data and free-text notes to generate: Concise summary, Key extracted insights, Suggested next actions, Metadata including confidence score",
)
async def analyze(
    request: AnalysisRequest, analysis_service: AnalysisService = Depends(get_analysis_service)
) -> AnalysisResponse:
    """
    Main analysis endpoint.
    Accepts structured data and notes, returns AI-generated insights.
    """
    try:
        logger.info("Received analysis request")
        logger.debug(f"Request: {request.model_dump_json()}")

        response = await analysis_service.analyze_data(request)

        logger.info("Analysis request completed successfully")
        return response

    except APITimeoutError as e:
        logger.error(f"LLM timeout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail={
                "error": "timeout",
                "message": "LLM request timed out. Please try again.",
                "detail": str(e),
            },
        ) from e

    except APIError as e:
        logger.error(f"LLM API error: {e}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": "llm_error",
                "message": "Error communicating with LLM service",
                "detail": str(e),
            },
        ) from e

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "validation_error",
                "message": "Invalid data format",
                "detail": str(e),
            },
        ) from e

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "internal_error",
                "message": "An unexpected error occurred",
                "detail": str(e) if logger.level <= logging.DEBUG else None,
            },
        ) from e


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check endpoint",
    description="Check if the service and LLM are available",
)
async def health_check(
    analysis_service: AnalysisService = Depends(get_analysis_service),
    settings=Depends(get_settings),
) -> HealthResponse:
    """
    Health check endpoint.
    Tests service availability and LLM connectivity.
    """
    try:
        llm_available = await analysis_service.llm_service.health_check()

        return HealthResponse(
            status="healthy" if llm_available else "degraded",
            version=settings.app_version,
            llm_available=llm_available,
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(status="unhealthy", version=settings.app_version, llm_available=False)


@router.get("/", summary="API information", description="Get basic API information")
async def root(settings=Depends(get_settings)):
    """Root endpoint with API information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": "AI-powered Smart Summary & Insight Service",
        "endpoints": {"analyze": "/api/v1/analyze", "health": "/api/v1/health", "docs": "/docs"},
    }

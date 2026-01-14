"""
Data models and schemas for the API.
"""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalysisRequest(BaseModel):
    """
    Request model for the /analyze endpoint.
    Accepts structured data and free-text notes for analysis.
    """

    structured_data: dict[str, Any] = Field(
        description="Structured JSON data (e.g., customer info, events, metadata)",
        json_schema_extra={
            "example": {
                "customer_id": "CUST-12345",
                "customer_name": "Acme Corp",
                "total_orders": 45,
                "revenue": 125000,
                "last_interaction": "2026-01-13",
            }
        },
    )

    notes: str | list[str] = Field(
        description="Free-text notes (single string or array of strings)",
        json_schema_extra={
            "example": [
                "Customer expressed interest in enterprise plan",
                "Follow-up call scheduled for next week",
                "Mentioned they're expanding to 3 new locations",
            ]
        },
    )

    context: str | None = Field(
        default=None,
        description="Optional additional context for the analysis",
        json_schema_extra={"example": "This is a high-value customer in the healthcare industry"},
    )

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, v):
        """Ensure notes is always a list of strings."""
        if isinstance(v, str):
            return [v]
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "structured_data": {
                    "customer_id": "CUST-12345",
                    "customer_name": "Acme Corp",
                    "total_orders": 45,
                    "revenue": 125000,
                    "last_interaction": "2026-01-13",
                },
                "notes": [
                    "Customer expressed interest in enterprise plan",
                    "Follow-up call scheduled for next week",
                ],
                "context": "High-value customer in healthcare industry",
            }
        }
    )


class KeyPoint(BaseModel):
    """Individual key point extracted from the analysis."""

    point: str = Field(description="The key point or insight")
    category: str | None = Field(default=None, description="Category of the insight")
    importance: str | None = Field(default=None, description="Importance level (high, medium, low)")


class NextAction(BaseModel):
    """Suggested next action item."""

    action: str = Field(description="The suggested action")
    priority: str | None = Field(default=None, description="Priority level (high, medium, low)")
    deadline: str | None = Field(default=None, description="Suggested deadline or timeframe")


class AnalysisMetadata(BaseModel):
    """Metadata about the analysis."""

    model_config = {"protected_namespaces": ()}

    model_version: str = Field(description="LLM model used for analysis")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Confidence score (0-1)")
    processing_time_ms: float = Field(description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    tokens_used: int | None = Field(default=None, description="Number of tokens used")


class AnalysisResponse(BaseModel):
    """
    Response model for the /analyze endpoint.
    Contains AI-generated summary, insights, and metadata.
    """

    summary: str = Field(description="AI-generated concise summary")
    key_points: list[KeyPoint] = Field(description="Extracted key points and insights")
    next_actions: list[NextAction] = Field(description="Suggested next actions")
    metadata: AnalysisMetadata = Field(description="Metadata about the analysis")
    raw_analysis: str | None = Field(default=None, description="Raw LLM response (for debugging)")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "summary": "Acme Corp is a high-value customer with 45 orders and $125k revenue, showing strong interest in enterprise upgrade.",
                "key_points": [
                    {
                        "point": "Customer has consistent order history with high revenue",
                        "category": "business_health",
                        "importance": "high",
                    },
                    {
                        "point": "Expressed interest in enterprise plan upgrade",
                        "category": "opportunity",
                        "importance": "high",
                    },
                ],
                "next_actions": [
                    {
                        "action": "Prepare enterprise plan proposal",
                        "priority": "high",
                        "deadline": "Before follow-up call next week",
                    }
                ],
                "metadata": {
                    "model_version": "claude-sonnet-4-5",
                    "confidence_score": 0.92,
                    "processing_time_ms": 1250.5,
                    "timestamp": "2026-01-13T10:30:00Z",
                    "tokens_used": 450,
                },
            }
        }
    )


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    detail: str | None = Field(default=None, description="Additional error details")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(description="Service status")
    version: str = Field(description="API version")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    llm_available: bool = Field(description="Whether LLM service is available")

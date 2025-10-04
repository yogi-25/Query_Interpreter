"""Pydantic models for API response outputs."""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any


class ExtractedEntity(BaseModel):
    """Represents an entity extracted from user query."""
    
    term: str = Field(
        ...,
        description="Original term from query"
    )
    
    category: str = Field(
        ...,
        description="Entity category (device_model, network_type, region, etc.)"
    )
    
    column_match: Optional[str] = Field(
        default=None,
        description="Schema column this entity maps to"
    )
    
    match_type: str = Field(
        default="unknown",
        description="Type of match: exact, contains, fuzzy, unknown"
    )
    
    extraction_confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Confidence in entity extraction (0-1)"
    )


class AmbiguityResult(BaseModel):
    """Result of ambiguity detection."""
    
    detected: bool = Field(
        ...,
        description="Whether ambiguity was detected"
    )
    
    pattern_name: Optional[str] = Field(
        default=None,
        description="Name of ambiguity pattern matched"
    )
    
    question: Optional[str] = Field(
        default=None,
        description="Clarification question to ask user"
    )
    
    options: List[str] = Field(
        default_factory=list,
        description="Clarification options for user to choose from"
    )


class ReasoningStep(BaseModel):
    """Single step in ReAct reasoning trace."""
    
    step: int = Field(
        ...,
        description="Step number in reasoning sequence"
    )
    
    phase: str = Field(
        ...,
        description="Reasoning phase: THINK, ACT, OBSERVE, REFINE"
    )
    
    action: str = Field(
        ...,
        description="Action taken in this step"
    )
    
    result: str = Field(
        ...,
        description="Result or observation from this step"
    )


class QueryInterpretationResponse(BaseModel):
    """Response model for query interpretation."""
    
    interpreted_intent: str = Field(
        ...,
        description="Human-readable description of interpreted intent",
        examples=["Retrieve list of customers using iPhone devices"]
    )
    
    filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Key-value pairs for WHERE clause conditions",
        examples=[{"device_model": ["iPhone", "iPhone 16"], "region": "California"}]
    )
    
    selected_columns: List[str] = Field(
        default_factory=list,
        description="Columns to retrieve/display",
        examples=[["customer_id", "device_model", "region"]]
    )
    
    aggregation_type: Optional[str] = Field(
        default=None,
        description="Aggregation operation: COUNT, SUM, AVG, MIN, MAX, GROUP_BY, COUNT_PERCENTAGE"
    )
    
    group_by_columns: List[str] = Field(
        default_factory=list,
        description="Columns for GROUP BY clause"
    )
    
    ambiguity_detected: bool = Field(
        ...,
        description="Flag indicating if ambiguity was detected"
    )
    
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score (0-1) for interpretation"
    )
    
    clarification_question: Optional[str] = Field(
        default=None,
        description="Question for user if ambiguity detected"
    )
    
    clarification_options: List[str] = Field(
        default_factory=list,
        description="Specific choices for resolving ambiguity"
    )
    
    reasoning_trace: Optional[List[ReasoningStep]] = Field(
        default=None,
        description="Step-by-step reasoning log (verbose mode only)"
    )
    
    original_query: str = Field(
        ...,
        description="Echo of input query for downstream reference"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "interpreted_intent": "Retrieve list of customers using iPhone devices in California",
                "filters": {
                    "device_model": ["iPhone", "iPhone 16", "iPhone 16 Pro"],
                    "region": "California"
                },
                "selected_columns": ["customer_id", "device_model", "region"],
                "aggregation_type": None,
                "group_by_columns": [],
                "ambiguity_detected": False,
                "confidence": 0.93,
                "clarification_question": None,
                "clarification_options": [],
                "reasoning_trace": None,
                "original_query": "Give me list of iPhone users in California"
            }
        }


class ConversationHistoryResponse(BaseModel):
    """Response model for conversation history retrieval."""
    
    session_id: str = Field(
        ...,
        description="Session identifier"
    )
    
    queries: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of queries and interpretations in session"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "sess_12345",
                "queries": [
                    {
                        "timestamp": "2025-10-04T10:30:00Z",
                        "user_query": "How many 5G users?",
                        "interpretation": {
                            "filters": {"network_type": "5G"},
                            "aggregation_type": "COUNT",
                            "confidence": 0.88
                        }
                    }
                ]
            }
        }


class HealthCheckResponse(BaseModel):
    """Response model for health check endpoint."""
    
    status: str = Field(
        ...,
        description="Service status: healthy, degraded, unhealthy"
    )
    
    version: str = Field(
        default="1.0.0",
        description="API version"
    )
    
    llm_provider: Optional[str] = Field(
        default=None,
        description="Configured LLM provider"
    )
    
    database: str = Field(
        default="unknown",
        description="Database connection status"
    )
    
    uptime_seconds: Optional[int] = Field(
        default=None,
        description="Server uptime in seconds"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "llm_provider": "openai",
                "database": "connected",
                "uptime_seconds": 86400
            }
        }

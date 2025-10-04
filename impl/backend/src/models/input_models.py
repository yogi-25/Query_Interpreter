"""Pydantic models for API request inputs."""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any


class QueryInterpretationRequest(BaseModel):
    """Request model for query interpretation endpoint."""
    
    user_query: str = Field(
        ...,
        description="Natural language query from user",
        min_length=1,
        examples=["Give me list of iPhone users", "How many customers have 5G plans?"]
    )
    
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Schema and metadata context",
        examples=[{
            "available_columns": ["customer_id", "device_model", "network_type", "region"],
            "table_names": ["customers", "devices"],
            "data_types": {"customer_id": "string", "device_model": "string"},
            "sample_values": {"device_model": ["iPhone", "Samsung Galaxy S24"]},
            "column_descriptions": {"device_model": "Mobile device model name"}
        }]
    )
    
    agent_response: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Previous agent outputs or intermediate results",
        examples=[{"previous_result_count": 1250, "previous_filters": {"network_type": "5G"}}]
    )
    
    conversation_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Past queries and interpretations in current session",
        examples=[[{
            "query": "How many 5G users?",
            "interpretation": {"filters": {"network_type": "5G"}, "aggregation_type": "COUNT"}
        }]]
    )
    
    verbose: bool = Field(
        default=False,
        description="Return reasoning trace for debugging"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "user_query": "Give me list of iPhone users in California",
                "context": {
                    "available_columns": ["customer_id", "device_model", "network_type", "region"],
                    "table_names": ["customers"]
                },
                "agent_response": None,
                "conversation_history": [],
                "verbose": False
            }
        }


class ClarificationRequest(BaseModel):
    """Request model for clarification response endpoint."""
    
    original_query: str = Field(
        ...,
        description="Original ambiguous query",
        min_length=1
    )
    
    clarification_choice: str = Field(
        ...,
        description="User's selected clarification option",
        examples=["(a) Region/Location", "(b) Device Type/Model"]
    )
    
    session_id: str = Field(
        ...,
        description="Session identifier for conversation context"
    )
    
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Schema and metadata context"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "original_query": "Show me 5G users",
                "clarification_choice": "(a) Region/Location",
                "session_id": "sess_12345",
                "context": {
                    "available_columns": ["customer_id", "network_type", "region"]
                }
            }
        }

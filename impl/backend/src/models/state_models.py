"""Pydantic models for LangGraph state management."""
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from src.models.output_models import ExtractedEntity, ReasoningStep


class ReActState(BaseModel):
    """State model for ReAct reasoning loop in LangGraph.
    
    This state is passed between nodes (Think, Act, Observe, Refine)
    in the LangGraph state graph.
    """
    
    # Input fields
    query: str = Field(
        ...,
        description="User's natural language query"
    )
    
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Schema and metadata context"
    )
    
    agent_response: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Previous agent outputs"
    )
    
    conversation_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Past queries and interpretations"
    )
    
    verbose: bool = Field(
        default=False,
        description="Enable reasoning trace logging"
    )
    
    # Extracted information (populated by Think node)
    extracted_entities: List[ExtractedEntity] = Field(
        default_factory=list,
        description="Entities extracted from query"
    )
    
    query_intent: str = Field(
        default="unknown",
        description="Classified intent: list, count, filter, compare, aggregate, unknown"
    )
    
    # Schema validation results (populated by Act node)
    schema_matches: Dict[str, Any] = Field(
        default_factory=dict,
        description="Mapping of entities to schema columns"
    )
    
    validated_filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Validated filter conditions"
    )
    
    validated_columns: List[str] = Field(
        default_factory=list,
        description="Validated column selections"
    )
    
    # Confidence and ambiguity (populated by Observe node)
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Interpretation confidence score (0-1)"
    )
    
    ambiguity_detected: bool = Field(
        default=False,
        description="Whether ambiguity was detected"
    )
    
    ambiguity_pattern: Optional[str] = Field(
        default=None,
        description="Type of ambiguity detected"
    )
    
    clarification_question: Optional[str] = Field(
        default=None,
        description="Generated clarification question"
    )
    
    clarification_options: List[str] = Field(
        default_factory=list,
        description="Options for resolving ambiguity"
    )
    
    # Interpretation results (populated by Refine node)
    interpreted_intent: str = Field(
        default="",
        description="Human-readable interpretation"
    )
    
    filters: Dict[str, Any] = Field(
        default_factory=dict,
        description="Final filter conditions"
    )
    
    selected_columns: List[str] = Field(
        default_factory=list,
        description="Final column selections"
    )
    
    aggregation_type: Optional[str] = Field(
        default=None,
        description="Aggregation operation if applicable"
    )
    
    group_by_columns: List[str] = Field(
        default_factory=list,
        description="Grouping columns if applicable"
    )
    
    # Reasoning trace
    reasoning_trace: List[ReasoningStep] = Field(
        default_factory=list,
        description="Step-by-step reasoning log"
    )
    
    # Control flow
    iteration_count: int = Field(
        default=0,
        description="Number of ReAct loop iterations"
    )
    
    max_iterations: int = Field(
        default=3,
        description="Maximum allowed iterations"
    )
    
    should_clarify: bool = Field(
        default=False,
        description="Flag to trigger clarification flow"
    )
    
    is_complete: bool = Field(
        default=False,
        description="Flag indicating interpretation is complete"
    )

    class Config:
        """Pydantic configuration."""
        arbitrary_types_allowed = True  # Allow custom types if needed

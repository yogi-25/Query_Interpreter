"""Ambiguity detection for query interpretation."""
from typing import Optional, Callable
from src.models.state_models import ReActState
from src.models.output_models import AmbiguityResult
from src.utils.logger import logger


class AmbiguityDetector:
    """Detects ambiguous queries and identifies patterns."""

    def __init__(self):
        """Initialize ambiguity detector."""
        self.patterns = self._define_patterns()
        logger.info(f"Initialized AmbiguityDetector with {len(self.patterns)} patterns")

    def _define_patterns(self) -> list:
        """Define ambiguity detection patterns.
        
        Returns:
            List of ambiguity pattern definitions
        """
        return [
            {
                "name": "missing_dimension",
                "condition": self._check_missing_dimension,
                "question": "Would you like to see {entity} users grouped by:",
                "options": [
                    "(a) Region/Location",
                    "(b) Device Type/Model",
                    "(c) Plan Category",
                    "(d) All {entity} users (no grouping)"
                ]
            },
            {
                "name": "unclear_timeframe",
                "condition": self._check_unclear_timeframe,
                "question": "What time period would you like to analyze:",
                "options": [
                    "(a) Last 7 days",
                    "(b) Last 30 days",
                    "(c) Last 90 days",
                    "(d) Custom date range"
                ]
            },
            {
                "name": "device_plan_confusion",
                "condition": self._check_device_plan_confusion,
                "question": "Do you mean:",
                "options": [
                    "(a) Users with 5G network connectivity",
                    "(b) Users with 5G-capable devices",
                    "(c) Users on 5G plans"
                ]
            }
        ]

    def detect_ambiguity(self, state: ReActState) -> AmbiguityResult:
        """Check if query matches any ambiguity pattern.
        
        Args:
            state: ReAct state with query and entities
            
        Returns:
            AmbiguityResult indicating if ambiguity was detected
        """
        logger.debug("Checking for ambiguity patterns")
        
        # Check each pattern
        for pattern in self.patterns:
            if pattern["condition"](state):
                logger.info(f"Ambiguity detected: {pattern['name']}")
                
                # Extract entity name for question formatting
                entity_name = self._extract_entity_name(state)
                
                return AmbiguityResult(
                    detected=True,
                    pattern_name=pattern["name"],
                    question=pattern["question"].format(entity=entity_name),
                    options=[
                        opt.format(entity=entity_name) for opt in pattern["options"]
                    ]
                )
        
        logger.debug("No ambiguity detected")
        return AmbiguityResult(detected=False)

    def _check_missing_dimension(self, state: ReActState) -> bool:
        """Check if query is missing grouping dimension.
        
        Pattern: User requests data without specifying grouping
        Example: "Show me 5G users" (no region, device, or plan specified)
        
        Args:
            state: ReAct state
            
        Returns:
            True if pattern matches
        """
        # Check if query intent is list or count
        if state.query_intent not in ["list", "count"]:
            return False
        
        # Check if only 1 filter (network type) and no grouping
        if len(state.validated_filters) == 1:
            # Check if the single filter is network_type
            if "network_type" in state.validated_filters:
                # Check confidence is low
                if state.confidence < 0.7:
                    return True
        
        return False

    def _check_unclear_timeframe(self, state: ReActState) -> bool:
        """Check if query has unclear time reference.
        
        Pattern: Query mentions "recent", "new", "latest" without specific dates
        
        Args:
            state: ReAct state
            
        Returns:
            True if pattern matches
        """
        query_lower = state.query.lower()
        
        # Check for time-related terms
        time_terms = ["recent", "new", "latest", "current", "this"]
        has_time_term = any(term in query_lower for term in time_terms)
        
        # Check if no timestamp filter exists
        has_timestamp = "timestamp" in state.validated_filters or "date" in state.validated_filters
        
        return has_time_term and not has_timestamp

    def _check_device_plan_confusion(self, state: ReActState) -> bool:
        """Check if query has device vs plan confusion.
        
        Pattern: Query mentions "5G" which could mean network, device capability, or plan
        
        Args:
            state: ReAct state
            
        Returns:
            True if pattern matches
        """
        query_lower = state.query.lower()
        
        # Check if query mentions 5G
        if "5g" not in query_lower:
            return False
        
        # Check if confidence is low
        if state.confidence >= 0.7:
            return False
        
        # Check if no specific filter for network_type, device_model, or plan_type
        has_specific_filter = any(
            col in state.validated_filters
            for col in ["network_type", "device_model", "plan_type"]
        )
        
        return not has_specific_filter

    def _extract_entity_name(self, state: ReActState) -> str:
        """Extract primary entity name from state.
        
        Args:
            state: ReAct state
            
        Returns:
            Entity name or "data"
        """
        if state.extracted_entities:
            # Return first entity term
            return state.extracted_entities[0].term
        
        # Check filters for entity name
        if "network_type" in state.validated_filters:
            value = state.validated_filters["network_type"]
            if isinstance(value, str):
                return value
            elif isinstance(value, list) and value:
                return value[0]
        
        return "data"

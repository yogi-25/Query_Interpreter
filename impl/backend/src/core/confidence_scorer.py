"""Confidence scoring for query interpretations."""
from typing import List, Dict, Any
from src.models.state_models import ReActState
from src.models.output_models import ExtractedEntity
from src.utils.logger import logger


class ConfidenceScorer:
    """Calculates interpretation confidence based on multiple factors."""

    # Weight distribution: 0.4 schema + 0.3 entity + 0.3 intent
    SCHEMA_WEIGHT = 0.4
    ENTITY_WEIGHT = 0.3
    INTENT_WEIGHT = 0.3

    def __init__(self):
        """Initialize confidence scorer."""
        logger.info("Initialized ConfidenceScorer")

    def calculate_confidence(self, state: ReActState) -> float:
        """Calculate overall confidence score (0-1).
        
        Args:
            state: ReAct state containing entities, intent, schema matches
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        logger.debug("Calculating confidence score")
        
        # Factor 1: Schema match quality (weight: 0.4)
        schema_score = self._schema_match_score(state)
        
        # Factor 2: Entity clarity (weight: 0.3)
        entity_score = self._entity_clarity_score(state)
        
        # Factor 3: Intent clarity (weight: 0.3)
        intent_score = self._intent_clarity_score(state)
        
        # Weighted sum
        confidence = (
            schema_score * self.SCHEMA_WEIGHT +
            entity_score * self.ENTITY_WEIGHT +
            intent_score * self.INTENT_WEIGHT
        )
        
        # Detect ambiguity automatically based on query characteristics
        is_ambiguous = self._detect_ambiguity(state)
        
        # Apply ambiguity penalty if detected (either from state or auto-detected)
        # This reduces confidence by 40% to trigger clarification flow
        if state.ambiguity_detected or is_ambiguous:
            confidence *= 0.6  # Reduce by 40%
            logger.debug(f"Ambiguity penalty applied: {confidence:.2f}")
        
        # Round to 2 decimal places
        confidence = round(confidence, 2)
        
        logger.debug(
            f"Confidence breakdown: schema={schema_score:.2f}, "
            f"entity={entity_score:.2f}, intent={intent_score:.2f}, "
            f"total={confidence:.2f}"
        )
        
        return confidence

    def _schema_match_score(self, state: ReActState) -> float:
        """Score based on how well entities map to schema columns.
        
        Args:
            state: ReAct state
            
        Returns:
            Schema match score (0-1)
        """
        if not state.extracted_entities:
            # No entities = neutral score
            return 0.5
        
        total_entities = len(state.extracted_entities)
        matched_entities = sum(
            1 for entity in state.extracted_entities
            if entity.column_match and entity.match_type == "exact"
        )
        
        if total_entities == 0:
            return 0.5
        
        match_ratio = matched_entities / total_entities
        
        # Bonus for exact matches vs fuzzy matches
        exact_matches = sum(
            1 for entity in state.extracted_entities
            if entity.match_type == "exact"
        )
        exact_ratio = exact_matches / total_entities
        
        # Combine match ratio and exact match ratio
        score = 0.7 * match_ratio + 0.3 * exact_ratio
        
        return min(1.0, score)  # Cap at 1.0

    def _entity_clarity_score(self, state: ReActState) -> float:
        """Score based on entity extraction confidence.
        
        Args:
            state: ReAct state
            
        Returns:
            Entity clarity score (0-1)
        """
        if not state.extracted_entities:
            # No entities = neutral score for entity-less queries
            return 0.6
        
        # Average entity extraction confidence
        avg_entity_confidence = sum(
            entity.extraction_confidence
            for entity in state.extracted_entities
        ) / len(state.extracted_entities)
        
        return avg_entity_confidence

    def _intent_clarity_score(self, state: ReActState) -> float:
        """Score based on query intent classification confidence.
        
        Args:
            state: ReAct state
            
        Returns:
            Intent clarity score (0-1)
        """
        intent_confidence_map = {
            "list": 0.9,      # Very clear ("give me list")
            "count": 0.9,     # Very clear ("how many")
            "filter": 0.85,   # Clear ("show me X in Y")
            "compare": 0.8,   # Moderately clear
            "aggregate": 0.75, # May need clarification
            "unknown": 0.3    # Unclear intent
        }
        
        return intent_confidence_map.get(state.query_intent, 0.5)

    def _detect_ambiguity(self, state: ReActState) -> bool:
        """Detect ambiguity automatically based on query characteristics.
        
        Args:
            state: ReAct state
            
        Returns:
            True if query appears ambiguous
        """
        # Pattern 1: List query with only 1 entity (missing grouping dimension)
        if state.query_intent == "list" and len(state.extracted_entities) == 1:
            # Single entity list queries are ambiguous (e.g., "Show me 5G users")
            # Missing: by region? by device? by plan?
            logger.debug("Ambiguity detected: list query with single entity")
            return True
        
        # Pattern 2: Very few entities extracted (< 2) for non-count queries
        if len(state.extracted_entities) < 2 and state.query_intent not in ["count", "aggregate"]:
            logger.debug("Ambiguity detected: insufficient entities for query intent")
            return True
        
        # Pattern 3: Unknown or unclear intent
        if state.query_intent in ["unknown", "unclear", None]:
            logger.debug("Ambiguity detected: unclear query intent")
            return True
        
        return False

    def get_confidence_level(self, confidence: float) -> str:
        """Get human-readable confidence level.
        
        Args:
            confidence: Confidence score (0-1)
            
        Returns:
            Confidence level: "high", "medium", or "low"
        """
        if confidence >= 0.8:
            return "high"
        elif confidence >= 0.6:
            return "medium"
        else:
            return "low"

    def should_clarify(self, confidence: float, ambiguity_threshold: float = 0.6) -> bool:
        """Determine if clarification is needed.
        
        Args:
            confidence: Confidence score
            ambiguity_threshold: Threshold for triggering clarification
            
        Returns:
            True if clarification should be requested
        """
        return confidence < ambiguity_threshold

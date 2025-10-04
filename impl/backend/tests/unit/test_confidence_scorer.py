"""Unit tests for ConfidenceScorer."""
import pytest
from src.core.confidence_scorer import ConfidenceScorer
from src.models.state_models import ReActState
from src.models.output_models import ExtractedEntity


class TestConfidenceScorer:
    """Test cases for confidence scoring."""

    def setup_method(self):
        """Setup test fixtures."""
        self.scorer = ConfidenceScorer()

    def test_high_confidence_exact_matches(self):
        """Test confidence scoring for queries with exact schema matches."""
        state = ReActState(
            query="Give me list of iPhone users in California",
            extracted_entities=[
                ExtractedEntity(
                    term="iPhone",
                    category="device_model",
                    column_match="device_model",
                    match_type="exact",
                    extraction_confidence=0.95
                ),
                ExtractedEntity(
                    term="California",
                    category="region",
                    column_match="region",
                    match_type="exact",
                    extraction_confidence=0.98
                )
            ],
            query_intent="list",
            context={}
        )

        confidence = self.scorer.calculate_confidence(state)

        assert confidence >= 0.85, "High confidence expected for exact matches"
        assert confidence <= 1.0, "Confidence should not exceed 1.0"
        assert isinstance(confidence, float), "Confidence must be float"

    def test_low_confidence_ambiguous_query(self):
        """Test confidence scoring for ambiguous queries."""
        state = ReActState(
            query="Show me 5G users",
            extracted_entities=[
                ExtractedEntity(
                    term="5G",
                    category="network_type",
                    column_match="network_type",
                    match_type="exact",
                    extraction_confidence=0.9
                )
            ],
            query_intent="list",
            context={}
        )

        confidence = self.scorer.calculate_confidence(state)

        assert confidence < 0.7, "Low confidence expected for ambiguous query"
        assert confidence >= 0.0, "Confidence should not be negative"

    def test_no_entities_neutral_score(self):
        """Test confidence scoring for queries without entities."""
        state = ReActState(
            query="Count all",
            extracted_entities=[],
            query_intent="count",
            context={}
        )

        confidence = self.scorer.calculate_confidence(state)

        assert 0.4 <= confidence <= 0.7, "Neutral confidence for entity-less queries"

    def test_unknown_intent_low_score(self):
        """Test confidence scoring for unknown intent."""
        state = ReActState(
            query="What about this?",
            extracted_entities=[],
            query_intent="unknown",
            context={}
        )

        confidence = self.scorer.calculate_confidence(state)

        assert confidence < 0.5, "Low confidence for unknown intent"

    def test_confidence_level_classification(self):
        """Test confidence level classification."""
        assert self.scorer.get_confidence_level(0.9) == "high"
        assert self.scorer.get_confidence_level(0.7) == "medium"
        assert self.scorer.get_confidence_level(0.4) == "low"

    def test_should_clarify_threshold(self):
        """Test clarification threshold logic."""
        assert self.scorer.should_clarify(0.5, ambiguity_threshold=0.6) is True
        assert self.scorer.should_clarify(0.7, ambiguity_threshold=0.6) is False
        assert self.scorer.should_clarify(0.6, ambiguity_threshold=0.6) is False

    def test_schema_match_score_all_matched(self):
        """Test schema match scoring with all entities matched."""
        state = ReActState(
            query="Test query",
            extracted_entities=[
                ExtractedEntity(
                    term="iPhone",
                    category="device_model",
                    column_match="device_model",
                    match_type="exact",
                    extraction_confidence=0.9
                ),
                ExtractedEntity(
                    term="California",
                    category="region",
                    column_match="region",
                    match_type="exact",
                    extraction_confidence=0.9
                )
            ],
            query_intent="list",
            context={}
        )

        schema_score = self.scorer._schema_match_score(state)
        assert schema_score >= 0.9, "High schema match score expected"

    def test_entity_clarity_score_high_confidence(self):
        """Test entity clarity scoring with high confidence entities."""
        state = ReActState(
            query="Test query",
            extracted_entities=[
                ExtractedEntity(
                    term="iPhone",
                    category="device_model",
                    column_match="device_model",
                    match_type="exact",
                    extraction_confidence=0.95
                )
            ],
            query_intent="list",
            context={}
        )

        entity_score = self.scorer._entity_clarity_score(state)
        assert entity_score >= 0.9, "High entity clarity expected"

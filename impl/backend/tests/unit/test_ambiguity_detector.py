"""Unit tests for AmbiguityDetector."""
import pytest
from src.core.ambiguity_detector import AmbiguityDetector
from src.models.state_models import ReActState
from src.models.output_models import ExtractedEntity


class TestAmbiguityDetector:
    """Test cases for ambiguity detection."""

    def setup_method(self):
        """Setup test fixtures."""
        self.detector = AmbiguityDetector()

    def test_missing_dimension_pattern(self):
        """Test detection of missing dimension pattern."""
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
            validated_filters={"network_type": "5G"},
            confidence=0.5,
            context={}
        )

        result = self.detector.detect_ambiguity(state)

        assert result.detected is True, "Ambiguity should be detected"
        assert result.pattern_name == "missing_dimension"
        assert result.question is not None
        assert len(result.options) >= 2, "Should have multiple options"

    def test_unclear_timeframe_pattern(self):
        """Test detection of unclear timeframe pattern."""
        state = ReActState(
            query="Show me recent 5G users",
            extracted_entities=[],
            query_intent="list",
            validated_filters={},
            confidence=0.6,
            context={}
        )

        result = self.detector.detect_ambiguity(state)

        assert result.detected is True
        assert result.pattern_name == "unclear_timeframe"
        assert "time period" in result.question.lower()

    def test_device_plan_confusion_pattern(self):
        """Test detection of device vs plan confusion."""
        state = ReActState(
            query="Show me 5G users",
            extracted_entities=[],
            query_intent="list",
            validated_filters={},
            confidence=0.5,
            context={}
        )

        result = self.detector.detect_ambiguity(state)

        # Should detect either missing_dimension or device_plan_confusion
        assert result.detected is True
        assert result.pattern_name in ["missing_dimension", "device_plan_confusion"]

    def test_no_ambiguity_clear_query(self):
        """Test that clear queries don't trigger ambiguity."""
        state = ReActState(
            query="Give me list of iPhone users in California",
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
            validated_filters={"device_model": "iPhone", "region": "California"},
            confidence=0.9,
            context={}
        )

        result = self.detector.detect_ambiguity(state)

        assert result.detected is False, "No ambiguity should be detected for clear query"

    def test_extract_entity_name(self):
        """Test entity name extraction from state."""
        state = ReActState(
            query="Test",
            extracted_entities=[
                ExtractedEntity(
                    term="iPhone",
                    category="device_model",
                    column_match="device_model",
                    match_type="exact",
                    extraction_confidence=0.9
                )
            ],
            query_intent="list",
            context={}
        )

        entity_name = self.detector._extract_entity_name(state)
        assert entity_name == "iPhone"

    def test_extract_entity_name_from_filters(self):
        """Test entity name extraction from filters when no entities."""
        state = ReActState(
            query="Test",
            extracted_entities=[],
            query_intent="list",
            validated_filters={"network_type": "5G"},
            context={}
        )

        entity_name = self.detector._extract_entity_name(state)
        assert entity_name == "5G"

    def test_extract_entity_name_default(self):
        """Test default entity name when nothing available."""
        state = ReActState(
            query="Test",
            extracted_entities=[],
            query_intent="list",
            validated_filters={},
            context={}
        )

        entity_name = self.detector._extract_entity_name(state)
        assert entity_name == "data"

    def test_ambiguity_patterns_count(self):
        """Test that detector has expected number of patterns."""
        assert len(self.detector.patterns) == 3, "Should have 3 ambiguity patterns"

    def test_pattern_structure(self):
        """Test that patterns have required fields."""
        for pattern in self.detector.patterns:
            assert "name" in pattern
            assert "condition" in pattern
            assert "question" in pattern
            assert "options" in pattern
            assert callable(pattern["condition"])

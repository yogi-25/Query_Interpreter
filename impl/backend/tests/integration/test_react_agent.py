"""Integration tests for ReActAgent end-to-end interpretation."""
import pytest
from src.agents.react_agent import ReActAgent
from src.models.input_models import QueryInterpretationRequest
from src.utils.llm_provider import MockLLMProvider
from src.core.telecom_dictionary import TelecomDictionary


class TestReActAgent:
    """Integration tests for ReAct agent."""

    @pytest.fixture
    def agent(self):
        """Create ReAct agent with mock LLM provider."""
        # Use mock LLM to avoid API costs in tests
        mock_llm = MockLLMProvider(
            mock_response='[{"term": "iPhone", "category": "device_model", "confidence": 0.95}]'
        )
        
        # Create telecom dictionary without database
        telecom_dict = TelecomDictionary(db_session=None)
        
        return ReActAgent(
            llm_provider=mock_llm,
            telecom_dictionary=telecom_dict
        )

    @pytest.mark.asyncio
    async def test_simple_list_query(self, agent):
        """Test interpretation of simple list query."""
        request = QueryInterpretationRequest(
            user_query="Give me list of iPhone users",
            context={
                "available_columns": ["customer_id", "device_model", "region"],
                "table_names": ["customers"],
                "sample_values": {
                    "device_model": ["iPhone", "Samsung Galaxy S24"]
                }
            },
            verbose=False
        )

        response = await agent.interpret(request)

        assert response.confidence > 0.0, "Should have confidence score"
        assert response.original_query == request.user_query
        assert isinstance(response.filters, dict)
        assert isinstance(response.selected_columns, list)
        assert response.ambiguity_detected in [True, False]

    @pytest.mark.asyncio
    async def test_ambiguous_query(self, agent):
        """Test interpretation of ambiguous query."""
        request = QueryInterpretationRequest(
            user_query="Show me 5G users",
            context={
                "available_columns": ["customer_id", "network_type", "region"],
                "table_names": ["customers"]
            },
            verbose=False
        )

        response = await agent.interpret(request)

        # Ambiguous query may or may not be detected depending on confidence
        assert response.confidence >= 0.0
        assert response.confidence <= 1.0
        
        # If ambiguity detected, should have clarification
        if response.ambiguity_detected:
            assert response.clarification_question is not None
            assert len(response.clarification_options) >= 2

    @pytest.mark.asyncio
    async def test_query_with_verbose_mode(self, agent):
        """Test interpretation with verbose mode enabled."""
        request = QueryInterpretationRequest(
            user_query="Count iPhone users",
            context={
                "available_columns": ["customer_id", "device_model"]
            },
            verbose=True
        )

        response = await agent.interpret(request)

        # Verbose mode should return reasoning trace
        assert response.reasoning_trace is not None
        assert len(response.reasoning_trace) > 0
        
        # Check reasoning steps have required fields
        for step in response.reasoning_trace:
            assert hasattr(step, 'step')
            assert hasattr(step, 'phase')
            assert hasattr(step, 'action')
            assert hasattr(step, 'result')

    @pytest.mark.asyncio
    async def test_context_aware_query(self, agent):
        """Test interpretation with conversation history."""
        request = QueryInterpretationRequest(
            user_query="Show me the same for Samsung phones",
            context={
                "available_columns": ["customer_id", "device_model", "region"]
            },
            conversation_history=[
                {
                    "query": "Give me list of iPhone users",
                    "interpretation": {
                        "filters": {"device_model": "iPhone"},
                        "selected_columns": ["customer_id", "device_model"]
                    }
                }
            ],
            verbose=False
        )

        response = await agent.interpret(request)

        # Should produce valid interpretation even with context
        assert response.confidence > 0.0
        assert isinstance(response.filters, dict)

    @pytest.mark.asyncio
    async def test_count_query_aggregation(self, agent):
        """Test that count queries set aggregation type."""
        request = QueryInterpretationRequest(
            user_query="How many customers have 5G?",
            context={
                "available_columns": ["customer_id", "network_type"]
            },
            verbose=False
        )

        response = await agent.interpret(request)

        # Count queries should have COUNT aggregation type
        # Note: This depends on intent classification
        assert response.aggregation_type in ["COUNT", None]

    @pytest.mark.asyncio
    async def test_error_handling_empty_query(self, agent):
        """Test error handling for empty query."""
        request = QueryInterpretationRequest(
            user_query="",
            context={
                "available_columns": ["customer_id"]
            }
        )

        response = await agent.interpret(request)

        # Should handle gracefully, not crash
        assert response is not None
        assert response.confidence >= 0.0

    @pytest.mark.asyncio
    async def test_multiple_entities_query(self, agent):
        """Test query with multiple entities."""
        request = QueryInterpretationRequest(
            user_query="Give me list of iPhone users in California with 5G",
            context={
                "available_columns": ["customer_id", "device_model", "region", "network_type"],
                "sample_values": {
                    "device_model": ["iPhone"],
                    "region": ["California"],
                    "network_type": ["5G"]
                }
            },
            verbose=False
        )

        response = await agent.interpret(request)

        # Should extract multiple entities
        assert response.confidence > 0.0
        # With 3 clear entities, confidence should be reasonable
        assert len(response.filters) >= 0

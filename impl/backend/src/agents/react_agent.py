"""ReAct agent orchestrator for query interpretation."""
from typing import Dict, Any, Optional
from src.models.input_models import QueryInterpretationRequest
from src.models.output_models import QueryInterpretationResponse
from src.models.state_models import ReActState
from src.agents.reasoning_nodes import ReasoningNodes
from src.agents.state_graph import build_react_graph
from src.core.query_parser import QueryParser
from src.core.entity_extractor import EntityExtractor
from src.core.confidence_scorer import ConfidenceScorer
from src.core.ambiguity_detector import AmbiguityDetector
from src.core.clarification_generator import ClarificationGenerator
from src.core.schema_validator import SchemaValidator
from src.core.telecom_dictionary import TelecomDictionary
from src.utils.llm_provider import ILLMProvider
from src.utils.logger import logger


class ReActAgent:
    """Main orchestrator for ReAct reasoning and query interpretation."""

    def __init__(
        self,
        llm_provider: ILLMProvider,
        telecom_dictionary: Optional[TelecomDictionary] = None
    ):
        """Initialize ReAct agent.
        
        Args:
            llm_provider: LLM provider for entity extraction
            telecom_dictionary: Optional telecom dictionary
        """
        logger.info("Initializing ReActAgent")
        
        # Initialize core components
        self.query_parser = QueryParser()
        self.entity_extractor = EntityExtractor(llm_provider, telecom_dictionary)
        self.confidence_scorer = ConfidenceScorer()
        self.ambiguity_detector = AmbiguityDetector()
        self.clarification_generator = ClarificationGenerator()
        self.schema_validator = SchemaValidator()
        self.telecom_dictionary = telecom_dictionary or TelecomDictionary()
        
        # Initialize reasoning nodes
        self.reasoning_nodes = ReasoningNodes(
            query_parser=self.query_parser,
            entity_extractor=self.entity_extractor,
            confidence_scorer=self.confidence_scorer,
            ambiguity_detector=self.ambiguity_detector,
            clarification_generator=self.clarification_generator,
            schema_validator=self.schema_validator,
            telecom_dictionary=self.telecom_dictionary
        )
        
        # Build state graph
        self.state_graph = self._build_state_graph()
        
        logger.info("ReActAgent initialized successfully")

    def _build_state_graph(self):
        """Build LangGraph state graph with ReAct nodes.
        
        Returns:
            Compiled state graph
        """
        return build_react_graph(
            think_node=self.reasoning_nodes.think_node,
            act_node=self.reasoning_nodes.act_node,
            observe_node=self.reasoning_nodes.observe_node,
            refine_node=self.reasoning_nodes.refine_node,
            output_node=self.reasoning_nodes.output_node
        )

    async def interpret(self, request: QueryInterpretationRequest) -> QueryInterpretationResponse:
        """Main interpretation method.
        
        Args:
            request: Query interpretation request
            
        Returns:
            Query interpretation response
        """
        logger.info(f"Starting interpretation for query: {request.user_query[:100]}")
        
        try:
            # Create initial state
            initial_state = ReActState(
                query=request.user_query,
                context=request.context,
                agent_response=request.agent_response,
                conversation_history=request.conversation_history,
                verbose=request.verbose,
                iteration_count=0,
                max_iterations=3
            )
            
            # Invoke state graph
            final_state = await self.state_graph.ainvoke(initial_state)
            
            # Convert dict to ReActState if needed (LangGraph returns dict)
            if isinstance(final_state, dict):
                final_state = ReActState(**final_state)
            
            # Format response
            response = self._format_response(final_state, request.verbose)
            
            logger.info(
                f"Interpretation complete: confidence={response.confidence}, "
                f"ambiguity={response.ambiguity_detected}"
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Interpretation failed: {str(e)}", exc_info=True)
            # Return error response
            return QueryInterpretationResponse(
                interpreted_intent=f"Error: {str(e)}",
                filters={},
                selected_columns=[],
                aggregation_type=None,
                group_by_columns=[],
                ambiguity_detected=False,
                confidence=0.0,
                clarification_question=None,
                clarification_options=[],
                reasoning_trace=None,
                original_query=request.user_query
            )

    def _format_response(
        self,
        state: ReActState,
        verbose: bool
    ) -> QueryInterpretationResponse:
        """Format final state into response.
        
        Args:
            state: Final ReAct state
            verbose: Include reasoning trace
            
        Returns:
            Formatted response
        """
        response = QueryInterpretationResponse(
            interpreted_intent=state.interpreted_intent or "Unable to interpret query",
            filters=state.filters or {},
            selected_columns=state.selected_columns or [],
            aggregation_type=state.aggregation_type,
            group_by_columns=state.group_by_columns or [],
            ambiguity_detected=state.ambiguity_detected,
            confidence=state.confidence,
            clarification_question=state.clarification_question,
            clarification_options=state.clarification_options or [],
            reasoning_trace=state.reasoning_trace if verbose else None,
            original_query=state.query
        )
        
        return response

    async def process_clarification(
        self,
        original_query: str,
        clarification_choice: str,
        context: Dict[str, Any]
    ) -> QueryInterpretationResponse:
        """Process user's clarification response.
        
        Args:
            original_query: Original ambiguous query
            clarification_choice: User's selected option
            context: Schema context
            
        Returns:
            Refined interpretation
        """
        logger.info(f"Processing clarification: {clarification_choice}")
        
        # Extract intent from clarification choice
        intent = self.clarification_generator.extract_clarification_intent(clarification_choice)
        
        # Build refined query based on intent
        refined_query = self._build_refined_query(original_query, intent)
        
        # Create new request with refined query
        request = QueryInterpretationRequest(
            user_query=refined_query,
            context=context,
            verbose=False
        )
        
        # Re-interpret with refined query
        return await self.interpret(request)

    def _build_refined_query(self, original_query: str, intent: str) -> str:
        """Build refined query based on clarification intent.
        
        Args:
            original_query: Original query
            intent: Extracted intent from clarification
            
        Returns:
            Refined query string
        """
        # Map intent to query refinement
        refinements = {
            "group_by_region": "grouped by region",
            "group_by_device": "grouped by device type",
            "group_by_plan": "grouped by plan category",
            "no_grouping": "without grouping",
            "timeframe_7d": "in last 7 days",
            "timeframe_30d": "in last 30 days",
            "timeframe_90d": "in last 90 days",
            "5g_network": "with 5G network connectivity",
            "5g_device": "with 5G-capable devices",
            "5g_plan": "on 5G plans"
        }
        
        refinement = refinements.get(intent, "")
        
        if refinement:
            return f"{original_query} {refinement}"
        
        return original_query

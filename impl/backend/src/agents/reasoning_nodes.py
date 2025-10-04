"""Reasoning nodes for ReAct agent: Think, Act, Observe, Refine."""
from typing import Dict, Any
from src.models.state_models import ReActState
from src.models.output_models import ReasoningStep
from src.core.query_parser import QueryParser
from src.core.entity_extractor import EntityExtractor
from src.core.confidence_scorer import ConfidenceScorer
from src.core.ambiguity_detector import AmbiguityDetector
from src.core.clarification_generator import ClarificationGenerator
from src.core.schema_validator import SchemaValidator
from src.core.telecom_dictionary import TelecomDictionary
from src.utils.logger import logger


class ReasoningNodes:
    """Container for ReAct reasoning node implementations."""

    def __init__(
        self,
        query_parser: QueryParser,
        entity_extractor: EntityExtractor,
        confidence_scorer: ConfidenceScorer,
        ambiguity_detector: AmbiguityDetector,
        clarification_generator: ClarificationGenerator,
        schema_validator: SchemaValidator,
        telecom_dictionary: TelecomDictionary
    ):
        """Initialize reasoning nodes with dependencies.
        
        Args:
            query_parser: Query parser instance
            entity_extractor: Entity extractor instance
            confidence_scorer: Confidence scorer instance
            ambiguity_detector: Ambiguity detector instance
            clarification_generator: Clarification generator instance
            schema_validator: Schema validator instance
            telecom_dictionary: Telecom dictionary instance
        """
        self.query_parser = query_parser
        self.entity_extractor = entity_extractor
        self.confidence_scorer = confidence_scorer
        self.ambiguity_detector = ambiguity_detector
        self.clarification_generator = clarification_generator
        self.schema_validator = schema_validator
        self.telecom_dictionary = telecom_dictionary
        logger.info("Initialized ReasoningNodes")

    async def think_node(self, state: ReActState) -> Dict[str, Any]:
        """Think node: Analyze query and extract entities.
        
        Args:
            state: Current ReAct state
            
        Returns:
            State updates
        """
        logger.info(f"[THINK] Analyzing query: {state.query[:100]}")
        
        step_num = len(state.reasoning_trace) + 1
        
        # Parse query to get intent
        parse_result = self.query_parser.parse(state.query)
        intent = parse_result["intent"]
        
        # Extract entities
        entities = await self.entity_extractor.extract(state.query, state.context)
        
        # Add reasoning step
        reasoning_step = ReasoningStep(
            step=step_num,
            phase="THINK",
            action="Analyzing query structure",
            result=f"Detected entities: {', '.join([e.term for e in entities])}. Query pattern: {intent}"
        )
        
        logger.debug(f"[THINK] Intent: {intent}, Entities: {len(entities)}")
        
        return {
            "extracted_entities": entities,
            "query_intent": intent,
            "reasoning_trace": state.reasoning_trace + [reasoning_step]
        }

    async def act_node(self, state: ReActState) -> Dict[str, Any]:
        """Act node: Query schema and validate entities.
        
        Args:
            state: Current ReAct state
            
        Returns:
            State updates
        """
        logger.info("[ACT] Querying schema and validating entities")
        
        step_num = len(state.reasoning_trace) + 1
        
        # Build filters from entities
        filters = {}
        selected_columns = []
        
        for entity in state.extracted_entities:
            if entity.column_match:
                # Get expanded variations from dictionary
                variations = self.telecom_dictionary.expand_variations(entity.term)
                
                # Add to filters
                if len(variations) > 1:
                    filters[entity.column_match] = variations
                else:
                    filters[entity.column_match] = entity.term
                
                # Add column to selected columns
                if entity.column_match not in selected_columns:
                    selected_columns.append(entity.column_match)
        
        # Add customer_id if not present (always needed)
        if "customer_id" in state.context.get("available_columns", []):
            if "customer_id" not in selected_columns:
                selected_columns.insert(0, "customer_id")
        
        # Validate filters against schema
        validation_result = self.schema_validator.validate_filters(
            filters,
            state.context
        )
        
        # Validate selected columns
        column_validation = self.schema_validator.validate_columns(
            selected_columns,
            state.context.get("available_columns", [])
        )
        
        # Build schema matches info
        schema_matches = {
            "filter_validation": validation_result,
            "column_validation": column_validation
        }
        
        # Add reasoning step
        reasoning_step = ReasoningStep(
            step=step_num,
            phase="ACT",
            action="Checking schema context",
            result=f"Found columns: {', '.join(column_validation['valid'])}. Matched entities to schema."
        )
        
        logger.debug(f"[ACT] Validated filters: {len(validation_result['validated_filters'])}, Columns: {len(column_validation['valid'])}")
        
        return {
            "schema_matches": schema_matches,
            "validated_filters": validation_result["validated_filters"],
            "validated_columns": column_validation["valid"],
            "reasoning_trace": state.reasoning_trace + [reasoning_step]
        }

    async def observe_node(self, state: ReActState) -> Dict[str, Any]:
        """Observe node: Calculate confidence and detect ambiguity.
        
        Args:
            state: Current ReAct state
            
        Returns:
            State updates
        """
        logger.info("[OBSERVE] Evaluating confidence and detecting ambiguity")
        
        step_num = len(state.reasoning_trace) + 1
        
        # Calculate confidence
        confidence = self.confidence_scorer.calculate_confidence(state)
        
        # Detect ambiguity
        ambiguity_result = self.ambiguity_detector.detect_ambiguity(state)
        
        # Generate clarification if ambiguity detected
        clarification_question = None
        clarification_options = []
        
        if ambiguity_result.detected:
            clarification_question, clarification_options = self.clarification_generator.generate(
                ambiguity_result
            )
        
        # Add reasoning step
        schema_match_quality = "high" if state.schema_matches else "unknown"
        reasoning_step = ReasoningStep(
            step=step_num,
            phase="OBSERVE",
            action="Evaluating schema match quality",
            result=f"Confidence: {confidence}. Ambiguity: {'detected' if ambiguity_result.detected else 'not detected'}."
        )
        
        logger.debug(f"[OBSERVE] Confidence: {confidence}, Ambiguity: {ambiguity_result.detected}")
        
        return {
            "confidence": confidence,
            "ambiguity_detected": ambiguity_result.detected,
            "ambiguity_pattern": ambiguity_result.pattern_name,
            "clarification_question": clarification_question,
            "clarification_options": clarification_options,
            "reasoning_trace": state.reasoning_trace + [reasoning_step]
        }

    async def refine_node(self, state: ReActState) -> Dict[str, Any]:
        """Refine node: Decide next action based on confidence.
        
        Args:
            state: Current ReAct state
            
        Returns:
            State updates
        """
        logger.info(f"[REFINE] Deciding next action (confidence: {state.confidence})")
        
        step_num = len(state.reasoning_trace) + 1
        
        # Increment iteration count
        iteration_count = state.iteration_count + 1
        
        # Decision logic
        should_clarify = False
        is_complete = False
        action = "Constructing final interpretation"
        result = ""
        
        if state.confidence < 0.6:
            # Low confidence - request clarification
            should_clarify = True
            is_complete = True
            action = "Low confidence detected, generating clarification"
            result = "Clarification question prepared for user."
        elif state.confidence >= 0.6 and state.confidence < 0.8:
            # Medium confidence - proceed but add warning
            is_complete = True
            action = "Medium confidence, proceeding with interpretation"
            result = "Interpretation ready with medium confidence warning."
        else:
            # High confidence - proceed
            is_complete = True
            action = "High confidence, finalizing interpretation"
            result = "Interpretation ready with high confidence."
        
        # Build interpreted intent
        interpreted_intent = self._build_interpreted_intent(state)
        
        # Determine aggregation type based on intent
        aggregation_type = None
        group_by_columns = []
        
        if state.query_intent == "count":
            aggregation_type = "COUNT"
        elif state.query_intent == "aggregate":
            aggregation_type = "AVG"  # Default, may need refinement
        elif state.query_intent == "compare":
            aggregation_type = "COUNT_PERCENTAGE"
            # Determine group by columns from filters
            if "region" in state.validated_filters:
                group_by_columns = ["region"]
        
        # Add reasoning step
        reasoning_step = ReasoningStep(
            step=step_num,
            phase="REFINE",
            action=action,
            result=result
        )
        
        logger.debug(f"[REFINE] Should clarify: {should_clarify}, Is complete: {is_complete}")
        
        return {
            "iteration_count": iteration_count,
            "should_clarify": should_clarify,
            "is_complete": is_complete,
            "interpreted_intent": interpreted_intent,
            "filters": state.validated_filters,
            "selected_columns": state.validated_columns,
            "aggregation_type": aggregation_type,
            "group_by_columns": group_by_columns,
            "reasoning_trace": state.reasoning_trace + [reasoning_step]
        }

    def _build_interpreted_intent(self, state: ReActState) -> str:
        """Build human-readable interpreted intent.
        
        Args:
            state: Current ReAct state
            
        Returns:
            Interpreted intent string
        """
        intent_templates = {
            "list": "Retrieve list of {entities}",
            "count": "Count {entities}",
            "filter": "Filter {entities}",
            "compare": "Compare {entities}",
            "aggregate": "Aggregate data for {entities}"
        }
        
        # Build entity description
        entity_parts = []
        for entity in state.extracted_entities:
            entity_parts.append(f"{entity.term} {entity.category}")
        
        entities_desc = ", ".join(entity_parts) if entity_parts else "data"
        
        # Get template
        template = intent_templates.get(state.query_intent, "Process {entities}")
        
        # Format with entities
        interpreted = template.format(entities=entities_desc)
        
        # Add filter context
        if state.validated_filters:
            filter_desc = ", ".join(
                f"{k}={v}" for k, v in state.validated_filters.items()
            )
            interpreted += f" with filters: {filter_desc}"
        
        return interpreted

    async def output_node(self, state: ReActState) -> Dict[str, Any]:
        """Output node: Format final response.
        
        Args:
            state: Current ReAct state
            
        Returns:
            State updates (minimal, as this is the end)
        """
        logger.info("[OUTPUT] Formatting final response")
        
        # Just mark as complete
        return {"is_complete": True}

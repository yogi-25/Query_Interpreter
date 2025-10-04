"""Entity extraction using LLM and telecom dictionary."""
import json
from typing import List, Dict, Any, Optional
from src.models.output_models import ExtractedEntity
from src.utils.llm_provider import ILLMProvider
from src.utils.logger import logger


class EntityExtractor:
    """Extracts telecom entities from natural language queries."""

    def __init__(self, llm_provider: ILLMProvider, telecom_dictionary: Optional[Any] = None):
        """Initialize entity extractor.
        
        Args:
            llm_provider: LLM provider for entity extraction
            telecom_dictionary: Optional telecom dictionary for entity lookup
        """
        self.llm_provider = llm_provider
        self.telecom_dictionary = telecom_dictionary
        logger.info("Initialized EntityExtractor")

    async def extract(self, query: str, context: Dict[str, Any]) -> List[ExtractedEntity]:
        """Extract entities from query.
        
        Args:
            query: Natural language query
            context: Schema and metadata context
            
        Returns:
            List of extracted entities
        """
        logger.debug(f"Extracting entities from query: {query[:100]}")
        
        # Build LLM prompt for entity extraction
        prompt = self._build_extraction_prompt(query, context)
        
        try:
            # Call LLM to extract entities
            response = await self.llm_provider.generate(
                prompt=prompt,
                temperature=0.3,  # Lower temperature for more deterministic extraction
                max_tokens=500
            )
            
            # Parse LLM response
            entities = self._parse_llm_response(response, context)
            
            # Enhance with dictionary lookups if available
            if self.telecom_dictionary:
                entities = self._enhance_with_dictionary(entities, query)
            
            logger.debug(f"Extracted {len(entities)} entities")
            return entities
            
        except Exception as e:
            logger.error(f"Entity extraction failed: {str(e)}")
            # Fallback to simple pattern-based extraction
            return self._fallback_extraction(query, context)

    def _build_extraction_prompt(self, query: str, context: Dict[str, Any]) -> str:
        """Build prompt for LLM entity extraction.
        
        Args:
            query: User query
            context: Schema context
            
        Returns:
            Formatted prompt string
        """
        available_columns = context.get("available_columns", [])
        sample_values = context.get("sample_values", {})
        
        prompt = f"""Extract telecom-related entities from this query.

Query: "{query}"

Available schema columns: {', '.join(available_columns)}

Sample values:
{json.dumps(sample_values, indent=2)}

Extract entities in these categories:
- device_model (e.g., iPhone, Samsung Galaxy)
- network_type (e.g., 5G, LTE, 4G)
- region (e.g., California, Texas)
- plan_type (e.g., Postpaid, Prepaid)
- customer_status (e.g., Active, Churned)

Return JSON array of entities:
[
  {{"term": "iPhone", "category": "device_model", "confidence": 0.95}},
  {{"term": "California", "category": "region", "confidence": 0.90}}
]

Return ONLY the JSON array, no other text."""
        
        return prompt

    def _parse_llm_response(self, response: str, context: Dict[str, Any]) -> List[ExtractedEntity]:
        """Parse LLM response into ExtractedEntity objects.
        
        Args:
            response: LLM response text
            context: Schema context for validation
            
        Returns:
            List of ExtractedEntity objects
        """
        try:
            # Extract JSON from response (may have extra text)
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            
            if json_start == -1 or json_end == 0:
                logger.warning("No JSON array found in LLM response")
                return []
            
            json_str = response[json_start:json_end]
            entities_data = json.loads(json_str)
            
            # Convert to ExtractedEntity objects
            entities = []
            for entity_data in entities_data:
                # Map category to schema column
                category = entity_data.get("category", "unknown")
                column_match = self._map_category_to_column(category, context)
                
                entity = ExtractedEntity(
                    term=entity_data.get("term", ""),
                    category=category,
                    column_match=column_match,
                    match_type="exact" if column_match else "unknown",
                    extraction_confidence=entity_data.get("confidence", 0.7)
                )
                entities.append(entity)
            
            return entities
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Error parsing LLM response: {str(e)}")
            return []

    def _map_category_to_column(self, category: str, context: Dict[str, Any]) -> Optional[str]:
        """Map entity category to schema column.
        
        Args:
            category: Entity category (device_model, network_type, etc.)
            context: Schema context
            
        Returns:
            Matching column name or None
        """
        available_columns = context.get("available_columns", [])
        
        # Direct mapping
        category_to_column = {
            "device_model": "device_model",
            "network_type": "network_type",
            "region": "region",
            "plan_type": "plan_type",
            "customer_status": "customer_status"
        }
        
        column = category_to_column.get(category)
        
        # Verify column exists in schema
        if column and column in available_columns:
            return column
        
        return None

    def _enhance_with_dictionary(self, entities: List[ExtractedEntity], query: str) -> List[ExtractedEntity]:
        """Enhance entities using telecom dictionary.
        
        Args:
            entities: Extracted entities
            query: Original query
            
        Returns:
            Enhanced entities with dictionary variations
        """
        # This will be fully implemented when TelecomDictionary is available
        # For now, just return entities as-is
        return entities

    def _fallback_extraction(self, query: str, context: Dict[str, Any]) -> List[ExtractedEntity]:
        """Fallback extraction using simple pattern matching.
        
        Args:
            query: User query
            context: Schema context
            
        Returns:
            List of extracted entities
        """
        logger.warning("Using fallback entity extraction")
        entities = []
        query_lower = query.lower()
        
        # Simple pattern matching for common entities
        device_patterns = {
            "iphone": ("device_model", 0.9),
            "samsung": ("device_model", 0.9),
            "galaxy": ("device_model", 0.85),
            "pixel": ("device_model", 0.85)
        }
        
        network_patterns = {
            "5g": ("network_type", 0.95),
            "lte": ("network_type", 0.95),
            "4g": ("network_type", 0.95),
            "3g": ("network_type", 0.90)
        }
        
        region_patterns = {
            "california": ("region", 0.95),
            "texas": ("region", 0.95),
            "new york": ("region", 0.95),
            "florida": ("region", 0.95)
        }
        
        # Check all patterns
        for pattern, (category, confidence) in {**device_patterns, **network_patterns, **region_patterns}.items():
            if pattern in query_lower:
                column_match = self._map_category_to_column(category, context)
                entities.append(ExtractedEntity(
                    term=pattern.title(),
                    category=category,
                    column_match=column_match,
                    match_type="contains",
                    extraction_confidence=confidence
                ))
        
        return entities

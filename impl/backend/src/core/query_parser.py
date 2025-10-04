"""Query parser for intent classification."""
import re
from typing import Dict, Any
from src.utils.logger import logger


class QueryParser:
    """Analyzes user queries and classifies intent."""

    # Intent detection patterns
    INTENT_PATTERNS = {
        "count": [
            r"how many",
            r"count",
            r"number of",
            r"total",
            r"quantity"
        ],
        "list": [
            r"give me (a )?list",
            r"show me",
            r"display",
            r"get (me )?",
            r"fetch",
            r"retrieve"
        ],
        "compare": [
            r"compare",
            r"difference between",
            r"vs\b",
            r"versus",
            r"between .* and"
        ],
        "aggregate": [
            r"average",
            r"mean",
            r"sum",
            r"total of",
            r"maximum",
            r"minimum",
            r"group by"
        ],
        "filter": [
            r"with",
            r"having",
            r"where",
            r"in \w+",  # e.g., "in California"
            r"for \w+"
        ]
    }

    def __init__(self):
        """Initialize query parser."""
        logger.info("Initialized QueryParser")

    def parse(self, query: str) -> Dict[str, Any]:
        """Parse query and extract intent.
        
        Args:
            query: Natural language query from user
            
        Returns:
            Dict with keys:
                - intent: Classified intent (list, count, filter, compare, aggregate, unknown)
                - confidence: Intent classification confidence (0-1)
                - raw_query: Original query
        """
        query_lower = query.lower().strip()
        logger.debug(f"Parsing query: {query[:100]}")

        # Detect intent based on patterns
        intent, confidence = self._classify_intent(query_lower)
        
        result = {
            "intent": intent,
            "confidence": confidence,
            "raw_query": query
        }
        
        logger.debug(f"Parsed intent: {intent} (confidence: {confidence})")
        return result

    def _classify_intent(self, query_lower: str) -> tuple[str, float]:
        """Classify query intent using pattern matching.
        
        Args:
            query_lower: Lowercased query string
            
        Returns:
            Tuple of (intent, confidence)
        """
        # Check each intent pattern
        intent_scores = {}
        
        for intent, patterns in self.INTENT_PATTERNS.items():
            matches = 0
            for pattern in patterns:
                if re.search(pattern, query_lower):
                    matches += 1
            
            if matches > 0:
                # More pattern matches = higher confidence
                intent_scores[intent] = min(0.9, 0.6 + (matches * 0.1))
        
        # If no patterns matched, default to "list" intent with low confidence
        if not intent_scores:
            return "unknown", 0.3
        
        # Return intent with highest score
        best_intent = max(intent_scores.items(), key=lambda x: x[1])
        
        # Map confidence based on intent type
        intent_confidence_map = {
            "count": 0.9,    # Very clear ("how many")
            "list": 0.9,     # Very clear ("give me list")
            "compare": 0.8,  # Moderately clear
            "aggregate": 0.75, # May need clarification
            "filter": 0.85,  # Clear
            "unknown": 0.3   # Unclear
        }
        
        final_confidence = intent_confidence_map.get(best_intent[0], 0.5)
        
        return best_intent[0], final_confidence

    def extract_filters_hint(self, query: str) -> Dict[str, Any]:
        """Extract potential filter hints from query.
        
        This provides hints for entity extraction.
        
        Args:
            query: Natural language query
            
        Returns:
            Dict with potential filter categories detected
        """
        query_lower = query.lower()
        hints = {}
        
        # Detect potential device mentions
        if any(device in query_lower for device in ["iphone", "samsung", "galaxy", "pixel"]):
            hints["has_device"] = True
        
        # Detect potential network mentions
        if any(net in query_lower for net in ["5g", "lte", "4g", "3g"]):
            hints["has_network"] = True
        
        # Detect potential region mentions
        if any(region in query_lower for region in ["california", "texas", "new york", "florida", "region", "state"]):
            hints["has_region"] = True
        
        # Detect potential plan mentions
        if any(plan in query_lower for plan in ["plan", "postpaid", "prepaid", "unlimited"]):
            hints["has_plan"] = True
        
        return hints

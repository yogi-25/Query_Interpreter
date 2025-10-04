"""Clarification question generator for ambiguous queries."""
from typing import List, Optional
from src.models.output_models import AmbiguityResult
from src.utils.logger import logger


class ClarificationGenerator:
    """Generates contextual clarification questions for ambiguous queries."""

    def __init__(self):
        """Initialize clarification generator."""
        logger.info("Initialized ClarificationGenerator")

    def generate(self, ambiguity_result: AmbiguityResult) -> tuple[str, List[str]]:
        """Generate clarification question and options.
        
        Args:
            ambiguity_result: Result from ambiguity detection
            
        Returns:
            Tuple of (question, options)
        """
        if not ambiguity_result.detected:
            logger.warning("generate called but no ambiguity detected")
            return "", []
        
        logger.debug(f"Generating clarification for pattern: {ambiguity_result.pattern_name}")
        
        question = ambiguity_result.question or "Please clarify your query:"
        options = ambiguity_result.options or []
        
        # Ensure we have 2-4 options
        if len(options) < 2:
            logger.warning(f"Only {len(options)} options generated, expected 2-4")
        elif len(options) > 4:
            logger.warning(f"Too many options ({len(options)}), trimming to 4")
            options = options[:4]
        
        return question, options

    def generate_custom_clarification(
        self,
        question: str,
        options: List[str]
    ) -> tuple[str, List[str]]:
        """Generate custom clarification question.
        
        Args:
            question: Custom question text
            options: List of option strings
            
        Returns:
            Tuple of (question, options)
        """
        logger.debug("Generating custom clarification")
        
        # Validate options
        if len(options) < 2:
            logger.error("Clarification must have at least 2 options")
            raise ValueError("Clarification must have at least 2 options")
        
        if len(options) > 4:
            logger.warning(f"Too many options ({len(options)}), trimming to 4")
            options = options[:4]
        
        # Format options with letters if not already formatted
        formatted_options = []
        for i, option in enumerate(options):
            if not option.strip().startswith("("):
                # Add letter prefix
                letter = chr(ord('a') + i)
                formatted_options.append(f"({letter}) {option}")
            else:
                formatted_options.append(option)
        
        return question, formatted_options

    def parse_user_choice(self, choice: str, options: List[str]) -> Optional[str]:
        """Parse user's clarification choice.
        
        Args:
            choice: User's selected option (e.g., "(a) Region/Location" or "a")
            options: List of available options
            
        Returns:
            Matched option text or None if invalid
        """
        choice = choice.strip().lower()
        
        # Try to match by letter
        if len(choice) == 1 and choice.isalpha():
            # User selected just the letter
            index = ord(choice) - ord('a')
            if 0 <= index < len(options):
                return options[index]
        
        # Try to match full option text
        for option in options:
            if option.lower() == choice or option.lower().startswith(choice):
                return option
        
        logger.warning(f"Could not parse user choice: {choice}")
        return None

    def extract_clarification_intent(self, choice: str) -> str:
        """Extract intent from clarification choice.
        
        Args:
            choice: User's selected option
            
        Returns:
            Intent extracted from choice
        """
        choice_lower = choice.lower()
        
        # Extract key information from choice
        if "region" in choice_lower or "location" in choice_lower:
            return "group_by_region"
        elif "device" in choice_lower or "model" in choice_lower:
            return "group_by_device"
        elif "plan" in choice_lower or "category" in choice_lower:
            return "group_by_plan"
        elif "all" in choice_lower or "no grouping" in choice_lower:
            return "no_grouping"
        elif "7 days" in choice_lower:
            return "timeframe_7d"
        elif "30 days" in choice_lower:
            return "timeframe_30d"
        elif "90 days" in choice_lower:
            return "timeframe_90d"
        elif "connectivity" in choice_lower or "network" in choice_lower:
            return "5g_network"
        elif "capable" in choice_lower:
            return "5g_device"
        elif "plans" in choice_lower:
            return "5g_plan"
        else:
            return "unknown"

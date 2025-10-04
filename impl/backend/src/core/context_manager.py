"""Context manager for aggregating schema, history, and agent responses."""
from typing import Dict, List, Any, Optional
from src.utils.logger import logger


class ContextManager:
    """Aggregates context from multiple sources for query interpretation."""

    def __init__(self, conversation_memory: Optional[Any] = None):
        """Initialize context manager.
        
        Args:
            conversation_memory: Optional ConversationMemory instance for history
        """
        self.conversation_memory = conversation_memory
        logger.info("Initialized ContextManager")

    def aggregate_context(
        self,
        schema_context: Dict[str, Any],
        agent_response: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Aggregate context from multiple sources.
        
        Args:
            schema_context: Schema metadata (columns, tables, types, samples)
            agent_response: Previous agent outputs or intermediate results
            conversation_history: Past queries and interpretations
            
        Returns:
            Aggregated context dictionary
        """
        logger.debug("Aggregating context from multiple sources")
        
        aggregated = {
            "schema": self._process_schema_context(schema_context),
            "agent_response": agent_response or {},
            "conversation_history": conversation_history or [],
            "has_history": bool(conversation_history),
            "has_agent_response": bool(agent_response)
        }
        
        # Add derived insights
        aggregated["available_columns"] = schema_context.get("available_columns", [])
        aggregated["available_tables"] = schema_context.get("table_names", [])
        aggregated["sample_values"] = schema_context.get("sample_values", {})
        
        logger.debug(
            f"Aggregated context: {len(aggregated['available_columns'])} columns, "
            f"{len(aggregated['conversation_history'])} history items"
        )
        
        return aggregated

    def _process_schema_context(self, schema_context: Dict[str, Any]) -> Dict[str, Any]:
        """Process and validate schema context.
        
        Args:
            schema_context: Raw schema context
            
        Returns:
            Processed schema context
        """
        processed = {
            "columns": schema_context.get("available_columns", []),
            "tables": schema_context.get("table_names", []),
            "data_types": schema_context.get("data_types", {}),
            "sample_values": schema_context.get("sample_values", {}),
            "descriptions": schema_context.get("column_descriptions", {})
        }
        
        # Build column-to-table mapping if available
        if processed["tables"] and processed["columns"]:
            processed["column_table_map"] = self._build_column_table_map(
                processed["columns"],
                processed["tables"]
            )
        
        return processed

    def _build_column_table_map(self, columns: List[str], tables: List[str]) -> Dict[str, str]:
        """Build mapping of columns to their source tables.
        
        Args:
            columns: List of column names
            tables: List of table names
            
        Returns:
            Dict mapping column names to table names
        """
        # Simple heuristic: if column name contains table name, map them
        column_table_map = {}
        
        for column in columns:
            for table in tables:
                # Check if column name suggests it belongs to table
                if table.lower() in column.lower():
                    column_table_map[column] = table
                    break
            
            # Default to first table if no match
            if column not in column_table_map and tables:
                column_table_map[column] = tables[0]
        
        return column_table_map

    def extract_previous_filters(self, conversation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract filters from previous queries in conversation.
        
        Args:
            conversation_history: List of past query interpretations
            
        Returns:
            Dict of previously used filters
        """
        if not conversation_history:
            return {}
        
        # Get most recent interpretation
        if conversation_history:
            last_query = conversation_history[-1]
            interpretation = last_query.get("interpretation", {})
            return interpretation.get("filters", {})
        
        return {}

    def resolve_references(
        self,
        query: str,
        conversation_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Resolve references in query to previous context.
        
        Examples:
        - "same data" -> previous query's columns
        - "those users" -> previous query's filters
        
        Args:
            query: Current query with potential references
            conversation_history: Past queries
            
        Returns:
            Dict with resolved references
        """
        query_lower = query.lower()
        resolved = {}
        
        if not conversation_history:
            return resolved
        
        # Check for reference keywords
        reference_keywords = ["same", "those", "these", "that", "this"]
        has_reference = any(keyword in query_lower for keyword in reference_keywords)
        
        if has_reference:
            last_query = conversation_history[-1]
            interpretation = last_query.get("interpretation", {})
            
            # Resolve "same data" or "same columns"
            if "same" in query_lower:
                resolved["previous_columns"] = interpretation.get("selected_columns", [])
                resolved["previous_filters"] = interpretation.get("filters", {})
            
            # Resolve "those users" or "these customers"
            if any(word in query_lower for word in ["those", "these", "that", "this"]):
                resolved["previous_filters"] = interpretation.get("filters", {})
            
            logger.debug(f"Resolved references: {resolved}")
        
        return resolved

    def get_context_summary(self, aggregated_context: Dict[str, Any]) -> str:
        """Generate human-readable context summary.
        
        Args:
            aggregated_context: Aggregated context dict
            
        Returns:
            Summary string
        """
        summary_parts = []
        
        # Schema info
        columns = len(aggregated_context.get("available_columns", []))
        tables = len(aggregated_context.get("available_tables", []))
        summary_parts.append(f"{columns} columns across {tables} tables")
        
        # History info
        history_count = len(aggregated_context.get("conversation_history", []))
        if history_count > 0:
            summary_parts.append(f"{history_count} previous queries")
        
        # Agent response info
        if aggregated_context.get("has_agent_response"):
            summary_parts.append("agent response available")
        
        return ", ".join(summary_parts)

"""Schema validator for checking column and table validity."""
from typing import Dict, List, Any, Optional, Set
from src.utils.logger import logger


class SchemaValidator:
    """Validates query interpretations against database schema."""

    def __init__(self):
        """Initialize schema validator."""
        logger.info("Initialized SchemaValidator")

    def validate_columns(
        self,
        columns: List[str],
        available_columns: List[str]
    ) -> Dict[str, Any]:
        """Validate that columns exist in schema.
        
        Args:
            columns: Columns to validate
            available_columns: List of valid columns from schema
            
        Returns:
            Dict with validation results
        """
        available_set = set(available_columns)
        validated = []
        invalid = []
        
        for col in columns:
            if col in available_set:
                validated.append(col)
            else:
                invalid.append(col)
                logger.warning(f"Invalid column: {col}")
        
        result = {
            "valid": validated,
            "invalid": invalid,
            "all_valid": len(invalid) == 0,
            "validation_rate": len(validated) / len(columns) if columns else 1.0
        }
        
        logger.debug(
            f"Column validation: {len(validated)} valid, {len(invalid)} invalid"
        )
        
        return result

    def validate_filters(
        self,
        filters: Dict[str, Any],
        schema_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate filter conditions against schema.
        
        Args:
            filters: Filter conditions to validate
            schema_context: Schema context with columns, types, samples
            
        Returns:
            Dict with validated filters and validation results
        """
        available_columns = schema_context.get("available_columns", [])
        data_types = schema_context.get("data_types", {})
        sample_values = schema_context.get("sample_values", {})
        
        validated_filters = {}
        invalid_filters = {}
        warnings = []
        
        for column, value in filters.items():
            # Check if column exists
            if column not in available_columns:
                invalid_filters[column] = value
                warnings.append(f"Column '{column}' not in schema")
                continue
            
            # Validate data type compatibility
            expected_type = data_types.get(column)
            if expected_type:
                type_valid, type_warning = self._validate_type_compatibility(
                    column, value, expected_type
                )
                if not type_valid:
                    warnings.append(type_warning)
            
            # Validate against sample values if available
            if column in sample_values:
                value_valid, value_warning = self._validate_value_match(
                    column, value, sample_values[column]
                )
                if not value_valid:
                    warnings.append(value_warning)
            
            validated_filters[column] = value
        
        result = {
            "validated_filters": validated_filters,
            "invalid_filters": invalid_filters,
            "all_valid": len(invalid_filters) == 0,
            "warnings": warnings,
            "validation_rate": len(validated_filters) / len(filters) if filters else 1.0
        }
        
        logger.debug(
            f"Filter validation: {len(validated_filters)} valid, "
            f"{len(invalid_filters)} invalid, {len(warnings)} warnings"
        )
        
        return result

    def _validate_type_compatibility(
        self,
        column: str,
        value: Any,
        expected_type: str
    ) -> tuple[bool, str]:
        """Validate type compatibility.
        
        Args:
            column: Column name
            value: Value to validate
            expected_type: Expected data type
            
        Returns:
            Tuple of (is_valid, warning_message)
        """
        # Simple type checking
        type_map = {
            "string": (str, list),
            "integer": (int,),
            "float": (float, int),
            "boolean": (bool,)
        }
        
        expected_python_types = type_map.get(expected_type.lower(), ())
        
        if expected_python_types:
            if isinstance(value, list):
                # Check if all list items match expected type
                valid = all(isinstance(v, expected_python_types) for v in value)
            else:
                valid = isinstance(value, expected_python_types)
            
            if not valid:
                return False, f"Type mismatch for '{column}': expected {expected_type}, got {type(value).__name__}"
        
        return True, ""

    def _validate_value_match(
        self,
        column: str,
        value: Any,
        sample_values: List[Any]
    ) -> tuple[bool, str]:
        """Validate value against sample values.
        
        Args:
            column: Column name
            value: Value to validate
            sample_values: List of valid sample values
            
        Returns:
            Tuple of (is_valid, warning_message)
        """
        # Convert to list for uniform handling
        values_to_check = [value] if not isinstance(value, list) else value
        
        # Check if values match or are contained in samples
        for val in values_to_check:
            # Exact match
            if val in sample_values:
                continue
            
            # Partial match (case-insensitive)
            val_lower = str(val).lower()
            sample_lower = [str(s).lower() for s in sample_values]
            
            if val_lower in sample_lower:
                continue
            
            # Check if value is substring of any sample
            matches = any(val_lower in s for s in sample_lower)
            
            if not matches:
                return False, f"Value '{val}' for '{column}' not found in sample values"
        
        return True, ""

    def validate_aggregation(
        self,
        aggregation_type: Optional[str],
        group_by_columns: List[str],
        available_columns: List[str]
    ) -> Dict[str, Any]:
        """Validate aggregation configuration.
        
        Args:
            aggregation_type: Type of aggregation (COUNT, SUM, etc.)
            group_by_columns: Columns for GROUP BY
            available_columns: Available columns from schema
            
        Returns:
            Dict with validation results
        """
        valid_aggregations = [
            "COUNT", "SUM", "AVG", "MIN", "MAX",
            "GROUP_BY", "COUNT_PERCENTAGE"
        ]
        
        warnings = []
        
        # Validate aggregation type
        if aggregation_type and aggregation_type not in valid_aggregations:
            warnings.append(f"Unknown aggregation type: {aggregation_type}")
        
        # Validate group by columns
        invalid_group_cols = [
            col for col in group_by_columns
            if col not in available_columns
        ]
        
        if invalid_group_cols:
            warnings.append(f"Invalid GROUP BY columns: {', '.join(invalid_group_cols)}")
        
        result = {
            "valid": len(warnings) == 0,
            "warnings": warnings,
            "validated_aggregation_type": aggregation_type if aggregation_type in valid_aggregations else None,
            "validated_group_by_columns": [
                col for col in group_by_columns if col in available_columns
            ]
        }
        
        return result

    def get_column_info(
        self,
        column: str,
        schema_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Get detailed information about a column.
        
        Args:
            column: Column name
            schema_context: Schema context
            
        Returns:
            Dict with column information or None if not found
        """
        available_columns = schema_context.get("available_columns", [])
        
        if column not in available_columns:
            return None
        
        info = {
            "name": column,
            "exists": True,
            "data_type": schema_context.get("data_types", {}).get(column),
            "sample_values": schema_context.get("sample_values", {}).get(column, []),
            "description": schema_context.get("column_descriptions", {}).get(column)
        }
        
        return info

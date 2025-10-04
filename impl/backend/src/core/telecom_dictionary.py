"""Telecom entity dictionary for domain-specific interpretation."""
from typing import Dict, List, Optional, Any
from sqlalchemy.orm import Session
from src.models.db_models import TelecomEntity
from src.utils.logger import logger


class EntityMapping:
    """Represents a telecom entity mapping."""
    
    def __init__(
        self,
        term: str,
        category: str,
        schema_column: str,
        variations: List[str],
        match_type: str
    ):
        self.term = term
        self.category = category
        self.schema_column = schema_column
        self.variations = variations
        self.match_type = match_type


class TelecomDictionary:
    """Manages telecom-specific entity mappings and variations."""

    def __init__(self, db_session: Optional[Session] = None):
        """Initialize telecom dictionary.
        
        Args:
            db_session: Optional SQLAlchemy database session for loading from DB
        """
        self.db = db_session
        self._cache: Dict[str, EntityMapping] = {}
        
        # Load dictionary from database or use default
        if db_session:
            self._load_from_database()
        else:
            self._load_default_dictionary()
        
        logger.info(f"Initialized TelecomDictionary with {len(self._cache)} entries")

    def _load_from_database(self):
        """Load entity mappings from database."""
        try:
            entities = self.db.query(TelecomEntity).all()
            
            for entity in entities:
                mapping = EntityMapping(
                    term=entity.term,
                    category=entity.category,
                    schema_column=entity.schema_column,
                    variations=entity.variations,
                    match_type=entity.match_type
                )
                self._cache[entity.term.lower()] = mapping
            
            logger.info(f"Loaded {len(entities)} entities from database")
            
        except Exception as e:
            logger.error(f"Failed to load from database: {str(e)}")
            logger.warning("Falling back to default dictionary")
            self._load_default_dictionary()

    def _load_default_dictionary(self):
        """Load default telecom entity mappings."""
        # Device models
        device_mappings = [
            ("iPhone", ["iPhone", "iPhone 16", "iPhone 16 Pro", "iPhone 16 Pro Max", "iPhone 15"]),
            ("Samsung", ["Samsung", "Samsung Galaxy S24", "Samsung Galaxy Z Fold", "Galaxy S24"]),
            ("Pixel", ["Pixel", "Google Pixel", "Pixel 8", "Pixel 9"]),
            ("Galaxy", ["Galaxy", "Samsung Galaxy", "Galaxy S24", "Galaxy Z Fold"])
        ]
        
        for term, variations in device_mappings:
            self._cache[term.lower()] = EntityMapping(
                term=term,
                category="device_model",
                schema_column="device_model",
                variations=variations,
                match_type="contains"
            )
        
        # Network types
        network_mappings = [
            ("5G", ["5G", "5G_NSA", "5G_SA"]),
            ("LTE", ["LTE", "4G_LTE", "4G LTE"]),
            ("4G", ["4G", "4G_LTE"]),
            ("3G", ["3G"])
        ]
        
        for term, variations in network_mappings:
            self._cache[term.lower()] = EntityMapping(
                term=term,
                category="network_type",
                schema_column="network_type",
                variations=variations,
                match_type="exact"
            )
        
        # Regions
        region_mappings = [
            ("California", ["California", "CA"]),
            ("Texas", ["Texas", "TX"]),
            ("New York", ["New York", "NY"]),
            ("Florida", ["Florida", "FL"]),
            ("Illinois", ["Illinois", "IL"]),
            ("Pennsylvania", ["Pennsylvania", "PA"])
        ]
        
        for term, variations in region_mappings:
            self._cache[term.lower()] = EntityMapping(
                term=term,
                category="region",
                schema_column="region",
                variations=variations,
                match_type="exact"
            )
        
        # Plan types
        plan_mappings = [
            ("Postpaid", ["Postpaid", "Post-paid"]),
            ("Prepaid", ["Prepaid", "Pre-paid"]),
            ("Unlimited", ["Unlimited", "Unlimited Plan"]),
            ("Limited", ["Limited", "Limited Plan"])
        ]
        
        for term, variations in plan_mappings:
            self._cache[term.lower()] = EntityMapping(
                term=term,
                category="plan_type",
                schema_column="plan_type",
                variations=variations,
                match_type="exact"
            )
        
        # Customer status
        status_mappings = [
            ("Active", ["Active", "Active_Paying"]),
            ("Churned", ["Churned", "Inactive"]),
            ("Suspended", ["Suspended", "Paused"])
        ]
        
        for term, variations in status_mappings:
            self._cache[term.lower()] = EntityMapping(
                term=term,
                category="customer_status",
                schema_column="customer_status",
                variations=variations,
                match_type="exact"
            )
        
        logger.info(f"Loaded {len(self._cache)} default entity mappings")

    def lookup(self, term: str) -> Optional[EntityMapping]:
        """Find entity mapping for given term (case-insensitive).
        
        Args:
            term: Search term
            
        Returns:
            EntityMapping or None if not found
        """
        term_lower = term.lower().strip()
        
        # Exact match
        if term_lower in self._cache:
            return self._cache[term_lower]
        
        # Partial match - check if term is substring of any cached term
        for cached_term, mapping in self._cache.items():
            if term_lower in cached_term or cached_term in term_lower:
                return mapping
        
        return None

    def expand_variations(self, term: str) -> List[str]:
        """Get all variations of an entity term.
        
        Args:
            term: Entity term
            
        Returns:
            List of all variations including original term
        """
        mapping = self.lookup(term)
        
        if mapping:
            return mapping.variations
        
        # If not in dictionary, return original term
        return [term]

    def get_by_category(self, category: str) -> List[EntityMapping]:
        """Get all entities in a category.
        
        Args:
            category: Entity category (device_model, network_type, etc.)
            
        Returns:
            List of EntityMapping objects in category
        """
        return [
            mapping for mapping in self._cache.values()
            if mapping.category == category
        ]

    def find_matches_in_query(self, query: str) -> List[EntityMapping]:
        """Find all entity matches in a query string.
        
        Args:
            query: Natural language query
            
        Returns:
            List of matched EntityMapping objects
        """
        query_lower = query.lower()
        matches = []
        
        for term, mapping in self._cache.items():
            # Check if any variation appears in query
            for variation in mapping.variations:
                if variation.lower() in query_lower:
                    matches.append(mapping)
                    break  # Don't add duplicate mappings
        
        logger.debug(f"Found {len(matches)} entity matches in query")
        return matches

    def get_column_for_category(self, category: str) -> Optional[str]:
        """Get schema column for an entity category.
        
        Args:
            category: Entity category
            
        Returns:
            Schema column name or None
        """
        entities = self.get_by_category(category)
        
        if entities:
            return entities[0].schema_column
        
        return None

    def add_entity(
        self,
        term: str,
        category: str,
        schema_column: str,
        variations: List[str],
        match_type: str = "exact"
    ) -> bool:
        """Add a new entity to dictionary.
        
        Args:
            term: Main entity term
            category: Entity category
            schema_column: Schema column it maps to
            variations: List of variations
            match_type: Match type (exact, contains, fuzzy)
            
        Returns:
            True if successful
        """
        try:
            mapping = EntityMapping(
                term=term,
                category=category,
                schema_column=schema_column,
                variations=variations,
                match_type=match_type
            )
            
            self._cache[term.lower()] = mapping
            
            # Also persist to database if available
            if self.db:
                entity = TelecomEntity(
                    id=f"{category}_{term.lower()}",
                    term=term,
                    category=category,
                    schema_column=schema_column,
                    variations=variations,
                    match_type=match_type
                )
                self.db.add(entity)
                self.db.commit()
            
            logger.info(f"Added entity: {term} ({category})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add entity: {str(e)}")
            if self.db:
                self.db.rollback()
            return False

    def get_stats(self) -> Dict[str, Any]:
        """Get dictionary statistics.
        
        Returns:
            Dict with statistics
        """
        categories = {}
        for mapping in self._cache.values():
            categories[mapping.category] = categories.get(mapping.category, 0) + 1
        
        return {
            "total_entities": len(self._cache),
            "categories": categories,
            "unique_categories": len(categories)
        }

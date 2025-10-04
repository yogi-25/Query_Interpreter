"""SQLAlchemy ORM models for database tables."""
from datetime import datetime
from sqlalchemy import Column, String, Float, JSON, DateTime, Boolean, Text
from src.models.database import Base


class ConversationHistory(Base):
    """Stores query interpretation history for sessions."""
    __tablename__ = "conversation_history"

    id = Column(String, primary_key=True)
    session_id = Column(String, nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    user_query = Column(Text, nullable=False)
    interpretation = Column(JSON, nullable=False)  # QueryInterpretationResponse as JSON
    confidence = Column(Float, nullable=False)
    ambiguity_detected = Column(Boolean, nullable=False)
    user_feedback = Column(String, nullable=True)  # P1: "correct", "incorrect", null

    def __repr__(self):
        return f"<ConversationHistory(id={self.id}, session={self.session_id}, query={self.user_query[:50]})>"


class TelecomEntity(Base):
    """Stores telecom entity dictionary for domain-specific interpretation."""
    __tablename__ = "telecom_entities"

    id = Column(String, primary_key=True)
    term = Column(String, nullable=False, unique=True, index=True)
    category = Column(String, nullable=False)  # device_model, network_type, region, etc.
    schema_column = Column(String, nullable=False)  # Which column this maps to
    variations = Column(JSON, nullable=False)  # List of string variations
    match_type = Column(String, nullable=False)  # "exact", "contains", "fuzzy"
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<TelecomEntity(term={self.term}, category={self.category})>"


class SchemaMetadata(Base):
    """Caches database schema information for validation."""
    __tablename__ = "schema_metadata"

    id = Column(String, primary_key=True)
    table_name = Column(String, nullable=False, index=True)
    column_name = Column(String, nullable=False)
    data_type = Column(String, nullable=False)
    sample_values = Column(JSON, nullable=True)  # List of sample values
    description = Column(Text, nullable=True)
    last_updated = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SchemaMetadata(table={self.table_name}, column={self.column_name})>"

"""Dependency injection for FastAPI endpoints."""
from typing import Generator
from fastapi import Depends
from sqlalchemy.orm import Session
from src.models.database import SessionLocal, get_db
from src.utils.config import settings
from src.utils.llm_factory import get_default_provider
from src.agents.react_agent import ReActAgent
from src.core.telecom_dictionary import TelecomDictionary
from src.core.conversation_memory import ConversationMemory
from src.utils.logger import logger

# Global instances (initialized once)
_react_agent = None
_telecom_dictionary = None


def get_database_session() -> Generator[Session, None, None]:
    """Get database session dependency.
    
    Yields:
        SQLAlchemy session
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_telecom_dictionary(db: Session = None) -> TelecomDictionary:
    """Get telecom dictionary singleton.
    
    Args:
        db: Optional database session
        
    Returns:
        TelecomDictionary instance
    """
    global _telecom_dictionary
    
    if _telecom_dictionary is None:
        logger.info("Initializing TelecomDictionary")
        _telecom_dictionary = TelecomDictionary(db_session=db)
    
    return _telecom_dictionary


def get_react_agent() -> ReActAgent:
    """Get ReAct agent singleton.
    
    Returns:
        ReActAgent instance
    """
    global _react_agent
    
    if _react_agent is None:
        logger.info("Initializing ReActAgent")
        
        try:
            # Get LLM provider from settings
            llm_provider = get_default_provider()
            
            # Get telecom dictionary (without database, uses default)
            telecom_dict = get_telecom_dictionary(db=None)
            
            # Create ReAct agent
            _react_agent = ReActAgent(
                llm_provider=llm_provider,
                telecom_dictionary=telecom_dict
            )
            
            logger.info("ReActAgent initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize ReActAgent: {str(e)}")
            raise
    
    return _react_agent


# Note: Endpoints that need ConversationMemory should inject both
# get_database_session and create ConversationMemory manually,
# or use this factory-style approach without nested Depends

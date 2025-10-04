"""Conversation memory with database persistence."""
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from src.models.db_models import ConversationHistory
from src.utils.logger import logger


class ConversationMemory:
    """Manages conversation history with database persistence."""

    def __init__(self, db_session: Session):
        """Initialize conversation memory.
        
        Args:
            db_session: SQLAlchemy database session
        """
        self.db = db_session
        logger.info("Initialized ConversationMemory")

    def store_interaction(
        self,
        session_id: str,
        user_query: str,
        interpretation: Dict[str, Any],
        confidence: float,
        ambiguity_detected: bool
    ) -> str:
        """Store a query interpretation in conversation history.
        
        Args:
            session_id: Session identifier
            user_query: User's natural language query
            interpretation: Full interpretation response
            confidence: Confidence score
            ambiguity_detected: Whether ambiguity was detected
            
        Returns:
            Record ID
        """
        record_id = str(uuid.uuid4())
        
        try:
            history_entry = ConversationHistory(
                id=record_id,
                session_id=session_id,
                timestamp=datetime.utcnow(),
                user_query=user_query,
                interpretation=interpretation,
                confidence=confidence,
                ambiguity_detected=ambiguity_detected,
                user_feedback=None
            )
            
            self.db.add(history_entry)
            self.db.commit()
            
            logger.debug(f"Stored interaction: session={session_id}, id={record_id}")
            return record_id
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to store interaction: {str(e)}")
            raise

    def get_session_history(
        self,
        session_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Retrieve conversation history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of records to retrieve
            
        Returns:
            List of conversation history items
        """
        try:
            records = self.db.query(ConversationHistory).filter(
                ConversationHistory.session_id == session_id
            ).order_by(
                ConversationHistory.timestamp.desc()
            ).limit(limit).all()
            
            # Convert to dict format (reverse to chronological order)
            history = []
            for record in reversed(records):
                history.append({
                    "timestamp": record.timestamp.isoformat(),
                    "query": record.user_query,
                    "interpretation": record.interpretation,
                    "confidence": record.confidence,
                    "ambiguity_detected": record.ambiguity_detected
                })
            
            logger.debug(f"Retrieved {len(history)} history items for session {session_id}")
            return history
            
        except Exception as e:
            logger.error(f"Failed to retrieve session history: {str(e)}")
            return []

    def get_recent_queries(
        self,
        session_id: str,
        count: int = 3
    ) -> List[str]:
        """Get recent queries from session.
        
        Args:
            session_id: Session identifier
            count: Number of recent queries to retrieve
            
        Returns:
            List of recent query strings
        """
        history = self.get_session_history(session_id, limit=count)
        return [item["query"] for item in history]

    def get_last_interpretation(
        self,
        session_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get the most recent interpretation for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Most recent interpretation dict or None
        """
        history = self.get_session_history(session_id, limit=1)
        
        if history:
            return history[0]["interpretation"]
        
        return None

    def update_user_feedback(
        self,
        record_id: str,
        feedback: str
    ) -> bool:
        """Update user feedback for a conversation record.
        
        Args:
            record_id: Record identifier
            feedback: User feedback ("correct", "incorrect", or other)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            record = self.db.query(ConversationHistory).filter(
                ConversationHistory.id == record_id
            ).first()
            
            if record:
                record.user_feedback = feedback
                self.db.commit()
                logger.debug(f"Updated feedback for record {record_id}: {feedback}")
                return True
            else:
                logger.warning(f"Record not found: {record_id}")
                return False
                
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update feedback: {str(e)}")
            return False

    def clear_session(
        self,
        session_id: str
    ) -> int:
        """Clear all history for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Number of records deleted
        """
        try:
            deleted = self.db.query(ConversationHistory).filter(
                ConversationHistory.session_id == session_id
            ).delete()
            
            self.db.commit()
            logger.info(f"Cleared {deleted} records for session {session_id}")
            return deleted
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to clear session: {str(e)}")
            return 0

    def get_session_stats(
        self,
        session_id: str
    ) -> Dict[str, Any]:
        """Get statistics for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dict with session statistics
        """
        try:
            records = self.db.query(ConversationHistory).filter(
                ConversationHistory.session_id == session_id
            ).all()
            
            if not records:
                return {
                    "total_queries": 0,
                    "avg_confidence": 0.0,
                    "ambiguous_queries": 0
                }
            
            total = len(records)
            avg_confidence = sum(r.confidence for r in records) / total
            ambiguous = sum(1 for r in records if r.ambiguity_detected)
            
            return {
                "total_queries": total,
                "avg_confidence": round(avg_confidence, 2),
                "ambiguous_queries": ambiguous,
                "ambiguity_rate": round(ambiguous / total, 2) if total > 0 else 0.0
            }
            
        except Exception as e:
            logger.error(f"Failed to get session stats: {str(e)}")
            return {}

"""FastAPI REST API endpoints."""
import time
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from src.models.input_models import QueryInterpretationRequest, ClarificationRequest
from src.models.output_models import (
    QueryInterpretationResponse,
    ConversationHistoryResponse,
    HealthCheckResponse
)
from src.agents.react_agent import ReActAgent
from src.core.conversation_memory import ConversationMemory
from api.dependencies import (
    get_database_session,
    get_react_agent
)
from src.utils.config import settings
from src.utils.logger import logger

# Create router
router = APIRouter(prefix="/api/v1", tags=["query-interpretation"])

# Track server start time for uptime
server_start_time = time.time()


@router.post(
    "/interpret",
    response_model=QueryInterpretationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"description": "Bad Request - Invalid input format or missing required fields"},
        422: {"description": "Unprocessable Entity - Query cannot be interpreted"},
        500: {"description": "Internal Server Error - LLM API failure or system error"}
    }
)
async def interpret_query(
    request: QueryInterpretationRequest,
    agent: ReActAgent = Depends(get_react_agent),
    db: Session = Depends(get_database_session)
) -> QueryInterpretationResponse:
    """Interpret natural language query and return structured output.
    
    Args:
        request: Query interpretation request
        agent: ReAct agent instance
        db: Database session
        
    Returns:
        Query interpretation response with confidence and ambiguity detection
        
    Raises:
        HTTPException: 400/422/500 on various error conditions
    """
    logger.info(f"Received interpretation request: {request.user_query[:100]}")
    
    try:
        # Validate request
        if not request.user_query or not request.user_query.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_query is required and cannot be empty"
            )
        
        # Interpret query using ReAct agent
        response = await agent.interpret(request)
        
        # Store in conversation history if session context provided
        # Generate session ID from context if not in conversation history
        session_id = "default_session"
        if request.conversation_history and len(request.conversation_history) > 0:
            # Try to extract session from history
            session_id = "session_" + str(hash(request.user_query))[:8]
        
        try:
            # Create ConversationMemory instance with database session
            memory = ConversationMemory(db)
            memory.store_interaction(
                session_id=session_id,
                user_query=request.user_query,
                interpretation=response.dict(),
                confidence=response.confidence,
                ambiguity_detected=response.ambiguity_detected
            )
        except Exception as e:
            logger.warning(f"Failed to store conversation history: {str(e)}")
            # Continue anyway, don't fail the request
        
        logger.info(
            f"Interpretation successful: confidence={response.confidence}, "
            f"ambiguity={response.ambiguity_detected}"
        )
        
        return response
        
    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cannot interpret query: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Interpretation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )


@router.post(
    "/clarify",
    response_model=QueryInterpretationResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"description": "Bad Request - Invalid clarification request"},
        500: {"description": "Internal Server Error"}
    }
)
async def process_clarification(
    request: ClarificationRequest,
    agent: ReActAgent = Depends(get_react_agent)
) -> QueryInterpretationResponse:
    """Process user's clarification response to resolve ambiguous query.
    
    Args:
        request: Clarification request with original query and user's choice
        agent: ReAct agent instance
        
    Returns:
        Refined query interpretation
        
    Raises:
        HTTPException: 400/500 on error
    """
    logger.info(f"Processing clarification for: {request.original_query[:100]}")
    
    try:
        # Validate request
        if not request.original_query or not request.clarification_choice:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="original_query and clarification_choice are required"
            )
        
        # Process clarification
        response = await agent.process_clarification(
            original_query=request.original_query,
            clarification_choice=request.clarification_choice,
            context=request.context
        )
        
        logger.info(f"Clarification processed: confidence={response.confidence}")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Clarification processing failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process clarification: {str(e)}"
        )


@router.get(
    "/conversation/{session_id}",
    response_model=ConversationHistoryResponse,
    status_code=status.HTTP_200_OK,
    responses={
        404: {"description": "Session not found"},
        500: {"description": "Internal Server Error"}
    }
)
async def get_conversation_history(
    session_id: str,
    db: Session = Depends(get_database_session)
) -> ConversationHistoryResponse:
    """Retrieve conversation history for a session.
    
    Args:
        session_id: Session identifier
        db: Database session
        
    Returns:
        Conversation history with all queries and interpretations
        
    Raises:
        HTTPException: 404/500 on error
    """
    logger.info(f"Retrieving conversation history for session: {session_id}")
    
    try:
        # Create ConversationMemory instance with database session
        memory = ConversationMemory(db)
        # Get conversation history
        history = memory.get_session_history(session_id, limit=50)
        
        if not history:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No conversation history found for session: {session_id}"
            )
        
        logger.info(f"Retrieved {len(history)} history items for session {session_id}")
        
        return ConversationHistoryResponse(
            session_id=session_id,
            queries=history
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve conversation history: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve conversation history: {str(e)}"
        )


@router.get(
    "/health",
    response_model=HealthCheckResponse,
    status_code=status.HTTP_200_OK
)
async def health_check(
    db: Session = Depends(get_database_session)
) -> HealthCheckResponse:
    """Health check endpoint for monitoring.
    
    Args:
        db: Database session
        
    Returns:
        Health status with component checks
    """
    # Check database connectivity
    database_status = "unknown"
    try:
        # Simple query to test connection
        db.execute("SELECT 1")
        database_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        database_status = "error"
    
    # Calculate uptime
    uptime_seconds = int(time.time() - server_start_time)
    
    # Determine overall status
    if database_status == "connected":
        overall_status = "healthy"
    else:
        overall_status = "degraded"
    
    return HealthCheckResponse(
        status=overall_status,
        version="1.0.0",
        llm_provider=settings.llm_provider,
        database=database_status,
        uptime_seconds=uptime_seconds
    )

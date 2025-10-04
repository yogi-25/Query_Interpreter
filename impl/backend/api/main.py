"""FastAPI application for Query Interpretation ReAct Agent."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.endpoints import router
from src.utils.config import settings
from src.utils.logger import logger
from src.models.database import init_db

# Create FastAPI application
app = FastAPI(
    title="Query Interpretation ReAct Agent",
    description="ReAct (Reasoning + Acting) Agent for interpreting telecom-related queries with context awareness, ambiguity detection, and confidence-based decision making.",
    version="1.0.0",
    openapi_url="/api/v1/openapi.json",
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc"
)

# Configure CORS
allowed_origins = [
    "http://localhost:4200",
    "http://127.0.0.1:4200",
    settings.frontend_url
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Starting Query Interpretation ReAct Agent API")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"Database: {settings.database_url}")
    logger.info(f"API Host: {settings.api_host}:{settings.api_port}")
    
    # Initialize database
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization warning: {str(e)}")
        # Continue anyway - tables might already exist
    
    logger.info("Application startup complete")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("Shutting down Query Interpretation ReAct Agent API")


@app.get("/", include_in_schema=False)
async def root():
    """Root endpoint - redirect to docs."""
    return JSONResponse(
        content={
            "message": "Query Interpretation ReAct Agent API",
            "version": "1.0.0",
            "docs": "/api/v1/docs",
            "openapi": "/api/v1/openapi.json"
        }
    )


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level=settings.log_level.lower()
    )

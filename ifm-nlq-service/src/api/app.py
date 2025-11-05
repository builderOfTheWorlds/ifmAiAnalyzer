"""
FastAPI application for IFM NLQ Service.
Provides REST API endpoints for natural language querying of ML models.
"""
import logging
import time
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uvicorn

from src.utils.config import get_config, validate_config
from src.utils.logger import setup_logging_from_config, get_logger, log_service_start, log_service_stop
from src.nlq.query_engine import QueryEngine

# Initialize configuration and logging
config = get_config()
validate_config(config)
setup_logging_from_config(config)

logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="IFM NLQ Service",
    description="Natural Language Query service for transaction predictions",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Setup CORS
if config.cors.enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors.allow_origins,
        allow_credentials=True,
        allow_methods=config.cors.allow_methods,
        allow_headers=config.cors.allow_headers,
    )

# Global query engine instance
query_engine: Optional[QueryEngine] = None


# Request/Response models
class QueryRequest(BaseModel):
    """Natural language query request"""
    query: str = Field(..., description="Natural language query or structured query dict")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What will transactionAmount be if partyKey=12345?"
            }
        }


class StructuredQueryRequest(BaseModel):
    """Structured query request"""
    type: str = Field(..., description="Query type: prediction, field_mapping, explanation, impact_analysis")
    fields: Optional[Dict[str, Any]] = Field(None, description="Input fields for prediction")
    payload: Optional[Dict[str, Any]] = Field(None, description="Full transaction payload")
    target: Optional[str] = Field(None, description="Target field to predict")
    explain: bool = Field(False, description="Request explanation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "type": "prediction",
                "fields": {
                    "partyKey": "12345",
                    "transactionType": "PAYMENT"
                },
                "target": "transactionAmount"
            }
        }


class QueryResponse(BaseModel):
    """Query response"""
    success: bool
    query_type: str
    result: Optional[Dict[str, Any]] = None
    response: str
    timestamp: str
    processing_time_ms: Optional[float] = None
    error: Optional[str] = None


class FieldsResponse(BaseModel):
    """Available fields response"""
    input_fields: List[str]
    output_fields: List[str]


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    version: str
    timestamp: str
    engine_initialized: bool
    model_loaded: bool
    llm_status: Optional[Dict[str, Any]] = None


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests"""
    start_time = time.time()
    
    # Process request
    response = await call_next(request)
    
    # Calculate duration
    duration_ms = (time.time() - start_time) * 1000
    
    # Log
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} ({duration_ms:.2f}ms)"
    )
    
    return response


# Startup/Shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    global query_engine
    
    log_service_start(
        logger,
        config.service.name,
        config.service.version,
        config.service.host,
        config.service.port
    )
    
    try:
        # Initialize query engine
        logger.info("Initializing Query Engine...")
        query_engine = QueryEngine(config)
        
        if not query_engine.initialize():
            logger.error("Failed to initialize Query Engine")
            logger.warning("Service started but queries will fail until model is loaded")
        else:
            logger.info("Query Engine initialized successfully")
            
    except Exception as e:
        logger.error(f"Error during startup: {e}", exc_info=True)
        logger.warning("Service started with errors - some features may not work")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    log_service_stop(logger, config.service.name)


# API Endpoints
@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "service": config.service.name,
        "version": config.service.version,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    Returns service status and readiness.
    """
    status = "healthy" if query_engine and query_engine.is_initialized else "degraded"
    
    health_data = {
        "status": status,
        "service": config.service.name,
        "version": config.service.version,
        "timestamp": datetime.now().isoformat(),
        "engine_initialized": query_engine.is_initialized if query_engine else False,
        "model_loaded": query_engine.predictor.is_loaded if query_engine else False
    }
    
    # Add LLM status if available
    if query_engine and query_engine.llm_manager:
        health_data["llm_status"] = query_engine.llm_manager.get_status()
    
    return health_data


@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Process a natural language query.
    
    Supports queries like:
    - "What will transactionAmount be if partyKey=12345?"
    - "List available fields"
    - "Explain the prediction for field X"
    - "What fields are impacted by partyKey?"
    """
    if not query_engine:
        raise HTTPException(status_code=503, detail="Query engine not initialized")
    
    try:
        # Process query
        result = query_engine.query(request.query)
        
        return QueryResponse(**result)
        
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query/structured", response_model=QueryResponse)
async def process_structured_query(request: StructuredQueryRequest):
    """
    Process a structured query (for programmatic access).
    
    Example:
    ```json
    {
        "type": "prediction",
        "fields": {"partyKey": "12345"},
        "target": "transactionAmount"
    }
    ```
    """
    if not query_engine:
        raise HTTPException(status_code=503, detail="Query engine not initialized")
    
    try:
        # Convert to dict
        query_dict = request.dict(exclude_none=True)
        
        # Process query
        result = query_engine.query(query_dict)
        
        return QueryResponse(**result)
        
    except Exception as e:
        logger.error(f"Error processing structured query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/fields", response_model=FieldsResponse)
async def get_fields():
    """
    Get available input and output fields.
    Returns field names that can be used in predictions.
    """
    if not query_engine or not query_engine.is_initialized:
        raise HTTPException(status_code=503, detail="Query engine not initialized")
    
    try:
        fields = query_engine.predictor.get_available_fields()
        return FieldsResponse(**fields)
        
    except Exception as e:
        logger.error(f"Error getting fields: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict", response_model=Dict[str, Any])
async def direct_predict(
    fields: Dict[str, Any],
    target_field: Optional[str] = None
):
    """
    Make a direct prediction (bypassing NLQ parsing).
    
    Args:
        fields: Dictionary of input field values
        target_field: Optional specific field to predict
    
    Returns:
        Prediction results
    """
    if not query_engine or not query_engine.is_initialized:
        raise HTTPException(status_code=503, detail="Query engine not initialized")
    
    try:
        result = query_engine.predictor.predict(fields, target_field)
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result.get('error', 'Prediction failed'))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in direct prediction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status", response_model=Dict[str, Any])
async def get_status():
    """
    Get detailed service status.
    Includes engine status, model info, and LLM availability.
    """
    if not query_engine:
        return {
            "initialized": False,
            "error": "Query engine not initialized"
        }
    
    status = query_engine.get_status()
    
    # Add LLM status
    if query_engine.llm_manager:
        status['llm'] = query_engine.llm_manager.get_status()
    
    return status


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


def main():
    """Run the service"""
    uvicorn.run(
        "src.api.app:app",
        host=config.service.host,
        port=config.service.port,
        reload=config.service.debug,
        workers=config.service.workers if not config.service.debug else 1,
        log_level=config.logging.level.lower()
    )


if __name__ == "__main__":
    main()

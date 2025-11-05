"""
FastAPI application for IFM DB Discovery Service.
Provides REST API endpoints for database schema discovery and metadata.
"""
import logging
import time
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import uvicorn

from src.utils.config import get_config, validate_config
from src.utils.logger import (
    setup_logging_from_config,
    get_logger,
    log_service_start,
    log_service_stop,
    log_discovery_start,
    log_discovery_complete
)
from src.discovery.scanner import DatabaseDiscoveryEngine

# Initialize configuration and logging
config = get_config()
validate_config(config)
setup_logging_from_config(config)

logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="IFM DB Discovery Service",
    description="Database schema discovery and metadata service",
    version="1.0.0",
    docs_url="/docs" if config.api.enable_swagger else None,
    redoc_url="/redoc" if config.api.enable_redoc else None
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

# Global discovery engine instance
discovery_engine: Optional[DatabaseDiscoveryEngine] = None


# Request/Response models
class DiscoveryRequest(BaseModel):
    """Request to trigger schema discovery"""
    databases: Optional[List[str]] = Field(None, description="Specific databases to discover (None = all)")
    force_refresh: bool = Field(False, description="Force refresh, ignore cache")
    
    class Config:
        json_schema_extra = {
            "example": {
                "databases": ["primary"],
                "force_refresh": False
            }
        }


class SchemaResponse(BaseModel):
    """Schema information response"""
    database_name: str
    database_type: str
    table_count: int
    tables: List[str]
    views: List[str]
    subapplication: Optional[str]
    discovery_timestamp: str


class TableResponse(BaseModel):
    """Table information response"""
    database_name: str
    table_name: str
    column_count: int
    row_count: int
    has_primary_key: bool
    primary_keys: List[str]
    foreign_keys: List[Dict[str, Any]]
    indexes: List[Dict[str, Any]]


class ColumnSearchResponse(BaseModel):
    """Column search result"""
    database: str
    table: str
    column: str
    type: str
    nullable: bool


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    version: str
    timestamp: str
    connections: Dict[str, bool]
    schemas_loaded: int


# Middleware for request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests"""
    start_time = time.time()
    
    response = await call_next(request)
    
    duration_ms = (time.time() - start_time) * 1000
    
    logger.info(
        f"{request.method} {request.url.path} - {response.status_code} ({duration_ms:.2f}ms)"
    )
    
    return response


# Startup/Shutdown events
@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    global discovery_engine
    
    log_service_start(
        logger,
        config.service.name,
        config.service.version,
        config.service.host,
        config.service.port
    )
    
    try:
        # Initialize discovery engine
        logger.info("Initializing Database Discovery Engine...")
        discovery_engine = DatabaseDiscoveryEngine(config)
        
        # Initialize database connections
        if not discovery_engine.initialize_connections():
            logger.error("Failed to initialize database connections")
            logger.warning("Service started but discovery will fail until databases are configured")
            return
        
        logger.info("Database connections initialized successfully")
        
        # Run initial discovery if configured
        if config.discovery.auto_discover.on_startup:
            logger.info("Running initial schema discovery...")
            
            # Try to load from cache first
            if not discovery_engine.load_cached_schemas():
                # Discover schemas
                schemas = discovery_engine.discover_all_schemas()
                log_discovery_complete(logger, discovery_engine.get_summary())
            else:
                logger.info("Using cached schemas")
        
    except Exception as e:
        logger.error(f"Error during startup: {e}", exc_info=True)
        logger.warning("Service started with errors - some features may not work")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    if discovery_engine:
        discovery_engine.close_connections()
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
    Returns service status and database connection status.
    """
    if not discovery_engine:
        return HealthResponse(
            status="unhealthy",
            service=config.service.name,
            version=config.service.version,
            timestamp=datetime.now().isoformat(),
            connections={},
            schemas_loaded=0
        )
    
    # Check database connections
    connections = {}
    for db_name, engine in discovery_engine.engines.items():
        try:
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            connections[db_name] = True
        except:
            connections[db_name] = False
    
    status = "healthy" if all(connections.values()) else "degraded"
    
    return HealthResponse(
        status=status,
        service=config.service.name,
        version=config.service.version,
        timestamp=datetime.now().isoformat(),
        connections=connections,
        schemas_loaded=len(discovery_engine.schemas)
    )


@app.post("/discover")
async def trigger_discovery(request: DiscoveryRequest):
    """
    Trigger schema discovery.
    Discovers database schemas and caches results.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    try:
        logger.info("Discovery requested")
        
        # Discover schemas
        schemas = discovery_engine.discover_all_schemas()
        
        summary = discovery_engine.get_summary()
        log_discovery_complete(logger, summary)
        
        return {
            "success": True,
            "message": "Schema discovery completed",
            "summary": summary
        }
        
    except Exception as e:
        logger.error(f"Error during discovery: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/schemas", response_model=List[SchemaResponse])
async def get_all_schemas():
    """
    Get all discovered schemas.
    Returns high-level information about all databases.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    if not discovery_engine.schemas:
        raise HTTPException(status_code=404, detail="No schemas discovered yet")
    
    schemas = []
    for name, schema in discovery_engine.schemas.items():
        schemas.append(SchemaResponse(
            database_name=schema.database_name,
            database_type=schema.database_type,
            table_count=len(schema.tables),
            tables=list(schema.tables.keys()),
            views=schema.views,
            subapplication=schema.subapplication,
            discovery_timestamp=schema.discovery_timestamp.isoformat()
        ))
    
    return schemas


@app.get("/schema/{database}")
async def get_schema(database: str):
    """
    Get detailed schema for a specific database.
    Includes all tables, columns, and relationships.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    schema = discovery_engine.get_schema(database)
    
    if not schema:
        raise HTTPException(status_code=404, detail=f"Database '{database}' not found")
    
    return schema.to_dict()


@app.get("/schema/{database}/tables")
async def get_tables(database: str):
    """
    Get list of tables in a database.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    schema = discovery_engine.get_schema(database)
    
    if not schema:
        raise HTTPException(status_code=404, detail=f"Database '{database}' not found")
    
    return {
        "database": database,
        "tables": list(schema.tables.keys()),
        "table_count": len(schema.tables)
    }


@app.get("/schema/{database}/table/{table}")
async def get_table(database: str, table: str):
    """
    Get detailed information about a specific table.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    table_info = discovery_engine.get_table_info(database, table)
    
    if not table_info:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{table}' not found in database '{database}'"
        )
    
    return table_info.to_dict()


@app.get("/schema/{database}/table/{table}/columns")
async def get_table_columns(database: str, table: str):
    """
    Get columns for a specific table.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    table_info = discovery_engine.get_table_info(database, table)
    
    if not table_info:
        raise HTTPException(
            status_code=404,
            detail=f"Table '{table}' not found in database '{database}'"
        )
    
    return {
        "database": database,
        "table": table,
        "columns": [col.to_dict() for col in table_info.columns]
    }


@app.get("/search/columns", response_model=List[ColumnSearchResponse])
async def search_columns(
    pattern: str = Query(..., description="Column name pattern to search for")
):
    """
    Search for columns across all databases.
    Useful for finding specific fields like 'user_id' or 'email'.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    matches = discovery_engine.search_columns(pattern)
    
    return [ColumnSearchResponse(**match) for match in matches]


@app.get("/summary")
async def get_summary():
    """
    Get summary of all discovered schemas.
    Returns high-level statistics.
    """
    if not discovery_engine:
        raise HTTPException(status_code=503, detail="Discovery engine not initialized")
    
    if not discovery_engine.schemas:
        raise HTTPException(status_code=404, detail="No schemas discovered yet")
    
    return discovery_engine.get_summary()


@app.get("/status")
async def get_status():
    """
    Get detailed service status.
    """
    if not discovery_engine:
        return {
            "initialized": False,
            "error": "Discovery engine not initialized"
        }
    
    return {
        "initialized": True,
        "connected_databases": len(discovery_engine.engines),
        "discovered_schemas": len(discovery_engine.schemas),
        "cache_enabled": config.discovery.cache.enabled,
        "auto_discover_enabled": config.discovery.auto_discover.enabled
    }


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

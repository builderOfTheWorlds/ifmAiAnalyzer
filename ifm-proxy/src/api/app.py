"""
FastAPI application for IFM Analyzer Proxy Server.
High-performance middleware for capturing transaction data.
"""
import logging
from typing import Optional
from fastapi import FastAPI, Request, Response, HTTPException, Header
from fastapi.responses import JSONResponse, PlainTextResponse
from contextlib import asynccontextmanager
import os

from ..utils.config import get_config
from ..utils.logger import setup_logging, get_logger
from ..proxy.server import TransactionProxy

# Global proxy instance
proxy: Optional[TransactionProxy] = None
config = None

# Setup logger
logger = get_logger(__name__)


def create_db_engines():
    """
    Create SQLAlchemy engines for database monitoring.
    Returns empty dict if database monitoring is disabled.
    """
    if not config.database.monitor_enabled or not config.database.connections:
        logger.info("Database monitoring disabled or no connections configured")
        return {}
    
    engines = {}
    
    try:
        from sqlalchemy import create_engine
        
        for db_conn in config.database.connections:
            try:
                logger.info(f"Creating engine for database: {db_conn.name}")
                
                engine = create_engine(
                    db_conn.get_connection_string(),
                    pool_size=db_conn.pool_size,
                    max_overflow=db_conn.max_overflow,
                    pool_pre_ping=True,
                    pool_recycle=3600
                )
                
                # Test connection
                with engine.connect() as conn:
                    conn.execute("SELECT 1")
                
                engines[db_conn.name] = engine
                logger.info(f"Successfully connected to database: {db_conn.name}")
                
            except Exception as e:
                logger.error(f"Failed to connect to database {db_conn.name}: {e}")
                # Continue with other databases
                
    except ImportError:
        logger.warning("SQLAlchemy not installed - database monitoring will be disabled")
    
    return engines


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown"""
    global proxy, config
    
    # Startup
    logger.info("="*70)
    logger.info("Starting IFM Analyzer Proxy Server")
    logger.info("="*70)

    try:
        # Load configuration
        config_path = os.getenv('CONFIG_PATH', None)
        config = get_config(config_path)
        
        logger.info(f"Service: {config.service.name} v{config.service.version}")
        logger.info(f"Listening on: {config.service.host}:{config.service.port}")
        logger.info(f"Target endpoint: {config.target.endpoint}")
        logger.info(f"Data capture: {'enabled' if config.proxy.capture_enabled else 'disabled'}")
        logger.info(f"Database monitoring: {'enabled' if config.database.monitor_enabled else 'disabled'}")

        # Create database engines if monitoring is enabled
        db_engines = create_db_engines()
        if db_engines:
            logger.info(f"Database engines created: {list(db_engines.keys())}")

        # Initialize proxy
        logger.info("Initializing transaction proxy...")
        proxy = TransactionProxy(config, db_engines)
        await proxy.start()

        logger.info("="*70)
        logger.info("IFM Analyzer Proxy Server started successfully!")
        logger.info("="*70)

    except Exception as e:
        logger.error(f"Failed to start proxy server: {e}", exc_info=True)
        raise

    yield  # Server is running

    # Shutdown
    logger.info("="*70)
    logger.info("Shutting down IFM Analyzer Proxy Server...")
    logger.info("="*70)

    if proxy:
        await proxy.stop()
    
    logger.info("Proxy server stopped successfully")


# Create FastAPI app
app = FastAPI(
    title="IFM Analyzer Proxy",
    description="High-performance transaction proxy for ML-based input/output analysis",
    version="1.0.0",
    lifespan=lifespan
)


def check_api_key(api_key: Optional[str] = Header(None, alias="X-API-Key")):
    """Check API key if security is enabled"""
    if config and config.security.api_key:
        if api_key != config.security.api_key:
            raise HTTPException(status_code=401, detail="Invalid API key")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ifm-proxy",
        "version": config.service.version if config else "unknown"
    }


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint"""
    if not proxy:
        raise HTTPException(status_code=503, detail="Proxy not initialized")
    
    return {
        "status": "ready",
        "service": "ifm-proxy",
        "version": config.service.version if config else "unknown"
    }


@app.get("/stats")
async def get_statistics():
    """Get proxy statistics"""
    if not proxy:
        return JSONResponse(
            status_code=503,
            content={"error": "Proxy not initialized"}
        )

    stats = proxy.get_statistics()
    return JSONResponse(content=stats)


@app.post("/receive/json")
async def receive_json_transaction(request: Request):
    """
    Receive JSON transaction, forward it, and capture data.
    This is the main transaction endpoint for JSON format.
    """
    if not proxy:
        return JSONResponse(
            status_code=503,
            content={"error": "Proxy not initialized"}
        )

    try:
        # Get request details
        body = await request.body()
        headers = dict(request.headers)

        # Handle transaction (proxy will forward and capture)
        status_code, response_body, response_headers = await proxy.handle_transaction(
            request_body=body,
            content_type='application/json',
            headers=headers
        )

        # Return response from target application
        return Response(
            content=response_body,
            status_code=status_code,
            headers=response_headers,
            media_type='application/json'
        )

    except Exception as e:
        logger.error(f"Error handling JSON transaction: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )


@app.post("/receive/xml")
async def receive_xml_transaction(request: Request):
    """
    Receive XML transaction, forward it, and capture data.
    This is the main transaction endpoint for XML format.
    """
    if not proxy:
        return PlainTextResponse(
            status_code=503,
            content="Proxy not initialized"
        )

    try:
        # Get request details
        body = await request.body()
        headers = dict(request.headers)

        # Handle transaction (proxy will forward and capture)
        status_code, response_body, response_headers = await proxy.handle_transaction(
            request_body=body,
            content_type='application/xml',
            headers=headers
        )

        # Return response from target application
        return Response(
            content=response_body,
            status_code=status_code,
            headers=response_headers,
            media_type='application/xml'
        )

    except Exception as e:
        logger.error(f"Error handling XML transaction: {e}", exc_info=True)
        return PlainTextResponse(
            status_code=500,
            content=f"Error: {str(e)}"
        )


@app.post("/{path:path}")
async def receive_any_transaction(request: Request, path: str):
    """
    Catch-all endpoint for any POST request.
    Forwards to the target application and captures data.
    """
    if not proxy:
        return JSONResponse(
            status_code=503,
            content={"error": "Proxy not initialized"}
        )

    try:
        # Get request details
        body = await request.body()
        headers = dict(request.headers)
        content_type = request.headers.get('content-type', 'application/json')

        # Build forward URL with path
        base_url = config.target.endpoint.rstrip('/')
        # If the base_url already has a path, don't duplicate
        if '/receive/' in base_url:
            # Use the full base URL as-is for /receive/* endpoints
            forward_url = base_url
        else:
            # Append the path for other endpoints
            forward_url = f"{base_url}/{path}"

        logger.debug(f"Forwarding request to: {forward_url}")

        # Handle transaction (proxy will forward and capture)
        status_code, response_body, response_headers = await proxy.handle_transaction(
            request_body=body,
            content_type=content_type,
            headers=headers,
            forward_url=forward_url
        )

        # Return response from target application
        return Response(
            content=response_body,
            status_code=status_code,
            headers=response_headers,
            media_type=content_type
        )

    except Exception as e:
        logger.error(f"Error handling transaction on path {path}: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )


def main():
    """Main entry point for running the service"""
    import uvicorn
    
    # Load config early to setup logging
    global config
    config_path = os.getenv('CONFIG_PATH', None)
    config = get_config(config_path)
    
    # Setup logging
    setup_logging(
        log_level=config.service.log_level,
        log_file=config.service.log_file,
        log_rotation=config.service.log_rotation,
        log_retention_days=config.service.log_retention_days,
        service_name=config.service.name
    )
    
    logger.info(f"Starting {config.service.name} v{config.service.version}")
    
    # Run server
    uvicorn.run(
        app,
        host=config.service.host,
        port=config.service.port,
        log_level=config.service.log_level.lower(),
        access_log=True
    )


if __name__ == "__main__":
    main()

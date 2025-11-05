"""
FastAPI application for IFM ML Trainer service.
Provides REST API for model training, management, and predictions.
"""
import logging
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from ..utils import get_config, setup_logging, get_logger
from ..trainer import ModelTrainer, ModelRegistry

# Initialize config and logging
config = get_config()
setup_logging(
    level=config.logging.level,
    log_file=config.logging.file,
    log_format=config.logging.format,
    max_bytes=config.logging.max_bytes,
    backup_count=config.logging.backup_count,
    console=config.logging.console
)

logger = get_logger(__name__)

# Create FastAPI app
app = FastAPI(
    title="IFM ML Trainer API",
    description="Machine Learning training service for IFM Analyzer",
    version="1.0.0"
)

# Global state
trainer = None
registry = None
training_in_progress = False
last_training_time = None
auto_train_task = None


# Request/Response Models
class TrainingRequest(BaseModel):
    """Request to trigger training"""
    force: bool = Field(False, description="Force training even if recently trained")
    model_type: Optional[str] = Field(None, description="Model type override (xgboost, random_forest)")


class TrainingResponse(BaseModel):
    """Training result response"""
    status: str
    message: str
    metrics: Optional[Dict[str, Any]] = None
    model_id: Optional[str] = None
    duration_seconds: Optional[float] = None


class PredictionRequest(BaseModel):
    """Prediction request"""
    transactions: List[Dict[str, Any]]


class PredictionResponse(BaseModel):
    """Prediction response"""
    predictions: List[List[float]]
    model_id: str
    timestamp: str


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    service: str
    timestamp: str
    models_available: bool
    training_in_progress: bool
    last_training_time: Optional[str]


# Startup/Shutdown
@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    global trainer, registry, auto_train_task
    
    logger.info("="*70)
    logger.info("STARTING IFM ML TRAINER SERVICE")
    logger.info("="*70)
    logger.info(f"Config: {config.server.host}:{config.server.port}")
    logger.info(f"Model type: {config.model.type}")
    logger.info(f"Data path: {config.training.data_path}")
    logger.info(f"Model output: {config.training.model_output}")
    
    # Initialize trainer
    trainer = ModelTrainer(config)
    
    # Initialize model registry
    models_path = Path(config.training.model_output)
    registry = ModelRegistry(models_path)
    
    # Try to load existing model
    if trainer.load_latest_model():
        logger.info("Loaded existing model successfully")
    else:
        logger.info("No existing model found - training will be required")
    
    # Start auto-training if enabled
    if config.training.auto_train.get('enabled', False):
        logger.info("Auto-training enabled")
        auto_train_task = asyncio.create_task(auto_training_loop())
    
    logger.info("Service started successfully")
    logger.info("="*70)


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global auto_train_task
    
    logger.info("Shutting down service...")
    
    if auto_train_task:
        auto_train_task.cancel()
    
    logger.info("Service shutdown complete")


# API Endpoints
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ifm-ml-trainer",
        "timestamp": datetime.now().isoformat(),
        "models_available": trainer.model is not None,
        "training_in_progress": training_in_progress,
        "last_training_time": last_training_time.isoformat() if last_training_time else None
    }


@app.post("/train", response_model=TrainingResponse)
async def trigger_training(
    request: TrainingRequest,
    background_tasks: BackgroundTasks
):
    """
    Trigger model training.
    Training runs in background.
    """
    global training_in_progress, last_training_time
    
    if training_in_progress:
        raise HTTPException(
            status_code=409,
            detail="Training already in progress"
        )
    
    # Check if training needed
    if not request.force and last_training_time:
        time_since_last = datetime.now() - last_training_time
        min_interval = timedelta(hours=config.training.auto_train.get('interval_hours', 24))
        
        if time_since_last < min_interval:
            return {
                "status": "skipped",
                "message": f"Training was run {time_since_last.total_seconds() / 3600:.1f} hours ago. Use force=true to override.",
                "metrics": None
            }
    
    # Start training in background
    background_tasks.add_task(run_training, request.model_type)
    
    return {
        "status": "started",
        "message": "Training started in background",
        "metrics": None
    }


@app.get("/training/status")
async def get_training_status():
    """Get current training status"""
    return {
        "training_in_progress": training_in_progress,
        "last_training_time": last_training_time.isoformat() if last_training_time else None
    }


@app.get("/models")
async def list_models(
    limit: int = Query(10, ge=1, le=100),
    sort_by: str = Query("timestamp")
):
    """List all registered models"""
    if registry is None:
        raise HTTPException(status_code=500, detail="Registry not initialized")
    
    models = registry.list_models(limit=limit, sort_by=sort_by)
    
    return {
        "models": models,
        "total": len(models)
    }


@app.get("/models/latest")
async def get_latest_model():
    """Get latest model info including field metadata"""
    if registry is None:
        raise HTTPException(status_code=500, detail="Registry not initialized")
    
    model = registry.get_latest_model()
    
    if model is None:
        raise HTTPException(status_code=404, detail="No models available")
    
    return model


@app.get("/models/{model_id}")
async def get_model_info(model_id: str):
    """Get specific model info"""
    if registry is None:
        raise HTTPException(status_code=500, detail="Registry not initialized")
    
    model = registry.get_model_by_id(model_id)
    
    if model is None:
        raise HTTPException(status_code=404, detail=f"Model {model_id} not found")
    
    return model


@app.get("/models/stats")
async def get_model_stats():
    """Get model registry statistics"""
    if registry is None:
        raise HTTPException(status_code=500, detail="Registry not initialized")
    
    return registry.get_model_stats()


@app.post("/predict", response_model=PredictionResponse)
async def make_predictions(request: PredictionRequest):
    """
    Make predictions on transactions using the latest model.
    
    Expects request body:
    {
        "transactions": [
            {
                "input_payload": {...},
                "input_format": "json",
                "timestamp": "...",
                "response_status": 200,
                "latency_ms": 0
            }
        ]
    }
    
    Returns:
    {
        "predictions": [[...]],  # List of prediction arrays
        "model_id": "model_123",
        "timestamp": "2025-01-01T00:00:00"
    }
    """
    if trainer.model is None:
        raise HTTPException(
            status_code=503,
            detail="No trained model available. Please train a model first."
        )
    
    try:
        logger.debug(f"Received prediction request for {len(request.transactions)} transaction(s)")
        
        predictions = trainer.predict(request.transactions)
        
        # Convert to list format
        predictions_list = predictions.tolist()
        if len(predictions.shape) == 1:
            # Single output dimension - wrap each prediction in a list
            predictions_list = [[p] for p in predictions_list]
        
        logger.debug(f"Generated {len(predictions_list)} prediction(s)")
        
        return {
            "predictions": predictions_list,
            "model_id": registry.get_latest_model()['model_id'] if registry else "unknown",
            "timestamp": datetime.now().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Prediction error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# Background Tasks
async def run_training(model_type_override: Optional[str] = None):
    """Run training in background"""
    global training_in_progress, last_training_time, trainer
    
    training_in_progress = True
    
    try:
        logger.info("Starting training job...")
        
        # Override model type if requested
        if model_type_override:
            original_type = trainer.config.model.type
            trainer.config.model.type = model_type_override
            logger.info(f"Model type overridden: {original_type} -> {model_type_override}")
        
        # Run training
        metrics = trainer.train_from_captured_data()
        
        if metrics['status'] == 'success':
            logger.info(f"Training completed successfully")
            
            # Register model
            if registry:
                # Get field information from feature extractor
                input_fields, output_fields = [], []
                if trainer.feature_extractor:
                    input_fields, output_fields = trainer.feature_extractor.get_feature_names()
                
                model_id = registry.register_model(
                    model_file=metrics['model_file'],
                    feature_file=metrics['feature_extractor_file'],
                    metrics=metrics,
                    metadata={
                        'model_type': trainer.config.model.type,
                        'training_config': {
                            'validation_split': trainer.config.training.validation_split,
                            'test_split': trainer.config.training.test_split
                        },
                        'input_fields': input_fields,
                        'output_fields': output_fields
                    }
                )
                logger.info(f"Model registered: {model_id}")
            
            last_training_time = datetime.now()
        else:
            logger.error(f"Training failed: {metrics.get('error')}")
    
    except Exception as e:
        logger.error(f"Training error: {e}", exc_info=True)
    
    finally:
        training_in_progress = False


async def auto_training_loop():
    """Background task for automatic training"""
    logger.info("Auto-training loop started")
    
    check_interval = config.training.auto_train.get('check_interval_seconds', 3600)
    training_interval = config.training.auto_train.get('interval_hours', 24)
    min_transactions = config.training.auto_train.get('min_transactions', 100)
    
    while True:
        try:
            await asyncio.sleep(check_interval)
            
            # Skip if training in progress
            if training_in_progress:
                logger.debug("Auto-training skipped: training already in progress")
                continue
            
            # Check if enough time has passed
            if last_training_time:
                time_since_last = datetime.now() - last_training_time
                if time_since_last.total_seconds() < training_interval * 3600:
                    logger.debug("Auto-training skipped: not enough time since last training")
                    continue
            
            # Check if enough transactions available
            data_dir = Path(config.training.data_path)
            if data_dir.exists():
                json_files = list(data_dir.glob("transactions_*.json"))
                
                # Rough estimate of transaction count
                if len(json_files) == 0:
                    logger.debug("Auto-training skipped: no transaction files found")
                    continue
            
            logger.info("Auto-training triggered")
            await run_training()
        
        except asyncio.CancelledError:
            logger.info("Auto-training loop cancelled")
            break
        except Exception as e:
            logger.error(f"Error in auto-training loop: {e}", exc_info=True)
            # Continue loop even on error


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc)
        }
    )

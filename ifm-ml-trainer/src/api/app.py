"""
FastAPI application for IFM ML Trainer service.
Provides REST API for model training, management, and predictions.
Enhanced with SHAP analysis and field dependency endpoints.
"""
import logging
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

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


@app.get("/analysis/feature-importance")
async def get_feature_importance(
    top_n: int = Query(20, ge=1, le=100, description="Number of top features to return")
):
    """
    Get feature importance rankings from the trained model.
    Returns the most important features based on SHAP values or model feature importance.
    """
    if trainer is None or trainer.model is None:
        raise HTTPException(status_code=503, detail="No trained model available")

    feature_importance = trainer.get_feature_importance()

    if not feature_importance:
        # Try to get from model directly
        if hasattr(trainer.model, 'feature_importances_'):
            importances = trainer.model.feature_importances_
            input_features, _ = trainer.feature_extractor.get_feature_names()

            feature_importance = {}
            for i, importance in enumerate(importances):
                if i < len(input_features):
                    feature_importance[input_features[i]] = float(importance)

    if not feature_importance:
        raise HTTPException(status_code=404, detail="Feature importance not available")

    # Sort by importance
    sorted_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)

    return {
        "top_features": dict(sorted_features[:top_n]),
        "total_features": len(feature_importance),
        "model_type": trainer.model_type,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/analysis/field-dependencies")
async def get_field_dependencies(
    min_strength: float = Query(0.01, ge=0.0, le=1.0, description="Minimum dependency strength")
):
    """
    Get field dependency matrix showing which input fields affect which output fields.
    Uses SHAP values to determine dependency strength.
    """
    if trainer is None or trainer.model is None:
        raise HTTPException(status_code=503, detail="No trained model available")

    if trainer.shap_values is None:
        raise HTTPException(
            status_code=404,
            detail="SHAP values not available. Enable SHAP analysis in config."
        )

    # Get feature names
    input_features, output_features = trainer.feature_extractor.get_feature_names()

    # Compute dependency matrix from SHAP values
    shap_values = trainer.shap_values
    if len(shap_values.shape) == 2:
        # Average absolute SHAP values
        importance = np.abs(shap_values).mean(axis=0)
    else:
        importance = np.abs(shap_values).mean()

    # Create dependency matrix
    dependencies = []
    for i, input_field in enumerate(input_features):
        if i < len(importance):
            strength = float(importance[i])
            if strength >= min_strength:
                dependencies.append({
                    'input_field': input_field,
                    'strength': strength,
                    'normalized_strength': strength / importance.max() if importance.max() > 0 else 0
                })

    # Sort by strength
    dependencies.sort(key=lambda x: x['strength'], reverse=True)

    return {
        'dependencies': dependencies,
        'total_dependencies': len(dependencies),
        'min_strength': min_strength,
        'input_fields': input_features,
        'output_fields': output_features,
        'timestamp': datetime.now().isoformat()
    }


@app.get("/analysis/shap-values")
async def get_shap_explanation(
    transaction_id: Optional[str] = Query(None, description="Transaction ID to explain")
):
    """
    Get SHAP values explaining predictions.
    If transaction_id provided, explains that specific prediction.
    Otherwise returns summary SHAP statistics.
    """
    if trainer is None or trainer.model is None:
        raise HTTPException(status_code=503, detail="No trained model available")

    if trainer.shap_explainer is None:
        raise HTTPException(
            status_code=404,
            detail="SHAP explainer not available. Enable SHAP analysis in config."
        )

    if transaction_id:
        # TODO: Implement per-transaction explanation
        # Would need to store transactions or load from data
        raise HTTPException(
            status_code=501,
            detail="Per-transaction SHAP explanation not yet implemented"
        )

    # Return summary SHAP values
    if trainer.shap_values is None:
        raise HTTPException(status_code=404, detail="SHAP values not computed")

    input_features, _ = trainer.feature_extractor.get_feature_names()

    # Compute mean absolute SHAP values
    mean_shap = np.abs(trainer.shap_values).mean(axis=0)

    shap_summary = {}
    for i, feature in enumerate(input_features):
        if i < len(mean_shap):
            shap_summary[feature] = float(mean_shap[i])

    # Sort by SHAP value
    sorted_shap = sorted(shap_summary.items(), key=lambda x: x[1], reverse=True)

    return {
        'shap_values': dict(sorted_shap[:50]),  # Top 50
        'total_features': len(shap_summary),
        'timestamp': datetime.now().isoformat()
    }


@app.get("/training/progress")
async def get_training_progress():
    """
    Get real-time training progress.
    Returns current training step and estimated time remaining.
    """
    if not training_in_progress:
        return {
            'training_in_progress': False,
            'message': 'No training currently in progress'
        }

    # TODO: Implement real-time progress tracking
    # Would require updating trainer to report progress
    return {
        'training_in_progress': True,
        'current_step': 'unknown',
        'percent_complete': 0,
        'eta_seconds': None,
        'message': 'Training in progress (detailed progress tracking not yet implemented)'
    }


@app.get("/training/learning-curves")
async def get_learning_curves():
    """
    Get learning curve data showing training history.
    Useful for diagnosing overfitting/underfitting.
    """
    if trainer is None:
        raise HTTPException(status_code=503, detail="Trainer not initialized")

    if not trainer.learning_curves:
        raise HTTPException(
            status_code=404,
            detail="Learning curves not available. Train a model first."
        )

    return {
        'learning_curves': trainer.learning_curves,
        'timestamp': datetime.now().isoformat()
    }


@app.get("/models/compare")
async def compare_models(
    model_id1: str = Query(..., description="First model ID"),
    model_id2: str = Query(..., description="Second model ID")
):
    """
    Compare metrics between two model versions.
    """
    if registry is None:
        raise HTTPException(status_code=500, detail="Registry not initialized")

    model1 = registry.get_model_by_id(model_id1)
    model2 = registry.get_model_by_id(model_id2)

    if model1 is None:
        raise HTTPException(status_code=404, detail=f"Model {model_id1} not found")

    if model2 is None:
        raise HTTPException(status_code=404, detail=f"Model {model_id2} not found")

    # Compare metrics
    comparison = {
        'model1': {
            'model_id': model_id1,
            'metrics': model1.get('metrics', {}),
            'timestamp': model1.get('timestamp')
        },
        'model2': {
            'model_id': model_id2,
            'metrics': model2.get('metrics', {}),
            'timestamp': model2.get('timestamp')
        },
        'differences': {}
    }

    # Calculate metric differences
    metrics1 = model1.get('metrics', {}).get('test_metrics', {})
    metrics2 = model2.get('metrics', {}).get('test_metrics', {})

    for metric in ['r2_score', 'mae', 'rmse', 'mse']:
        if metric in metrics1 and metric in metrics2:
            diff = metrics1[metric] - metrics2[metric]
            comparison['differences'][metric] = {
                'absolute_diff': diff,
                'percent_change': (diff / metrics2[metric] * 100) if metrics2[metric] != 0 else 0
            }

    return comparison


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

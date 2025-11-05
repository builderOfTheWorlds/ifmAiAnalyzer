# Bug Fix: Query Engine Not Initialized

## Problem
When sending a query to the NLQ service `/query` endpoint, the following error was returned:

```json
{
  "error": "Query engine not initialized",
  "query_type": "prediction",
  "response": "The model is not loaded. Please ensure training has been completed.",
  "success": false
}
```

## Root Causes

### 1. **Incorrect Configuration Paths (Local vs Docker)**
The `config/config.yaml` was configured for Docker deployment but being used for local development:

- `models_path: "/app/models"` → Should be `"./models"` for local
- `ml_trainer.url: "http://ifm-ml-trainer:5688"` → Should be `"http://localhost:5688"` for local
- `logging.file: "/app/logs/nlq-service.log"` → Should be `"./logs/nlq-service.log"` for local

### 2. **Broken Local Model Loading Fallback**
The `IFMPredictor._load_model_local()` method had a critical bug:

```python
# OLD CODE (BROKEN)
from src.trainer.engine import ModelTrainer as IFMModelTrainer
self.model_trainer = IFMModelTrainer(self.config)
```

**Problem**: The NLQ service doesn't have a `src.trainer` module - that's in the ML Trainer service! This import would always fail, preventing local model loading.

### 3. **Cross-Service Dependency**
The predictor was trying to use `ModelTrainer` class from the ML Trainer service, creating an unnecessary cross-service code dependency. The NLQ service should be able to load pickled models independently.

## Solutions Applied

### Fix 1: Updated config.yaml for Local Development
Changed paths to work in local development environment:

```yaml
nlq:
  models_path: "./models"  # Changed from "/app/models"

services:
  ml_trainer:
    url: "http://localhost:5688"  # Changed from "http://ifm-ml-trainer:5688"

logging:
  file: "./logs/nlq-service.log"  # Changed from "/app/logs/nlq-service.log"
```

### Fix 2: Rewrote Local Model Loading
Replaced the broken `_load_model_local()` to load pickle files directly:

```python
def _load_model_local(self) -> bool:
    """Fallback: Load model locally if ML Trainer service is unavailable"""
    import pickle
    
    models_path = Path(self.config.nlq.models_path)
    model_file = models_path / "model_latest.pkl"
    feature_file = models_path / "feature_extractor_latest.pkl"
    
    # Load model directly from pickle
    with open(model_file, 'rb') as f:
        self.model = pickle.load(f)
    
    # Load feature extractor directly from pickle
    with open(feature_file, 'rb') as f:
        self.feature_extractor = pickle.load(f)
    
    self.is_loaded = True
    return True
```

### Fix 3: Updated Prediction Logic
Modified `_predict_local()` to use the model directly instead of through ModelTrainer:

```python
# Extract features using feature_extractor
X, _ = self.feature_extractor.transform([transaction])

# Predict using model directly
raw_predictions = self.model.predict(X)
```

### Fix 4: Removed ModelTrainer Dependency
Changed `self.model_trainer` to `self.model` throughout the predictor code, eliminating the cross-service dependency.

## How the Fixed Flow Works

1. **Query arrives** at `/query` endpoint
2. **QueryEngine** tries to initialize by calling `predictor.load_model()`
3. **Predictor** first attempts to connect to ML Trainer service at `http://localhost:5688`
4. **If ML Trainer is unavailable** (ConnectionError), it falls back to local loading
5. **Local loading** now directly loads `./models/model_latest.pkl` and `./models/feature_extractor_latest.pkl`
6. **Model is ready** and queries can be processed

## Testing the Fix

### Start the NLQ Service
```bash
cd C:\Users\matt\PycharmProjects\ifmAiAnalyzer\ifm-nlq-service
python start.py
```

### Check Health
```bash
curl http://localhost:5689/health
```

Should return:
```json
{
  "status": "healthy",
  "engine_initialized": true,
  "model_loaded": true,
  ...
}
```

### Test a Query
```bash
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d "{\"query\": \"What will transactionAmount be if partyKey=12345?\"}"
```

## Files Modified

1. `config/config.yaml` - Updated paths for local development
2. `src/nlq/predictor.py` - Rewrote local model loading and prediction logic

## Important Notes

- **Docker vs Local**: Keep `config.docker.yaml` for Docker deployments with `/app/...` paths
- **Model Files**: Ensure `./models/model_latest.pkl` and `./models/feature_extractor_latest.pkl` exist
- **ML Trainer Service**: The NLQ service can now work independently without the ML Trainer service running
- **Service Communication**: If ML Trainer IS running, it will be used first; local loading is a fallback

## Model Information

The loaded model is an **XGBoost Multi-Output Regressor** trained on 2,743 transactions:
- Feature dimensions: 119
- Training R²: 1.0
- Test R²: 1.0
- Model type: `xgboost`

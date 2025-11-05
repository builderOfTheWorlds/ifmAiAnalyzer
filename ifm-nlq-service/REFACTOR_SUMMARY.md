# NLQ Service Refactoring Summary

## Overview
The NLQ service has been refactored to process natural language queries and send them to the ML Trainer service's `/predict` endpoint for predictions, instead of loading and using models locally.

## Changes Made

### 1. **src/nlq/predictor.py** - Complete Rewrite
**Previous Behavior:**
- Loaded models locally from disk
- Made predictions using local model inference
- Had fallback logic to try ML Trainer service if local model failed

**New Behavior:**
- Primary mode: Calls ML Trainer service `/predict` endpoint
- Formats single queries as transactions wrapped in a list
- Transforms ML Trainer responses into NLQ format
- Returns immediate errors if ML Trainer is unavailable (no local fallback)
- Retrieves field metadata from ML Trainer's model registry

**Key Changes:**
```python
# Old: Local model loading
def load_model(self) -> bool:
    # Load pickle files from disk
    self.model = pickle.load(...)
    self.feature_extractor = pickle.load(...)

# New: Check ML Trainer availability
def load_model(self) -> bool:
    # Check if ML Trainer has a model via /models/latest endpoint
    response = requests.get(f"{self.ml_trainer_url}/models/latest")
    return response.status_code == 200
```

```python
# Old: Local prediction
def predict(self, fields, target_field):
    X, _ = self.feature_extractor.transform([transaction])
    predictions = self.model.predict(X)
    return self._decode_predictions(predictions)

# New: Remote prediction via ML Trainer
def predict(self, fields, target_field):
    transaction = self._format_transaction(fields)
    response = requests.post(
        f"{self.ml_trainer_url}/predict",
        json={"transactions": [transaction]}  # Wrapped in list
    )
    return self._transform_ml_response(response.json())
```

**New Methods:**
- `_format_transaction()`: Converts field dict to transaction structure
- `_transform_ml_response()`: Converts ML Trainer response to NLQ format
- `_format_value()`: Formats prediction values for display
- `_calculate_confidence()`: Calculates confidence based on field coverage

**Removed:**
- `_load_model_local()`: No local model fallback
- `_predict_local()`: No local prediction
- `_decode_predictions()`: Response transformation now handles this
- `explain_prediction()`: Marked as not implemented (requires ML Trainer /explain endpoint)

### 2. **src/nlq/query_engine.py** - Response Mode Enhancement
**Changes:**
- Added conditional response generation based on `response_mode` config
- `response_mode: "ollama"` → Enhanced NLQ responses with LLM
- `response_mode: "basic"` → Simple formatted text responses
- Added `_format_basic_prediction_response()` for non-LLM responses
- Updated status endpoint to include `response_mode` and `ml_trainer_url`

**Code Addition:**
```python
def _handle_prediction(self, parsed_query):
    # ... get prediction_result ...
    
    # Generate response based on config
    response_mode = self.config.nlq.response_mode
    
    if response_mode == 'ollama':
        # Enhanced response with LLM
        response = response_gen.generate_prediction_response(...)
    else:
        # Basic formatted response
        response = self._format_basic_prediction_response(...)
```

### 3. **ifm-ml-trainer/src/api/app.py** - Field Metadata Enhancement
**Changes:**
- Updated model registration to include field metadata (input_fields, output_fields)
- Enhanced `/predict` endpoint documentation
- Improved logging for prediction requests

**Code Addition:**
```python
# During model registration in run_training()
if trainer.feature_extractor:
    input_fields = sorted(trainer.feature_extractor.input_field_vocab.keys())
    output_fields = sorted(trainer.feature_extractor.output_field_vocab.keys())

model_id = registry.register_model(
    model_file=metrics['model_file'],
    feature_file=metrics['feature_extractor_file'],
    metrics=metrics,
    metadata={
        'model_type': trainer.config.model.type,
        'training_config': {...},
        'input_fields': input_fields,      # NEW
        'output_fields': output_fields     # NEW
    }
)
```

## Configuration Used

### NLQ Service (config/config.yaml)
```yaml
nlq:
  response_mode: "ollama"  # "ollama" for enhanced, "basic" for simple

services:
  ml_trainer:
    url: "http://localhost:5688"
    timeout: 30
```

### ML Trainer Service (config/config.yaml)
```yaml
server:
  host: "0.0.0.0"
  port: 5688
```

## Request/Response Flow

### 1. User Query to NLQ Service
```
POST /query
{
  "query": "What will transactionAmount be if partyKey=12345?"
}
```

### 2. NLQ Processes Query
- Parses natural language query → extracts fields
- Identified: `fields = {"partyKey": "12345"}`, `target_field = "transactionAmount"`

### 3. NLQ Calls ML Trainer
```
POST http://localhost:5688/predict
{
  "transactions": [
    {
      "input_payload": {"partyKey": "12345"},
      "input_format": "json",
      "timestamp": "2025-11-04T...",
      "response_status": 200,
      "latency_ms": 0
    }
  ]
}
```

### 4. ML Trainer Responds
```json
{
  "predictions": [[1500.50]],
  "model_id": "model_20251104_071832",
  "timestamp": "2025-11-04T12:00:00"
}
```

### 5. NLQ Transforms Response
```python
# Maps prediction array to field names using model metadata
predictions = {
  "transactionAmount": 1500.50
}
```

### 6. NLQ Generates Final Response
**If response_mode = "ollama":**
```
"Based on the input partyKey=12345, the predicted transactionAmount is 1500.50 
with 85% confidence using model model_20251104_071832."
```

**If response_mode = "basic":**
```
"Predicted transactionAmount: 1500.50 (confidence: 85.00%, model: model_20251104_071832)"
```

### 7. Final Response to User
```json
{
  "success": true,
  "query_type": "prediction",
  "result": {
    "predictions": {"transactionAmount": 1500.50},
    "confidence": 0.85,
    "model_id": "model_20251104_071832",
    "input_fields": {"partyKey": "12345"},
    "target_field": "transactionAmount"
  },
  "response": "<generated response based on mode>",
  "timestamp": "2025-11-04T12:00:01",
  "processing_time_ms": 245.3
}
```

## Error Handling

### ML Trainer Unavailable
**Before:** Would fall back to local model
**Now:** Returns immediate error
```json
{
  "success": false,
  "error": "Cannot connect to ML Trainer service",
  "predictions": {},
  "confidence": 0.0
}
```

### No Model Available
```json
{
  "success": false,
  "error": "ML Trainer service has no trained model available",
  "predictions": {},
  "confidence": 0.0
}
```

### Prediction Failure
```json
{
  "success": false,
  "error": "ML Trainer service error: 500",
  "predictions": {},
  "confidence": 0.0
}
```

## Benefits of Refactoring

1. **Separation of Concerns**
   - NLQ Service: Natural language processing and response generation
   - ML Trainer: Model training and inference
   - Clear service boundaries

2. **Single Source of Truth**
   - Models only loaded in ML Trainer
   - No model synchronization issues
   - Field metadata managed by ML Trainer

3. **Simplified Deployment**
   - NLQ Service doesn't need model files
   - Smaller container size for NLQ
   - Models can be updated without redeploying NLQ

4. **Better Scalability**
   - ML Trainer can be scaled independently
   - Multiple NLQ instances can share one ML Trainer
   - Model loading overhead centralized

5. **Configuration-Based Response Enhancement**
   - Easy to toggle between basic and enhanced responses
   - Can disable Ollama if not needed
   - Faster responses with "basic" mode

## Testing Recommendations

### 1. Unit Tests
```python
# Test predictor with mocked requests
def test_predict_calls_ml_trainer():
    with mock.patch('requests.post') as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {...}
        
        result = predictor.predict({"partyKey": "123"})
        
        assert result['success'] == True
        assert 'predictions' in result
```

### 2. Integration Tests
```python
# Test full flow with both services running
def test_query_endpoint_integration():
    response = client.post("/query", json={
        "query": "What will amount be if party=123?"
    })
    
    assert response.status_code == 200
    assert response.json()['success'] == True
```

### 3. Manual Testing Checklist
- [ ] Start ML Trainer service
- [ ] Train a model (POST /train)
- [ ] Verify model available (GET /models/latest)
- [ ] Start NLQ service
- [ ] Send prediction query (POST /query)
- [ ] Verify response format
- [ ] Test with response_mode="ollama"
- [ ] Test with response_mode="basic"
- [ ] Stop ML Trainer and verify error handling
- [ ] Check logs for proper error messages

## Migration Notes

### For Existing Deployments
1. Update both services simultaneously
2. Ensure ML Trainer has trained models before deploying NLQ
3. Update config files with correct service URLs
4. Remove old model files from NLQ service (optional cleanup)
5. Test connectivity between services before production

### Environment Variables
Consider adding:
```bash
ML_TRAINER_URL=http://ml-trainer:5688
NLQ_RESPONSE_MODE=ollama  # or "basic"
```

## Future Enhancements

### Potential Improvements
1. **Add /explain endpoint to ML Trainer**
   - Implement SHAP-based explanations
   - Update NLQ predictor to use it

2. **Caching Layer**
   - Cache frequent predictions in NLQ
   - Redis or in-memory cache
   - TTL-based invalidation

3. **Batch Predictions**
   - Support multiple queries in one request
   - More efficient for bulk operations

4. **Async Communication**
   - Use message queue for long-running predictions
   - WebSocket updates for progress

5. **Model Versioning in Requests**
   - Allow specifying model version in query
   - Compare predictions across models

6. **Health Checks**
   - Deep health check that tests prediction
   - Verify model is actually working

## Files Modified

```
ifm-nlq-service/
├── src/nlq/
│   ├── predictor.py          ✏️ REWRITTEN
│   └── query_engine.py       ✏️ MODIFIED
└── REFACTOR_SUMMARY.md        ✨ NEW

ifm-ml-trainer/
└── src/api/
    └── app.py                 ✏️ MODIFIED
```

## Rollback Plan

If issues arise:
1. Keep old predictor.py as `predictor.py.backup`
2. Restore from backup
3. Update query_engine.py to remove response_mode logic
4. Redeploy NLQ service

## Support

For issues or questions:
- Check logs in `./logs/nlq-service.log`
- Verify ML Trainer is running: `curl http://localhost:5688/health`
- Check model availability: `curl http://localhost:5688/models/latest`
- Review config: `cat config/config.yaml`

---

**Refactoring Date:** November 4, 2025
**Status:** ✅ Complete
**Tested:** ⏳ Pending

# Quick Test Guide - NLQ to ML Trainer Integration

## Prerequisites
- Both services must be running
- ML Trainer must have a trained model

## 1. Start ML Trainer
```bash
cd C:\Users\matt\PycharmProjects\ifmAiAnalyzer\ifm-ml-trainer
python main.py
```

Expected output:
```
INFO - STARTING IFM ML TRAINER SERVICE
INFO - Config: 0.0.0.0:5688
INFO - Service started successfully
```

## 2. Verify ML Trainer Has Model
```bash
curl http://localhost:5688/models/latest
```

Expected response:
```json
{
  "model_id": "model_20251104_071832",
  "model_file": "./models/model_20251104_071832.pkl",
  "feature_file": "./models/feature_extractor_20251104_071832.pkl",
  "timestamp": "2025-11-04T07:18:32",
  "metadata": {
    "input_fields": ["partyKey", "transactionType", ...],
    "output_fields": ["transactionAmount", ...]
  }
}
```

**If 404 Error:** Train a model first
```bash
curl -X POST http://localhost:5688/train
```

## 3. Start NLQ Service
```bash
cd C:\Users\matt\PycharmProjects\ifmAiAnalyzer\ifm-nlq-service
python start.py
```

Expected output:
```
INFO - Initializing QueryEngine
INFO - Checking ML Trainer service availability...
INFO - ML Trainer has model available: model_20251104_071832
INFO - QueryEngine initialized successfully
```

## 4. Test Simple Query

### Request
```bash
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What will transactionAmount be if partyKey=12345?"
  }'
```

### Expected Response (response_mode: "basic")
```json
{
  "success": true,
  "query_type": "prediction",
  "result": {
    "predictions": {
      "transactionAmount": 1500.50
    },
    "confidence": 0.85,
    "model_id": "model_20251104_071832",
    "input_fields": {
      "partyKey": "12345"
    },
    "target_field": "transactionAmount"
  },
  "response": "Predicted transactionAmount: 1500.50 (confidence: 85.00%, model: model_20251104_071832)",
  "timestamp": "2025-11-04T12:00:00",
  "processing_time_ms": 245.3
}
```

### Expected Response (response_mode: "ollama")
```json
{
  "success": true,
  "query_type": "prediction",
  "result": {
    "predictions": {
      "transactionAmount": 1500.50
    },
    "confidence": 0.85,
    "model_id": "model_20251104_071832",
    "input_fields": {
      "partyKey": "12345"
    },
    "target_field": "transactionAmount"
  },
  "response": "Based on the provided partyKey of 12345, the model predicts a transactionAmount of 1500.50 with 85% confidence. This prediction was made using model model_20251104_071832.",
  "timestamp": "2025-11-04T12:00:00",
  "processing_time_ms": 567.8
}
```

## 5. Test Multiple Fields

### Request
```bash
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Predict amount for party 12345 and type PAYMENT"
  }'
```

### Expected Response
```json
{
  "success": true,
  "query_type": "prediction",
  "result": {
    "predictions": {
      "transactionAmount": 1500.50
    },
    "confidence": 0.92,
    "model_id": "model_20251104_071832",
    "input_fields": {
      "partyKey": "12345",
      "transactionType": "PAYMENT"
    },
    "target_field": "transactionAmount"
  },
  "response": "Predicted transactionAmount: 1500.50 (confidence: 92.00%, model: model_20251104_071832)",
  "timestamp": "2025-11-04T12:00:01",
  "processing_time_ms": 223.5
}
```

## 6. Test Direct Prediction Endpoint

### Request
```bash
curl -X POST http://localhost:5689/predict \
  -H "Content-Type: application/json" \
  -d '{
    "fields": {
      "partyKey": "12345",
      "transactionType": "PAYMENT"
    },
    "target_field": "transactionAmount"
  }'
```

### Expected Response
```json
{
  "success": true,
  "predictions": {
    "transactionAmount": 1500.50
  },
  "confidence": 0.92,
  "model_id": "model_20251104_071832",
  "raw_predictions": [1500.50]
}
```

## 7. Test Field Listing

### Request
```bash
curl http://localhost:5689/fields
```

### Expected Response
```json
{
  "input_fields": [
    "partyKey",
    "transactionType",
    "accountNumber",
    ...
  ],
  "output_fields": [
    "transactionAmount",
    "balance",
    ...
  ]
}
```

## 8. Test Status Endpoints

### NLQ Status
```bash
curl http://localhost:5689/status
```

Expected:
```json
{
  "initialized": true,
  "model_loaded": true,
  "available_query_types": ["prediction", "field_mapping", "explanation", "impact_analysis"],
  "response_mode": "basic",
  "ml_trainer_url": "http://localhost:5688"
}
```

### ML Trainer Status
```bash
curl http://localhost:5688/health
```

Expected:
```json
{
  "status": "healthy",
  "service": "ifm-ml-trainer",
  "timestamp": "2025-11-04T12:00:00",
  "models_available": true,
  "training_in_progress": false,
  "last_training_time": "2025-11-04T07:18:32"
}
```

## 9. Error Testing

### Test ML Trainer Unavailable
1. Stop ML Trainer service
2. Send query to NLQ

Expected Response:
```json
{
  "success": false,
  "query_type": "error",
  "result": null,
  "response": "An error occurred: Cannot connect to ML Trainer service",
  "timestamp": "2025-11-04T12:00:02",
  "error": "Cannot connect to ML Trainer service"
}
```

### Test No Model Available
1. Delete model files from ML Trainer
2. Restart ML Trainer
3. Send query to NLQ

Expected Response:
```json
{
  "success": false,
  "error": "ML Trainer service has no trained model available",
  "predictions": {},
  "confidence": 0.0
}
```

## 10. Switch Response Modes

### Change to Basic Mode
Edit `config/config.yaml`:
```yaml
nlq:
  response_mode: "basic"
```
Restart NLQ service.

### Change to Ollama Mode
Edit `config/config.yaml`:
```yaml
nlq:
  response_mode: "ollama"
  ollama:
    enabled: true
    host: "http://localhost:11434"
    model: "llama3.2:3b"
```
Ensure Ollama is running, then restart NLQ service.

## Common Issues

### Issue: "Connection refused" to ML Trainer
**Solution:** Check ML Trainer is running on port 5688
```bash
netstat -an | findstr 5688
```

### Issue: "No trained model available"
**Solution:** Train a model
```bash
curl -X POST http://localhost:5688/train
```

### Issue: NLQ returns 503 Service Unavailable
**Solution:** Check logs for ML Trainer connection errors
```bash
type logs\nlq-service.log | findstr ERROR
```

### Issue: Predictions are all zeros
**Solution:** Model needs more training data
1. Check data directory has transactions
2. Retrain with more data
3. Verify feature extraction worked

### Issue: Ollama responses timing out
**Solution:** 
1. Check Ollama is running: `ollama list`
2. Increase timeout in config:
```yaml
nlq:
  ollama:
    timeout: 60  # Increase from 30
```

## Logs Locations

```
NLQ Service:    ifm-nlq-service/logs/nlq-service.log
ML Trainer:     ifm-ml-trainer/logs/trainer.log
```

## Debug Commands

### Check NLQ → ML Trainer Communication
```bash
# From NLQ service logs
type logs\nlq-service.log | findstr "ML Trainer"
```

### Check Predictions in ML Trainer
```bash
# From ML Trainer logs
type logs\trainer.log | findstr "prediction"
```

### Verify Model Files
```bash
dir C:\Users\matt\PycharmProjects\ifmAiAnalyzer\ifm-ml-trainer\models
```

Should see:
- `model_latest.pkl`
- `feature_extractor_latest.pkl`
- `model_registry.json`

## Performance Benchmarks

Typical response times:
- Basic mode: 200-300ms
- Ollama mode: 500-800ms (depending on LLM)
- Direct /predict: 150-250ms

If times are much higher:
1. Check ML Trainer isn't under heavy load
2. Verify models are pre-loaded (not loading on each request)
3. Check network latency if services are remote

## Success Criteria

✅ NLQ service starts without errors
✅ ML Trainer service has trained model
✅ `/query` endpoint returns predictions
✅ Response includes model_id from ML Trainer
✅ Confidence scores are calculated
✅ Field metadata is accessible
✅ Both response modes work (basic and ollama)
✅ Error handling works when ML Trainer is down
✅ Logs show proper communication between services

---

**Quick Command Reference**
```bash
# Start ML Trainer
cd ifm-ml-trainer && python main.py

# Start NLQ
cd ifm-nlq-service && python start.py

# Test query
curl -X POST http://localhost:5689/query -H "Content-Type: application/json" -d "{\"query\":\"predict amount for party 123\"}"

# Check ML Trainer
curl http://localhost:5688/health

# Check NLQ
curl http://localhost:5689/health

# Train model
curl -X POST http://localhost:5688/train
```

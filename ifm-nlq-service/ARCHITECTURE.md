# Architecture Overview - NLQ to ML Trainer Integration

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                            User/Client                              │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                │ POST /query
                                │ {"query": "What will amount be..."}
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       NLQ Service (Port 5689)                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              1. Query Parser & NLP                           │ │
│  │  • Parse natural language                                    │ │
│  │  • Extract fields and intent                                 │ │
│  │  • Classify query type                                       │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
│                         │ Parsed: {fields: {...}, target: "..."}  │
│                         │                                           │
│                         ▼                                           │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              2. Predictor (NEW IMPLEMENTATION)               │ │
│  │  • Format transaction structure                              │ │
│  │  • Call ML Trainer /predict endpoint                         │ │
│  │  • Transform response                                        │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
│                         │ HTTP POST                                 │
│                         │ /predict                                  │
└─────────────────────────┼───────────────────────────────────────────┘
                          │
                          │ {"transactions": [{...}]}
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     ML Trainer Service (Port 5688)                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              3. Feature Extraction                           │ │
│  │  • Extract features from transaction                         │ │
│  │  • Apply same transformations as training                    │ │
│  │  • Create feature matrix X                                   │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
│                         │ Feature matrix X                          │
│                         │                                           │
│                         ▼                                           │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              4. Model Inference                              │ │
│  │  • Load trained model (XGBoost/RF)                           │ │
│  │  • Run prediction: predictions = model.predict(X)            │ │
│  │  • Return raw prediction array                               │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
│                         │ {"predictions": [[...]], ...}             │
│                         │                                           │
└─────────────────────────┼───────────────────────────────────────────┘
                          │
                          │ Response
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       NLQ Service (continued)                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              5. Response Transformation                      │ │
│  │  • Map prediction array to field names                       │ │
│  │  • Calculate confidence score                                │ │
│  │  • Format values                                             │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
│                         │ {predictions: {field: value}, ...}        │
│                         │                                           │
│                         ▼                                           │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │              6. Response Generation                          │ │
│  │                                                              │ │
│  │  IF response_mode = "basic":                                 │ │
│  │    • Format simple text response                             │ │
│  │                                                              │ │
│  │  IF response_mode = "ollama":                                │ │
│  │    • Send to LLM (Ollama)                                    │ │
│  │    • Generate natural language response                      │ │
│  └──────────────────────┬───────────────────────────────────────┘ │
│                         │                                           │
└─────────────────────────┼───────────────────────────────────────────┘
                          │
                          │ Final Response
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│                            User/Client                              │
│  Receives: {                                                        │
│    "success": true,                                                 │
│    "predictions": {...},                                            │
│    "confidence": 0.85,                                              │
│    "response": "Natural language explanation...",                   │
│    "model_id": "model_123"                                          │
│  }                                                                  │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow Example

### Input Query
```json
{
  "query": "What will transactionAmount be if partyKey=12345?"
}
```

### Step 1: Parse Query (NLQ)
```json
{
  "query_type": "prediction",
  "fields": {"partyKey": "12345"},
  "target_field": "transactionAmount"
}
```

### Step 2: Format for ML Trainer (NLQ)
```json
{
  "transactions": [
    {
      "input_payload": {"partyKey": "12345"},
      "input_format": "json",
      "timestamp": "2025-11-04T12:00:00",
      "response_status": 200,
      "latency_ms": 0
    }
  ]
}
```

### Step 3: ML Trainer Response
```json
{
  "predictions": [[1500.50]],
  "model_id": "model_20251104_071832",
  "timestamp": "2025-11-04T12:00:00.123"
}
```

### Step 4: Transform Response (NLQ)
```json
{
  "success": true,
  "predictions": {
    "transactionAmount": 1500.50
  },
  "confidence": 0.85,
  "model_id": "model_20251104_071832"
}
```

### Step 5: Generate Final Response (NLQ)

**Basic Mode:**
```
"Predicted transactionAmount: 1500.50 (confidence: 85.00%, model: model_20251104_071832)"
```

**Ollama Mode:**
```
"Based on your query, I analyzed the partyKey value of 12345 and predict 
the transactionAmount will be approximately 1500.50. This prediction has 
an 85% confidence level and was generated using model model_20251104_071832."
```

## Component Responsibilities

### NLQ Service
✅ **Natural Language Processing**
- Parse user queries
- Extract entities and intent
- Classify query types

✅ **Request Orchestration**
- Format requests for ML Trainer
- Handle communication errors
- Retry logic (future)

✅ **Response Enhancement**
- Map predictions to readable format
- Calculate confidence scores
- Generate natural language responses

✅ **User Interface**
- REST API endpoints
- Input validation
- Error messaging

### ML Trainer Service
✅ **Model Management**
- Train models from captured data
- Store and version models
- Track model metadata

✅ **Feature Engineering**
- Extract features from transactions
- Apply transformations
- Maintain feature vocabularies

✅ **Inference**
- Load trained models
- Run predictions
- Return raw predictions

✅ **Model Registry**
- Track available models
- Store performance metrics
- Provide model metadata

## Configuration Flow

### NLQ Service Config
```yaml
nlq:
  response_mode: "ollama"  # or "basic"
  
services:
  ml_trainer:
    url: "http://localhost:5688"
    timeout: 30
```

### ML Trainer Config
```yaml
server:
  host: "0.0.0.0"
  port: 5688

training:
  data_path: "./data/captured"
  model_output: "./models"
```

## Error Handling Flow

```
User Query
    │
    ▼
┌────────────────┐
│  NLQ Parser    │  ──✗──> Parse Error ──> Return Error Response
└────────┬───────┘
         │
         ▼
┌────────────────┐
│  Format Txn    │
└────────┬───────┘
         │
         ▼
┌────────────────┐
│  Call ML       │  ──✗──> Connection Error ──> Return Error Response
│  Trainer       │
└────────┬───────┘          ──✗──> Timeout ──> Return Error Response
         │
         │                  ──✗──> 503 No Model ──> Return Error Response
         │
         ▼
┌────────────────┐
│  Transform     │  ──✗──> Transform Error ──> Return Error Response
│  Response      │
└────────┬───────┘
         │
         ▼
┌────────────────┐
│  Generate      │  ──✗──> LLM Error ──> Fallback to Basic Response
│  Response      │
└────────┬───────┘
         │
         ▼
    Success!
```

## Deployment Architecture

### Development (localhost)
```
┌──────────────┐         ┌──────────────┐
│  NLQ Service │ ◄─────► │  ML Trainer  │
│  :5689       │   HTTP  │  :5688       │
└──────────────┘         └──────────────┘
```

### Production (Docker)
```
┌──────────────┐         ┌──────────────┐
│  NLQ Service │ ◄─────► │  ML Trainer  │
│  Container   │   HTTP  │  Container   │
│              │         │              │
│  + Ollama    │         │  + Models    │
│    (opt)     │         │  + Data Vol  │
└──────────────┘         └──────────────┘
```

### Kubernetes
```
┌───────────────────────────────────────┐
│         Ingress / Load Balancer       │
└───────────────┬───────────────────────┘
                │
    ┌───────────┴──────────┐
    │                      │
    ▼                      ▼
┌─────────┐          ┌─────────┐
│   NLQ   │ ◄──────► │   ML    │
│   Pod   │   Service│ Trainer │
│  x3     │          │   Pod   │
└─────────┘          └────┬────┘
                          │
                          ▼
                    ┌─────────┐
                    │  Model  │
                    │ Storage │
                    │  (PVC)  │
                    └─────────┘
```

## Scaling Considerations

### Horizontal Scaling
- **NLQ Service**: Can scale multiple instances (stateless)
- **ML Trainer**: Single instance recommended (model loading overhead)
- **Load Balancer**: Distribute NLQ requests

### Vertical Scaling
- **NLQ Service**: Low CPU/Memory (mainly I/O)
- **ML Trainer**: High CPU/Memory (model inference)

### Optimization Strategies
1. **Caching**: Cache frequent predictions in NLQ
2. **Connection Pooling**: Reuse HTTP connections
3. **Model Preloading**: Keep model in memory
4. **Batch Processing**: Group multiple predictions
5. **Async Processing**: Use queues for long operations

---

**Last Updated:** November 4, 2025
**Architecture Version:** 2.0 (ML Trainer Integration)

# IFM NLQ Service

Natural Language Query service for the IFM Analyzer system. Provides an intuitive interface for querying ML model predictions using natural language or structured queries.

## 🎯 Purpose

The NLQ Service allows users to interact with trained ML models through natural language queries. It supports:

- **Predictions**: "What will transactionAmount be if partyKey=12345?"
- **Field Mapping**: "List all available fields"
- **Explanations**: "Why was this field predicted?"
- **Impact Analysis**: "What fields are affected by partyKey?"

## 🏗️ Architecture

```
ifm-nlq-service/
├── src/
│   ├── api/              # FastAPI application
│   │   └── app.py        # REST API endpoints
│   ├── nlq/              # NLQ processing engine
│   │   ├── query_engine.py       # Main query orchestrator
│   │   ├── query_parser.py       # NL query parser
│   │   ├── predictor.py          # Prediction wrapper
│   │   ├── response_generator.py # Response formatter
│   │   └── llm_manager.py        # LLM integration (Ollama)
│   └── utils/            # Utilities
│       ├── config.py     # Configuration loader
│       └── logger.py     # Logging setup
├── config/               # Configuration files
│   ├── config.yaml       # Main configuration
│   └── config.docker.yaml # Docker overrides
├── models/               # Trained models (shared volume)
├── logs/                 # Service logs
└── tests/                # Unit tests
```

## 📋 Features

### Query Types

1. **Prediction Queries**
   - Natural language: "Predict transactionAmount for partyKey=12345"
   - Structured: JSON with fields and target
   - Returns predicted values with confidence scores

2. **Field Mapping Queries**
   - List available input/output fields
   - Search for specific fields
   - Understand model schema

3. **Explanation Queries**
   - Explain why a prediction was made
   - Feature importance analysis
   - SHAP values (if available)

4. **Impact Analysis Queries**
   - Determine which fields affect outputs
   - Field importance ranking
   - Dependency analysis

### LLM Integration

- **Ollama Support**: Optional integration for enhanced responses
- **Sentence Transformers**: Semantic query classification
- **Flexible Modes**: Choose between basic templates or LLM-enhanced responses

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Access to trained ML models (via shared volume)
- Optional: Ollama for enhanced NLQ capabilities

### Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure the service**:
```bash
# Edit config/config.yaml
# Set models path, ML Trainer URL, etc.
```

3. **Run the service**:
```bash
python -m src.api.app
```

The service will start on `http://localhost:5689`

### Docker Deployment

```bash
# Build image
docker build -t ifm-nlq-service .

# Run container
docker run -d \
  --name ifm-nlq-service \
  -p 5689:5689 \
  -v $(pwd)/models:/app/models:ro \
  -v $(pwd)/logs:/app/logs \
  -e ML_TRAINER_URL=http://ifm-ml-trainer:5688 \
  ifm-nlq-service
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

Returns service health and readiness status.

### Process Natural Language Query
```bash
POST /query
Content-Type: application/json

{
  "query": "What will transactionAmount be if partyKey=12345?"
}
```

### Process Structured Query
```bash
POST /query/structured
Content-Type: application/json

{
  "type": "prediction",
  "fields": {
    "partyKey": "12345",
    "transactionType": "PAYMENT"
  },
  "target": "transactionAmount"
}
```

### Get Available Fields
```bash
GET /fields
```

Returns lists of available input and output fields.

### Direct Prediction
```bash
POST /predict
Content-Type: application/json

{
  "fields": {
    "partyKey": "12345",
    "transactionType": "PAYMENT"
  },
  "target_field": "transactionAmount"
}
```

### Service Status
```bash
GET /status
```

Returns detailed service status including LLM availability.

## ⚙️ Configuration

### Main Configuration (`config/config.yaml`)

```yaml
service:
  name: "ifm-nlq-service"
  host: "0.0.0.0"
  port: 5689
  workers: 2

nlq:
  models_path: "/app/models"
  classification_mode: "hybrid"  # regex, semantic, hybrid
  response_mode: "ollama"        # basic, ollama
  
  ollama:
    enabled: true
    host: "http://localhost:11434"
    model: "llama3.2:3b"
  
  embedding:
    model: "sentence-transformers/all-MiniLM-L6-v2"
    similarity_threshold: 0.7

services:
  ml_trainer:
    url: "http://ifm-ml-trainer:5688"
  
  db_discovery:
    url: "http://ifm-db-discovery:5690"
```

### Environment Variables

- `ML_TRAINER_URL`: ML Trainer service URL
- `DB_DISCOVERY_URL`: DB Discovery service URL
- `OLLAMA_HOST`: Ollama host (if using LLM features)
- `OLLAMA_MODEL`: Ollama model name
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## 🔧 Development

### Running Tests

```bash
pytest tests/
```

### Debug Mode

```bash
# Edit config.yaml
service:
  debug: true

# Run with hot reload
uvicorn src.api.app:app --reload --port 5689
```

### Logging

Logs are written to:
- Console: All log levels
- File: `/app/logs/nlq-service.log` (rotating)

Configure log levels in `config.yaml`:
```yaml
logging:
  level: "INFO"
  modules:
    src.nlq: "DEBUG"
    src.api: "INFO"
```

## 📊 Query Examples

### Natural Language Examples

```
# Prediction
"What will transactionAmount be if partyKey=12345 and transactionType=PAYMENT?"

# Field mapping
"Show me all available output fields"
"List fields related to transaction"

# Explanation
"Why was transactionAmount predicted as 1000?"
"Explain the prediction for this transaction"

# Impact analysis
"If I change partyKey, what fields are affected?"
"What is the importance of transactionType?"
```

### Structured Query Examples

```json
// Prediction
{
  "type": "prediction",
  "fields": {
    "partyKey": "12345",
    "transactionType": "PAYMENT",
    "accountBalance": 5000
  },
  "target": "transactionAmount"
}

// Field mapping
{
  "type": "field_mapping",
  "search_term": "transaction"
}

// Impact analysis
{
  "type": "impact_analysis",
  "source_field": "partyKey"
}
```

## 🔄 Integration with Other Services

### ML Trainer Service
- Loads trained models from shared volume
- Falls back to HTTP API if needed
- URL: configured in `services.ml_trainer.url`

### DB Discovery Service
- Retrieves schema information (planned)
- Validates field names
- URL: configured in `services.db_discovery.url`

## 🐛 Troubleshooting

### Model Not Loading

**Problem**: "Model not loaded" error

**Solutions**:
1. Ensure models volume is mounted: `-v models:/app/models:ro`
2. Check ML Trainer service is running
3. Verify model files exist in shared volume

### Ollama Not Available

**Problem**: "Ollama not available" warning

**Solutions**:
1. Install Ollama: `curl https://ollama.ai/install.sh | sh`
2. Start Ollama: `ollama serve`
3. Pull model: `ollama pull llama3.2:3b`
4. Or disable in config: `ollama.enabled: false`

### Slow Semantic Classification

**Problem**: Queries take long time

**Solutions**:
1. Use regex mode: `classification_mode: "regex"`
2. Reduce similarity threshold
3. Pre-download embedding model

## 📈 Performance

- **Query Processing**: < 100ms (without LLM)
- **LLM Enhanced**: 2-5s (depends on Ollama model)
- **Memory Usage**: ~500MB base + model size
- **Concurrent Requests**: Configured via `workers`

## 🔒 Security Considerations

- No authentication (add via API gateway)
- Validates all inputs
- No direct DB access
- Logs sanitized (no sensitive data)

## 🚦 Service Dependencies

**Required**:
- ML Trainer service (for model loading)

**Optional**:
- Ollama (for LLM features)
- DB Discovery service (for schema validation)

## 📝 Future Enhancements

- [ ] Query history and caching
- [ ] Multi-model support
- [ ] Batch predictions
- [ ] Query optimization suggestions
- [ ] More LLM providers (OpenAI, Anthropic)
- [ ] Query templates library
- [ ] Performance metrics endpoint

## 🤝 Contributing

When modifying the NLQ service:

1. Update query parser for new query types
2. Add tests for new features
3. Update API documentation
4. Test with and without Ollama
5. Verify Docker deployment

## 📄 License

Part of the IFM Analyzer system.

## 📞 Support

For issues or questions:
- Check logs: `/app/logs/nlq-service.log`
- Verify configuration: `GET /status`
- Test health: `GET /health`

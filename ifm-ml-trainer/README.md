# IFM ML Trainer Service

Machine Learning training microservice for the IFM Analyzer system. Trains models on captured transaction data to predict database outputs from transaction inputs.

## 🎯 Overview

The ML Trainer service:
- Loads captured transaction data from the proxy service
- Performs feature engineering on input/output pairs
- Trains ML models (XGBoost, Random Forest)
- Manages model versions and registry
- Provides API for training triggers and predictions
- Supports automatic periodic training

## 🏗️ Architecture 

```
┌─────────────────────────────────────────┐
│         IFM ML Trainer Service          │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────────────────────┐   │
│  │      FastAPI Application        │   │
│  │  - Training endpoints           │   │
│  │  - Model management             │   │
│  │  - Prediction API               │   │
│  └─────────────────────────────────┘   │
│                 │                       │
│  ┌──────────────┴──────────────────┐   │
│  │      Training Engine            │   │
│  │  - Data loading                 │   │
│  │  - Feature engineering          │   │
│  │  - Model training               │   │
│  │  - Evaluation                   │   │
│  └─────────────────────────────────┘   │
│                 │                       │
│  ┌──────────────┴──────────────────┐   │
│  │      Model Registry             │   │
│  │  - Version tracking             │   │
│  │  - Metrics history              │   │
│  │  - Model selection              │   │
│  └─────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
         │                    │
         ▼                    ▼
    Transaction Data      Trained Models
    (from Proxy)          Storage
```

## 🚀 Quick Start

### Local Development

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure the service**:
```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Run the service**:
```bash
python main.py
```

The service will be available at `http://localhost:5688`

### Using Docker

1. **Build the image**:
```bash
docker build -t ifm-ml-trainer:latest .
```

2. **Run the container**:
```bash
docker run -d \
  --name ifm-ml-trainer \
  -p 5688:5688 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/logs:/app/logs \
  ifm-ml-trainer:latest
```

3. **Check health**:
```bash
curl http://localhost:5688/health
```

### Using Makefile

```bash
# See all available commands
make help

# Run locally
make run

# Build and run with Docker
make docker-build
make docker-run

# View logs
make docker-logs
```

## 📡 API Endpoints

### Health Check
```http
GET /health
```

Returns service health status.

**Response**:
```json
{
  "status": "healthy",
  "service": "ifm-ml-trainer",
  "timestamp": "2025-11-03T10:00:00",
  "models_available": true,
  "training_in_progress": false,
  "last_training_time": "2025-11-03T09:00:00"
}
```

### Trigger Training
```http
POST /train
Content-Type: application/json

{
  "force": false,
  "model_type": "xgboost"
}
```

Triggers model training. Training runs in the background.

**Parameters**:
- `force` (bool): Force training even if recently trained
- `model_type` (str, optional): Override default model type

**Response**:
```json
{
  "status": "started",
  "message": "Training started in background",
  "metrics": null
}
```

### Training Status
```http
GET /training/status
```

Get current training status.

**Response**:
```json
{
  "training_in_progress": false,
  "last_training_time": "2025-11-03T09:00:00"
}
```

### List Models
```http
GET /models?limit=10&sort_by=timestamp
```

List all registered models.

**Parameters**:
- `limit` (int): Maximum number of models to return (1-100)
- `sort_by` (str): Sort by field (timestamp, metrics.r2_score, etc.)

**Response**:
```json
{
  "models": [
    {
      "model_id": "model_20251103_090000",
      "model_file": "/app/models/model_20251103_090000.pkl",
      "feature_file": "/app/models/feature_extractor_20251103_090000.pkl",
      "timestamp": "2025-11-03T09:00:00",
      "metrics": {
        "mae": 0.123,
        "rmse": 0.234,
        "r2_score": 0.89
      }
    }
  ],
  "total": 1
}
```

### Get Latest Model
```http
GET /models/latest
```

Get information about the latest trained model.

### Get Model by ID
```http
GET /models/{model_id}
```

Get information about a specific model.

### Model Statistics
```http
GET /models/stats
```

Get statistics about all registered models.

**Response**:
```json
{
  "total_models": 5,
  "latest_model": "model_20251103_090000",
  "best_model_id": "model_20251102_120000",
  "best_r2_score": 0.92
}
```

### Make Predictions
```http
POST /predict
Content-Type: application/json

{
  "transactions": [
    {
      "transaction_id": "txn_001",
      "input_payload": {
        "amount": 100.0,
        "currency": "USD"
      },
      "input_format": "json",
      "response_status": 200,
      "timestamp": "2025-11-03T10:00:00"
    }
  ]
}
```

Make predictions using the latest trained model.

**Response**:
```json
{
  "predictions": [
    [0.123, 0.456, 0.789]
  ],
  "model_id": "model_20251103_090000",
  "timestamp": "2025-11-03T10:05:00"
}
```

## ⚙️ Configuration

Configuration is managed through `config/config.yaml` (local) or `config/config.docker.yaml` (Docker).

### Key Configuration Options

#### Training
```yaml
training:
  data_path: "./data/captured"        # Path to transaction data
  model_output: "./models"            # Where to save models
  
  auto_train:
    enabled: true                     # Enable automatic training
    interval_hours: 24                # Training interval
    min_transactions: 1000            # Min transactions required
    
  validation:
    min_transactions: 10              # Min for any training
    max_transaction_age_days: 30      # Only use recent data
```

#### Model
```yaml
model:
  type: "xgboost"                     # xgboost or random_forest
  
  xgboost:
    n_estimators: 100
    max_depth: 10
    learning_rate: 0.1
    
  versioning:
    keep_last_n_models: 10            # Keep recent models
    auto_cleanup: true                # Auto-delete old models
```

#### Features
```yaml
features:
  include:
    - transaction_metadata
    - temporal_features
    - field_presence
    - field_values
  
  normalize: true
  normalization_method: "standard"
```

## 📊 Feature Engineering

The trainer automatically extracts features from transactions:

### Input Features
- **Transaction metadata**: Format (JSON/XML), latency, response status
- **Temporal features**: Hour of day, day of week
- **Field presence**: Binary indicators for each field
- **Field values**: Numeric representations of field values

### Output Features (Targets)
- Database field values from output records
- Flattened nested structures
- Numeric encoding of all data types

## 🤖 Supported Models

### XGBoost (Default)
- Gradient boosting framework
- Excellent performance on structured data
- Fast training and prediction
- Handles missing values well

### Random Forest
- Ensemble of decision trees
- Robust to outliers
- Good baseline performance

## 🔄 Auto-Training

The service supports automatic periodic training:

1. **Check interval**: Periodically checks if training is needed
2. **Conditions**: Training triggers when:
   - Enough time has passed since last training
   - Sufficient new transactions are available
   - No training currently in progress
3. **Background execution**: Training runs without blocking the service
4. **Model updates**: New models are automatically registered and available

## 📁 Data Flow

```
Proxy Service
     │
     ├─ Captures transactions
     └─ Saves to shared volume
              │
              ▼
     ML Trainer reads data
              │
              ├─ Feature engineering
              ├─ Train model
              └─ Save model & metrics
                     │
                     ▼
            Model Registry
                     │
                     └─ Available for predictions
```

## 🧪 Testing

Run tests:
```bash
# All tests
pytest tests/ -v

# Specific test file
pytest tests/test_trainer.py -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

## 📝 Logging

Logs are written to:
- Console (stdout)
- File: `logs/trainer.log` (with rotation)

Log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL

Configure in `config.yaml`:
```yaml
logging:
  level: "INFO"
  file: "./logs/trainer.log"
  max_bytes: 10485760  # 10MB
  backup_count: 5
```

## 🔧 Troubleshooting

### No models available
- Ensure transaction data exists in `data/captured/`
- Check logs for training errors
- Manually trigger training: `POST /train`

### Training fails
- Check minimum transaction requirement
- Verify data format is correct
- Review feature extraction logs
- Ensure sufficient memory available

### Poor model performance
- Increase training data
- Adjust hyperparameters in config
- Try different model type
- Check feature quality

### Auto-training not working
- Verify `auto_train.enabled` is true
- Check interval settings
- Review logs for errors
- Ensure sufficient transactions available

## 🐳 Docker Volumes

Important volumes to mount:

- `/app/data`: Transaction data (shared with proxy)
- `/app/models`: Trained models (shared with NLQ service)
- `/app/logs`: Service logs

Example:
```bash
docker run -v ./data:/app/data:ro \    # Read-only transaction data
           -v ./models:/app/models \   # Read-write models
           -v ./logs:/app/logs \       # Logs
           ifm-ml-trainer:latest
```

## 🔗 Integration

### With Proxy Service
- Reads captured transaction data
- Data shared via Docker volume
- No direct API communication needed

### With NLQ Service
- Provides trained models
- Models shared via Docker volume
- NLQ reads latest model for predictions

### With DB Discovery Service
- (Future) Use schema information for feature engineering
- API communication for schema queries

## 📈 Model Versioning

Models are versioned automatically:
- **Timestamp-based IDs**: `model_YYYYMMDD_HHMMSS`
- **Metrics tracked**: MAE, RMSE, R² score
- **Automatic cleanup**: Old models removed based on config
- **Latest model**: Always available at `model_latest.pkl`

## 🚨 Production Considerations

1. **Resource Requirements**:
   - CPU: 2-4 cores recommended
   - Memory: 4GB+ for XGBoost
   - Disk: Depends on data volume

2. **Scaling**:
   - Training is CPU-intensive
   - Consider dedicated training node
   - Use workers=1 for training stability

3. **Monitoring**:
   - Track training duration
   - Monitor model performance metrics
   - Alert on training failures

4. **Backup**:
   - Regularly backup model files
   - Version control configurations
   - Archive training metrics

## 📄 License

Part of the IFM Analyzer system.

## 🤝 Contributing

This is a microservice component of the larger IFM Analyzer system. See main project documentation for contribution guidelines.

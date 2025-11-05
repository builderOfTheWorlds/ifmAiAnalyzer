# IFM ML Trainer - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites
- Python 3.11+ OR Docker
- Transaction data from ifm-proxy service

### Option 1: Local Development

1. **Clone and navigate**:
```bash
cd ifm-ml-trainer
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Run the service**:
```bash
python main.py
```

4. **Verify it's running**:
```bash
curl http://localhost:5688/health
```

### Option 2: Docker

1. **Build**:
```bash
docker build -t ifm-ml-trainer:latest .
```

2. **Run**:
```bash
docker run -d \
  --name ifm-ml-trainer \
  -p 5688:5688 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/models:/app/models \
  ifm-ml-trainer:latest
```

3. **Check health**:
```bash
curl http://localhost:5688/health
```

## 📝 First Training

### Manually Trigger Training

```bash
curl -X POST http://localhost:5688/train \
  -H "Content-Type: application/json" \
  -d '{"force": true}'
```

### Check Training Status

```bash
curl http://localhost:5688/training/status
```

### View Trained Models

```bash
curl http://localhost:5688/models
```

## 🧪 Test Prediction

```bash
curl -X POST http://localhost:5688/predict \
  -H "Content-Type: application/json" \
  -d '{
    "transactions": [
      {
        "transaction_id": "test_001",
        "input_payload": {
          "amount": 100.0,
          "currency": "USD"
        },
        "input_format": "json",
        "response_status": 200,
        "timestamp": "2025-11-03T10:00:00"
      }
    ]
  }'
```

## 📊 View Service Info

### Health Check
```bash
curl http://localhost:5688/health
```

### Model Statistics
```bash
curl http://localhost:5688/models/stats
```

### Latest Model
```bash
curl http://localhost:5688/models/latest
```

## ⚙️ Configuration

Edit `config/config.yaml` to customize:

```yaml
# Change model type
model:
  type: "xgboost"  # or "random_forest"

# Adjust auto-training
training:
  auto_train:
    enabled: true
    interval_hours: 24
    min_transactions: 1000
```

## 🐛 Troubleshooting

### Service won't start
```bash
# Check logs
tail -f logs/trainer.log

# Or with Docker
docker logs -f ifm-ml-trainer
```

### Training fails
1. Verify data exists: `ls data/captured/`
2. Check minimum transaction count in config
3. Review error logs

### No predictions available
1. Train a model first: `POST /train`
2. Wait for training to complete
3. Verify model exists: `GET /models/latest`

## 📚 Next Steps

- Read full [README.md](README.md) for detailed documentation
- Configure auto-training parameters
- Integrate with ifm-nlq-service for predictions
- Monitor training metrics and model performance

## 🆘 Need Help?

Check the logs:
```bash
# Local
tail -f logs/trainer.log

# Docker
docker logs -f ifm-ml-trainer
```

## 🎯 Common Use Cases

### Train on new data
```bash
curl -X POST http://localhost:5688/train -d '{"force": true}'
```

### Get best performing model
```bash
curl http://localhost:5688/models?sort_by=metrics.r2_score&limit=1
```

### Check if training is needed
```bash
curl http://localhost:5688/training/status
```

---

**You're all set!** 🎉

The service will automatically train models every 24 hours (configurable) when sufficient new transaction data is available.

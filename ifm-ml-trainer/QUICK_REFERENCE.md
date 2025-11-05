# 🚀 ML Training Quick Reference Card

## Essential Commands

### Check Everything
```bash
python check_training.py
```
Shows: Service status, data count, models, metrics, recommendations

### Watch Training Live
```bash
python watch_training.py
```
Real-time monitoring with color-coded output

### Trigger Training
```bash
curl -X POST http://localhost:5688/train
```

### Check Status
```bash
curl http://localhost:5688/training/status
curl http://localhost:5688/models/latest
curl http://localhost:5688/health
```

## Understanding Logs

### Training Flow
```
======================================================================
STARTING MODEL TRAINING          ← Training begins
======================================================================
Step 1/6: Loading data          ← Reading transaction files
Step 2/6: Filtering             ← Removing invalid data
Step 3/6: Features              ← Converting to numbers
Step 4/6: Splitting             ← Train/val/test split
Step 5/6: Training              ← Model learning
Step 6/6: Evaluating            ← Final testing
======================================================================
TRAINING COMPLETE                ← Done!
======================================================================
```

### Key Metrics to Watch

| Metric | Good | Moderate | Poor |
|--------|------|----------|------|
| R² Score | > 0.7 | 0.4 - 0.7 | < 0.4 |
| MAE | Low (depends on scale) | Medium | High |
| Training Time | < 2 min | 2-10 min | > 10 min |

## Common Issues

### "No transaction data found"
**Problem:** No data files in `data/captured/`
**Fix:** 
- Check proxy service is running
- Verify transactions are being captured
- Look for `transactions_*.json` files

### "Insufficient valid transactions"
**Problem:** Less than 10 valid transactions
**Fix:**
- Generate more test transactions
- Lower `min_transactions` in config
- Check transaction format is correct

### "Feature extraction failed"
**Problem:** Can't parse transaction data
**Fix:**
- Check JSON/XML format
- Verify `input_payload` exists
- Review sample transaction structure

### Poor R² Score (< 0.4)
**Problem:** Model not learning patterns
**Fix:**
- Need more training data (1000+ transactions)
- Check data quality
- Adjust hyperparameters
- Try different model type

## File Locations

```
ifm-ml-trainer/
├── data/
│   └── captured/           ← Transaction data goes here
│       └── transactions_*.json
├── models/
│   ├── model_latest.pkl    ← Current best model
│   └── model_YYYYMMDD_HHMMSS.pkl  ← Versioned models
├── logs/
│   └── trainer.log         ← All training logs
└── config/
    └── config.yaml         ← Configuration
```

## Training States

| State | Meaning | Action |
|-------|---------|--------|
| Not Started | No models exist | Trigger training |
| In Progress | `training_in_progress: true` | Wait or watch logs |
| Completed | Models available | Ready for predictions |
| Failed | Error in logs | Check logs, fix issue |

## API Quick Reference

```bash
# Health check
GET /health

# Training
POST /train                    # Start training
GET /training/status          # Check if training

# Models
GET /models                   # List all models
GET /models/latest           # Get latest model
GET /models/{id}             # Get specific model
GET /models/stats            # Model statistics

# Predictions
POST /predict                # Make predictions
{
  "transactions": [...]
}
```

## Configuration Tweaks

### For Testing (in config.yaml)
```yaml
training:
  validation:
    min_transactions: 5     # Lower minimum (default: 10)
  
  auto_train:
    enabled: false          # Disable auto-training
    interval_hours: 1       # Train more frequently
```

### For Production
```yaml
training:
  validation:
    min_transactions: 1000  # Higher minimum
  
  auto_train:
    enabled: true
    interval_hours: 24      # Daily training
    min_transactions: 1000
```

### Model Tuning
```yaml
model:
  xgboost:
    n_estimators: 200       # More trees (slower, better)
    max_depth: 15          # Deeper trees
    learning_rate: 0.05    # Slower learning (more stable)
```

## Troubleshooting Steps

1. **Run diagnostic**
   ```bash
   python check_training.py
   ```

2. **Check logs**
   ```bash
   tail -f logs/trainer.log  # Live view
   # or
   python watch_training.py  # Formatted view
   ```

3. **Verify data**
   ```bash
   ls data/captured/        # Check files exist
   ```

4. **Check service**
   ```bash
   curl http://localhost:5688/health
   ```

5. **Trigger manual training**
   ```bash
   curl -X POST http://localhost:5688/train
   ```

6. **Watch it happen**
   ```bash
   python watch_training.py
   ```

## Success Indicators

✅ Service returns `"models_available": true`
✅ Model files exist in `models/`
✅ Logs show "TRAINING COMPLETE"
✅ R² score > 0.7
✅ Can make predictions via `/predict`
✅ No errors in logs

## When to Retrain

- After significant data changes
- Model performance degrades (R² drops)
- New transaction patterns emerge
- System behavior changes
- At least once per day (auto-training)

## Performance Expectations

| Data Size | Training Time | Memory | CPU |
|-----------|--------------|--------|-----|
| 1K txns | 10-30 sec | < 1GB | 1-2 cores |
| 10K txns | 1-3 min | 1-2GB | 2-4 cores |
| 100K txns | 10-30 min | 2-4GB | 4+ cores |

## Getting Help

1. Run: `python check_training.py`
2. Check: Last 50 lines of `logs/trainer.log`
3. Verify: Transaction data format
4. Test: Manual training with log monitoring

## Useful Log Patterns

```bash
# Find errors
grep ERROR logs/trainer.log

# Find training sessions
grep "TRAINING COMPLETE" logs/trainer.log

# Find model metrics
grep "Test R²" logs/trainer.log

# Check recent activity
tail -50 logs/trainer.log
```

## Remember

- **Logs are your friend** - They show exactly what's happening
- **R² > 0.7** = Good model performance
- **10+ transactions minimum** for any training
- **Watch first training** to understand the process
- **Use diagnostic script** when in doubt

---

**Need more help?** Check `TRAINING_GUIDE.md` for detailed explanations.

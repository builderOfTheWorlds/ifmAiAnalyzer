# 🎓 Understanding ML Training in IFM Trainer

## How Training Works - Simple Explanation

### The Basic Concept

Think of training like teaching a student to predict test answers based on study notes:

1. **Input (Study Notes)** = Your transaction data (JSON/XML payloads)
2. **Weights (Learning)** = The model figures out patterns (like "amount > 100 usually means status 200")
3. **Output (Test Answers)** = Database records that result from transactions

### The Training Process

```
Transaction Data         Feature Engineering         Model Training
┌─────────────┐         ┌──────────────┐           ┌───────────┐
│ JSON Input  │────────>│ Convert to   │──────────>│ XGBoost   │
│ {amount:100}│         │ Numbers:     │           │ Learns    │
│             │         │ [1,0,100,200]│           │ Patterns  │
└─────────────┘         └──────────────┘           └───────────┘
       ↓                                                  ↓
┌─────────────┐                                   ┌───────────┐
│ DB Output   │                                   │ Trained   │
│ {balance:50}│                                   │ Model     │
│             │                                   │ Saved!    │
└─────────────┘                                   └───────────┘
```

### What Happens Step-by-Step

1. **Load Data** (Step 1/6)
   - Reads all `transactions_*.json` files from `data/captured/`
   - Counts how many transactions found
   - Example: "Loaded 1500 transactions"

2. **Filter Valid Data** (Step 2/6)
   - Removes broken/incomplete transactions
   - Shows status code distribution (200s, 500s, etc.)
   - Example: "Valid transactions: 1200/1500"

3. **Extract Features** (Step 3/6)
   - Converts JSON/XML → numbers the model can understand
   - Creates X (input features) and y (output targets)
   - Example: "Feature matrix: X=(1200, 45), y=(1200, 12)"
     - 1200 transactions
     - 45 input features per transaction
     - 12 output values to predict

4. **Split Data** (Step 4/6)
   - Training set (70%): Model learns from this
   - Validation set (20%): Checks learning during training
   - Test set (10%): Final grade for the model
   - Example: "Train: 840, Val: 240, Test: 120"

5. **Train Model** (Step 5/6)
   - XGBoost/Random Forest learns patterns
   - Creates "decision trees" that make predictions
   - Shows validation metrics to track progress
   - Example: "R²=0.89" means model explains 89% of patterns

6. **Test & Save** (Step 6/6)
   - Tests on data the model has NEVER seen
   - Saves model files for later use
   - Shows final test metrics
   - Example: "Test R²: 0.87" (slightly lower than validation is normal)

## How to Tell If It's Working

### ✅ Good Signs (Training is Working)

```
# In logs you'll see:
======================================================================
TRAINING COMPLETE
======================================================================
Status: success
Duration: 45.2s
Test R²: 0.8700        ← High R² score (70%+ is good)
Test MAE: 0.1456       ← Low error
======================================================================
```

**What this means:**
- Training completed without errors
- Model learned patterns (R² > 0.7)
- Predictions are reasonably accurate (low MAE)

### ❌ Bad Signs (Something's Wrong)

#### Problem 1: Not Enough Data
```
WARNING: Insufficient valid transactions for training: 5
error: 'Insufficient valid transactions (need at least 10)'
```

**Solution:**
- Ensure proxy service is capturing transactions
- Check `data/captured/` has `transactions_*.json` files
- Lower `min_transactions` in config if testing

#### Problem 2: Feature Extraction Failed
```
ERROR: Feature extraction produced no samples
Feature matrix: X=(0, 0), y=(0, 0)
```

**Solution:**
- Check transaction data format is correct
- Verify `input_payload` and `output_records` exist
- Review logs for JSON parsing errors

#### Problem 3: Poor Model Performance
```
TRAINING COMPLETE
Test R²: 0.12          ← Very low R² score
Test MAE: 5.6789       ← High error
```

**Solution:**
- Need more training data (increase transactions)
- Data quality issues (check for missing fields)
- Adjust hyperparameters in `config.yaml`

## Understanding the Weights

### What Are Weights?

The model doesn't have "weights" like a simple neural network. Instead:

**XGBoost** creates decision trees like:
```
if amount > 100:
    if status == 200:
        predict balance = 50
    else:
        predict balance = 0
else:
    predict balance = 25
```

Each tree learns different patterns, and the model combines them.

### How Does Learning Work?

1. **Start**: Model makes random guesses
2. **Error Calculation**: Sees how wrong the guesses are
3. **Adjustment**: Creates new trees to fix mistakes
4. **Repeat**: Does this 100 times (n_estimators=100)
5. **Result**: Final model is combination of all trees

### Can You See the Weights?

Not directly, but you can:

1. **Check Feature Importance** (tells you which input fields matter most)
2. **Look at Decision Trees** (see the actual rules learned)
3. **Monitor Metrics** (see if learning is improving)

## Checking Training Status

### Method 1: Run the Diagnostic Script

```bash
# Run this to check everything
python check_training.py
```

This shows:
- ✓ Service status
- ✓ Transaction data count
- ✓ Model files
- ✓ Model metrics
- ✓ Recent log activity
- ✓ Recommendations

### Method 2: Watch Logs Live

```bash
# Windows PowerShell
Get-Content logs/trainer.log -Wait -Tail 50

# Windows CMD
type logs\trainer.log

# Git Bash / WSL
tail -f logs/trainer.log
```

Look for the big `====` separators marking training stages.

### Method 3: Use the API

```bash
# Check if training is happening now
curl http://localhost:5688/training/status

# See model info
curl http://localhost:5688/models/latest

# Trigger training manually
curl -X POST http://localhost:5688/train
```

### Method 4: Check Files

```bash
# Windows
dir models\

# Look for:
# model_latest.pkl              ← Main model file
# feature_extractor_latest.pkl  ← Feature processor
# model_20251104_*.pkl          ← Timestamped versions
```

If these files exist and have recent timestamps, training worked!

## Understanding Metrics

### R² Score (R-squared)
- **Range**: -∞ to 1.0 (but usually 0-1)
- **Meaning**: How much variance the model explains
- **Interpretation**:
  - 0.9-1.0: Excellent
  - 0.7-0.9: Good
  - 0.4-0.7: Moderate
  - 0.0-0.4: Poor
  - Negative: Model is worse than guessing average!

### MAE (Mean Absolute Error)
- **Range**: 0 to ∞
- **Meaning**: Average prediction error
- **Interpretation**:
  - 0.1: Predictions off by 0.1 on average
  - Lower is better
  - Compare to your data scale (error of 0.1 on 0-1 scale is bad, on 0-1000 scale is great)

### RMSE (Root Mean Squared Error)
- **Range**: 0 to ∞
- **Meaning**: Like MAE but penalizes large errors more
- **Interpretation**:
  - Usually slightly higher than MAE
  - Much higher than MAE = model has some very wrong predictions

## Common Questions

### Q: How long does training take?
**A:** Depends on data size:
- 1,000 transactions: ~10-30 seconds
- 10,000 transactions: ~1-3 minutes
- 100,000 transactions: ~10-30 minutes

### Q: How do I know if the model is learning?
**A:** Check these in logs:
1. R² score increases from validation to test (0.85 → 0.87)
2. No errors during training
3. Metrics are reasonable for your use case

### Q: What if training seems stuck?
**A:** Check:
1. Logs for error messages
2. Task Manager for CPU usage (should be high during training)
3. Disk space (model files need storage)
4. Memory usage (may run out with huge datasets)

### Q: Can I train while service is running?
**A:** Yes! Training runs in background. You can:
- Trigger via API: `POST /train`
- Let auto-training handle it
- Service remains responsive during training

### Q: How often should I retrain?
**A:** Default is every 24 hours. Consider:
- More often if data changes rapidly
- Less often if data is stable
- Always retrain after significant system changes

## Quick Troubleshooting Checklist

```
[ ] Service is running (curl http://localhost:5688/health)
[ ] Transaction data exists (check data/captured/)
[ ] At least 10 valid transactions
[ ] No errors in logs (check logs/trainer.log)
[ ] Model files created (check models/)
[ ] R² score > 0.4 (check API /models/latest)
[ ] Can make predictions (POST /predict works)
```

If all checked, training is working! 🎉

## Next Steps

1. **Run the diagnostic**: `python check_training.py`
2. **Watch a training run**: `curl -X POST http://localhost:5688/train` then `tail -f logs/trainer.log`
3. **Check model quality**: `curl http://localhost:5688/models/latest`
4. **Make predictions**: Test with `POST /predict` endpoint

## Getting Help

If you're still unsure:

1. **Run**: `python check_training.py` and share output
2. **Check**: Last 50 lines of `logs/trainer.log`
3. **Verify**: Transaction data format in `data/captured/`
4. **Test**: Manually trigger training and watch logs

The logs are your best friend - they tell you EXACTLY what's happening at each step!

# ML Model Query Guide

## Quick Start

### 1. Inspect Your Available Fields

Run this to see what fields your model was trained on:

```bash
python inspect_fields.py
```

This will show you:
- The most common input fields in your training data
- Sample values for each field
- A ready-to-use example query
- Recommendations for better predictions

### 2. Understanding the Current Issue

**Your Query:**
```json
{
  "partyKey": "12345?"
}
```

**Problems:**
- ❌ Only 1 field provided (model trained on 113 fields)
- ❌ Invalid value format (`12345?` with question mark)
- ❌ Missing critical context fields
- ❌ No proper prediction target specified

**Result:** 0% confidence, no predictions

## Sample Queries (Template Format)

### Basic Query Structure

```json
{
  "query_type": "prediction",
  "target_field": "transactionamount",
  "input_data": {
    "field1": "value1",
    "field2": "value2"
  }
}
```

### Example 1: Minimal Query (Poor Results Expected)

```json
{
  "target_field": "transactionamount",
  "input_data": {
    "partyKey": 12345
  }
}
```

### Example 2: Better Query (More Context)

```json
{
  "target_field": "transactionamount",
  "input_data": {
    "partyKey": 12345,
    "accountNumber": "ACC123456",
    "transactionType": "purchase",
    "merchantId": "MERCH_001",
    "currency": "USD",
    "postalCode": "10001"
  }
}
```

### Example 3: Comprehensive Query (Best Results)

```json
{
  "target_field": "transactionamount",
  "input_data": {
    "partyKey": 67890,
    "accountNumber": "ACC789012",
    "transactionType": "payment",
    "merchantId": "MERCH_042",
    "merchantCategory": "retail",
    "cardType": "credit",
    "cardBrand": "visa",
    "currency": "USD",
    "postalCode": "10001",
    "countryCode": "US",
    "channelType": "online",
    "deviceType": "mobile",
    "timestamp": "2025-11-04T15:30:00Z"
  }
}
```

## Natural Language Queries (NLQ)

If you're using the NLQ interface, try these:

### Simple Predictions

```
What will the transaction amount be for party 12345?
```

```
Predict transaction amount for account ACC123456
```

### With More Context

```
Predict transaction amount for party 12345 with merchant MERCH_001 in USD
```

```
What transaction amount should I expect for:
- Party: 67890
- Account: ACC789012
- Type: purchase
- Merchant: MERCH_042
```

### Statistical Queries

```
What's the average transaction amount for party 12345?
```

```
Show me transaction predictions for parties 12345, 67890, and 11111
```

## Improving Model Accuracy

### 1. Retrain with Better Hyperparameters

The config has been updated to prevent overfitting. Retrain:

```bash
# If using Docker
docker-compose restart ml-trainer

# Or trigger manual training via API
curl -X POST http://localhost:5688/api/train
```

### 2. Provide More Training Data

The model improves with more diverse examples. Ensure your captured transactions include:
- Variety of transaction types
- Different merchants and accounts
- Range of amounts and currencies
- Multiple channels (online, POS, mobile, etc.)

### 3. Use Realistic Test Data

**❌ Bad Test Values:**
- `partyKey: "12345?"` (invalid format)
- `accountNumber: "test"` (not realistic)
- `amount: 999999` (outlier)

**✅ Good Test Values:**
- Use actual party/account IDs from your system
- Use realistic amounts (e.g., 25.99, 150.00)
- Match your production data patterns

## Checking Model Performance

### Check Training Logs

```bash
# View last training session
tail -100 logs/trainer.log
```

Look for:
- ✅ `Test R²: 0.85-0.95` (good generalization)
- ❌ `Test R²: 1.0` (overfitting - retrain needed)
- ✅ `Test MAE: < 10%` of average amount (good accuracy)

### Query Model Info

```bash
curl http://localhost:5688/api/model/info
```

This shows:
- Available input fields (what you can query with)
- Model performance metrics
- Training timestamp
- Number of transactions trained on

## Common Issues & Solutions

### Issue 1: "No predictions generated"

**Causes:**
- Missing critical fields
- Invalid field values
- Field names don't match training data

**Solution:**
1. Run `python inspect_fields.py` to see required fields
2. Use actual field names from your data
3. Provide at least 5-10 common fields

### Issue 2: "Confidence: 0%"

**Causes:**
- Input data too sparse
- Values outside training distribution
- Model hasn't seen similar patterns

**Solution:**
1. Add more contextual fields
2. Use values similar to training data
3. Check if model needs retraining with more data

### Issue 3: Predictions are way off

**Causes:**
- Model overfitting (R² = 1.0)
- Insufficient training data
- Poor feature engineering

**Solution:**
1. Retrain with updated hyperparameters (already done)
2. Collect more diverse training data
3. Validate your training data quality

## Testing Workflow

### Step 1: Inspect Available Fields

```bash
python inspect_fields.py
```

### Step 2: Create Test Query

Use fields from inspection output. Start with top 10 most common fields.

### Step 3: Submit Query

```bash
# Via NLQ interface
curl -X POST http://localhost:5689/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Predict transaction amount for party 12345 with merchant MERCH_001"
  }'
```

### Step 4: Analyze Response

Good response:
```json
{
  "success": true,
  "confidence": 0.85,
  "predictions": {
    "transactionamount": 125.50
  }
}
```

Poor response:
```json
{
  "success": true,
  "confidence": 0.12,
  "predictions": {}
}
```
→ Need more input fields or better training data

### Step 5: Iterate

- Add more fields if confidence < 0.7
- Try different value combinations
- Compare predictions with actual data

## Next Steps

1. **Run Field Inspector:**
   ```bash
   cd C:\Users\matt\PycharmProjects\ifmAiAnalyzer\ifm-ml-trainer
   python inspect_fields.py
   ```

2. **Review Output:** Note the top 20 fields and their sample values

3. **Create Realistic Query:** Use actual values from your system

4. **Test Prediction:** Submit via NLQ interface

5. **Evaluate:** If confidence still low, retrain model with new config

6. **Monitor:** Check training logs for R² between 0.85-0.95 (not 1.0)

## Need Help?

If predictions are still poor:
1. Share output from `inspect_fields.py`
2. Show sample actual transactions from your data
3. Provide NLQ query and response
4. Check logs: `cat logs/trainer.log | tail -200`

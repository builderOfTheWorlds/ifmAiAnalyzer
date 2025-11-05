# Bug Fix: Configuration Dictionary Access

## Problem Summary

The application was failing at startup with the following error:

```
AttributeError: 'dict' object has no attribute 'enabled'
```

This occurred at line 112 in `src/api/app.py`:

```python
if config.training.auto_train.enabled:
```

## Root Cause

The configuration system uses a hybrid approach:
- Top-level config sections (like `server`, `training`, `model`) are converted to dataclass objects
- However, nested dictionaries within these sections (like `auto_train`, `validation`, `versioning`) remain as plain Python dictionaries

The code was attempting to use **dot notation** (`.enabled`) to access dictionary values, which doesn't work in Python. Dictionaries require **bracket notation** (`['enabled']`) or the `.get()` method.

## Files Modified

### 1. `src/api/app.py`
Fixed 4 occurrences of dictionary access:

**Line 112** (startup_event):
```python
# Before
if config.training.auto_train.enabled:

# After
if config.training.auto_train.get('enabled', False):
```

**Line 166** (trigger_training):
```python
# Before
min_interval = timedelta(hours=config.training.auto_train.interval_hours)

# After
min_interval = timedelta(hours=config.training.auto_train.get('interval_hours', 24))
```

**Lines 332-334** (auto_training_loop):
```python
# Before
check_interval = config.training.auto_train.check_interval_seconds
training_interval = config.training.auto_train.interval_hours
min_transactions = config.training.auto_train.min_transactions

# After
check_interval = config.training.auto_train.get('check_interval_seconds', 3600)
training_interval = config.training.auto_train.get('interval_hours', 24)
min_transactions = config.training.auto_train.get('min_transactions', 100)
```

### 2. `src/trainer/engine.py`
Fixed 3 occurrences of dictionary access:

**Line 87** (train_from_captured_data):
```python
# Before
min_transactions = self.config.training.validation.min_transactions

# After
min_transactions = self.config.training.validation.get('min_transactions', 10)
```

**Lines 463-465** (_cleanup_old_models):
```python
# Before
if not self.config.model.versioning.auto_cleanup:
    return
keep_n = self.config.model.versioning.keep_last_n_models

# After
if not self.config.model.versioning.get('auto_cleanup', True):
    return
keep_n = self.config.model.versioning.get('keep_last_n_models', 10)
```

## Why Use .get() with Defaults?

Using `.get()` with default values provides several benefits:

1. **Defensive programming**: If a config key is missing, the app won't crash
2. **Backward compatibility**: If config structure changes, old configs still work
3. **Clear fallbacks**: Default values are explicit in the code
4. **Better error handling**: Avoids KeyError exceptions

## Testing the Fix

After applying these changes, the service should start successfully. You can verify with:

```bash
# If using Docker
docker-compose up ifm_ml_trainer

# Or if running locally
python main.py
```

Expected startup logs:
```
ifm_ml_trainer | INFO - ====================================================================
ifm_ml_trainer | INFO - STARTING IFM ML TRAINER SERVICE
ifm_ml_trainer | INFO - ====================================================================
ifm_ml_trainer | INFO - Config: 0.0.0.0:5688
ifm_ml_trainer | INFO - Model type: xgboost
ifm_ml_trainer | INFO - Initializing ModelTrainer
ifm_ml_trainer | INFO - Model trainer initialized with type: xgboost
ifm_ml_trainer | INFO - No existing model found - training will be required
ifm_ml_trainer | INFO - Auto-training enabled
ifm_ml_trainer | INFO - Service started successfully
```

## Future Recommendations

Consider one of these approaches to prevent similar issues:

### Option 1: Use Nested Dataclasses (Recommended)
Convert all nested dictionaries to dataclasses:

```python
@dataclass
class AutoTrainConfig:
    enabled: bool
    interval_hours: int
    min_transactions: int
    check_interval_seconds: int

@dataclass
class TrainingConfig:
    data_path: str
    model_output: str
    auto_train: AutoTrainConfig  # Now a dataclass instead of dict
    validation: ValidationConfig
    test_split: float
    validation_split: float
```

### Option 2: Use Pydantic Models
Replace dataclasses with Pydantic models for automatic validation:

```python
from pydantic import BaseModel

class AutoTrainConfig(BaseModel):
    enabled: bool = True
    interval_hours: int = 24
    min_transactions: int = 100
    check_interval_seconds: int = 3600

class TrainingConfig(BaseModel):
    data_path: str
    model_output: str
    auto_train: AutoTrainConfig
    # ...
```

### Option 3: Use DotDict Wrapper
Keep dictionaries but wrap them to support dot notation:

```python
class DotDict(dict):
    """Dictionary with dot notation access"""
    def __getattr__(self, key):
        return self.get(key)
    def __setattr__(self, key, value):
        self[key] = value
```

## Summary

The fix changes all nested config dictionary accesses from:
- ❌ `config.section.nested.key` (fails)
- ✅ `config.section.nested.get('key', default)` (works)

This ensures the application can start successfully and handles missing config keys gracefully.

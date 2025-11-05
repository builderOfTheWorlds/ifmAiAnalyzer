"""
Quick diagnostic script to check if ML training is working.
Run this to verify your training setup.
"""
import requests
from pathlib import Path
import json
from datetime import datetime

def check_training_status():
    """Check all aspects of the training system"""
    
    print("="*70)
    print("IFM ML TRAINER - DIAGNOSTIC CHECK")
    print("="*70)
    print()
    
    # 1. Check if service is running
    print("1. Checking if service is running...")
    try:
        response = requests.get("http://localhost:5688/health", timeout=5)
        if response.status_code == 200:
            health = response.json()
            print(f"   ✓ Service is UP")
            print(f"   - Models available: {health.get('models_available')}")
            print(f"   - Training in progress: {health.get('training_in_progress')}")
            print(f"   - Last training: {health.get('last_training_time', 'Never')}")
        else:
            print(f"   ✗ Service returned status {response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print("   ✗ Service is NOT running (connection refused)")
        print("   → Start the service with: python main.py")
        return
    except Exception as e:
        print(f"   ✗ Error checking service: {e}")
        return
    
    print()
    
    # 2. Check for transaction data
    print("2. Checking for transaction data...")
    data_dir = Path("./data/captured")
    if data_dir.exists():
        json_files = list(data_dir.glob("transactions_*.json"))
        if json_files:
            total_transactions = 0
            for file in json_files:
                try:
                    with open(file, 'r') as f:
                        transactions = json.load(f)
                        total_transactions += len(transactions)
                except:
                    pass
            
            print(f"   ✓ Found {len(json_files)} transaction file(s)")
            print(f"   ✓ Total transactions: {total_transactions}")
            
            if total_transactions < 10:
                print(f"   ⚠ Warning: Need at least 10 transactions for training")
        else:
            print("   ✗ No transaction files found")
            print("   → Ensure proxy service is capturing data")
    else:
        print("   ✗ Data directory does not exist")
        print(f"   → Create directory: {data_dir}")
    
    print()
    
    # 3. Check for trained models
    print("3. Checking for trained models...")
    models_dir = Path("./models")
    if models_dir.exists():
        model_files = list(models_dir.glob("model_*.pkl"))
        feature_files = list(models_dir.glob("feature_extractor_*.pkl"))
        
        if model_files:
            print(f"   ✓ Found {len(model_files)} model file(s)")
            
            # Check latest model
            latest_model = models_dir / "model_latest.pkl"
            latest_feature = models_dir / "feature_extractor_latest.pkl"
            
            if latest_model.exists():
                mtime = datetime.fromtimestamp(latest_model.stat().st_mtime)
                print(f"   ✓ Latest model: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                print("   ⚠ No 'model_latest.pkl' found")
            
            if latest_feature.exists():
                print("   ✓ Feature extractor: Present")
            else:
                print("   ⚠ No 'feature_extractor_latest.pkl' found")
        else:
            print("   ✗ No model files found")
            print("   → Train a model with: POST http://localhost:5688/train")
    else:
        print("   ✗ Models directory does not exist")
    
    print()
    
    # 4. Query model info via API
    print("4. Checking model registry...")
    try:
        response = requests.get("http://localhost:5688/models", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = data.get('models', [])
            
            if models:
                print(f"   ✓ Registered models: {len(models)}")
                
                # Show latest model metrics
                latest = models[0]
                print(f"   - Model ID: {latest.get('model_id')}")
                print(f"   - Timestamp: {latest.get('timestamp')}")
                
                metrics = latest.get('metrics', {})
                if metrics:
                    print(f"   - Test Metrics:")
                    print(f"     • R² Score: {metrics.get('r2_score', 'N/A')}")
                    print(f"     • MAE: {metrics.get('mae', 'N/A')}")
                    print(f"     • RMSE: {metrics.get('rmse', 'N/A')}")
                    
                    # Interpret R² score
                    r2 = metrics.get('r2_score', 0)
                    if r2 > 0.7:
                        print(f"     → Model quality: GOOD (R²={r2:.2f})")
                    elif r2 > 0.4:
                        print(f"     → Model quality: MODERATE (R²={r2:.2f})")
                    else:
                        print(f"     → Model quality: POOR (R²={r2:.2f})")
            else:
                print("   ⚠ No models registered yet")
        else:
            print(f"   ✗ Failed to query models (status {response.status_code})")
    except Exception as e:
        print(f"   ✗ Error querying models: {e}")
    
    print()
    
    # 5. Check logs
    print("5. Checking recent logs...")
    log_file = Path("./logs/trainer.log")
    if log_file.exists():
        print(f"   ✓ Log file exists: {log_file}")
        
        # Read last 20 lines
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                recent_lines = lines[-20:] if len(lines) > 20 else lines
                
                # Look for training indicators
                has_training_start = any('STARTING MODEL TRAINING' in line for line in recent_lines)
                has_training_complete = any('TRAINING COMPLETE' in line for line in recent_lines)
                has_errors = any('ERROR' in line for line in recent_lines)
                
                if has_training_complete:
                    print("   ✓ Recent training completed successfully")
                elif has_training_start:
                    print("   ⚠ Training started but not completed (may be in progress)")
                
                if has_errors:
                    print("   ⚠ Errors found in recent logs")
                    print("   → Check logs/trainer.log for details")
                
        except Exception as e:
            print(f"   ⚠ Could not read log file: {e}")
    else:
        print("   ✗ No log file found")
    
    print()
    print("="*70)
    print("DIAGNOSTIC COMPLETE")
    print("="*70)
    print()
    
    # 6. Recommendations
    print("📋 RECOMMENDATIONS:")
    print()
    
    if not health.get('models_available'):
        print("   • No models available - trigger training:")
        print("     curl -X POST http://localhost:5688/train")
        print()
    
    if total_transactions < 100:
        print("   • Low transaction count - consider:")
        print("     - Running more test transactions through proxy")
        print("     - Lowering min_transactions in config.yaml")
        print()
    
    print("   • View live training logs:")
    print("     tail -f logs/trainer.log  (Linux/Mac)")
    print("     Get-Content logs/trainer.log -Wait  (PowerShell)")
    print()
    
    print("   • Check training status:")
    print("     curl http://localhost:5688/training/status")
    print()


if __name__ == "__main__":
    check_training_status()

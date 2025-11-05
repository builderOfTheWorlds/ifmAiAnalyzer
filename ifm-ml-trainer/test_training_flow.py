"""
End-to-end test of training flow.
Creates sample data, triggers training, and verifies results.
"""
import json
import time
from pathlib import Path
from datetime import datetime
import requests

def create_sample_data(output_dir="./data/captured", num_transactions=20):
    """Create sample transaction data for testing"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    print("📝 Creating sample transaction data...")
    
    transactions = []
    
    for i in range(num_transactions):
        transaction = {
            "transaction_id": f"test_txn_{i:04d}",
            "timestamp": datetime.now().isoformat(),
            "input_format": "json" if i % 2 == 0 else "xml",
            "input_payload": {
                "amount": 100 + (i * 10),
                "currency": "USD" if i % 3 == 0 else "EUR",
                "customer_id": f"CUST_{i % 5}",
                "transaction_type": "payment" if i % 2 == 0 else "refund"
            },
            "output_records": {
                "balance": 1000 - (i * 10),
                "status": "completed",
                "processed": True,
                "fee": 2.5 if i % 2 == 0 else 1.5
            },
            "response_status": 200 if i % 10 != 9 else 500,
            "latency_ms": 50 + (i * 2)
        }
        transactions.append(transaction)
    
    # Save to file
    filename = f"transactions_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = output_path / filename
    
    with open(filepath, 'w') as f:
        json.dump(transactions, f, indent=2)
    
    print(f"   ✓ Created {num_transactions} transactions in {filename}")
    return filepath

def check_service():
    """Check if service is running"""
    print("\n🔍 Checking service status...")
    try:
        response = requests.get("http://localhost:5688/health", timeout=5)
        if response.status_code == 200:
            print("   ✓ Service is running")
            return True
        else:
            print(f"   ✗ Service returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("   ✗ Service is not running")
        print("   → Start with: python main.py")
        return False
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

def trigger_training():
    """Trigger training via API"""
    print("\n🚀 Triggering training...")
    try:
        response = requests.post(
            "http://localhost:5688/train",
            json={"force": True},
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✓ Training started: {result.get('message')}")
            return True
        else:
            print(f"   ✗ Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

def wait_for_training(max_wait_seconds=120):
    """Wait for training to complete"""
    print(f"\n⏳ Waiting for training to complete (max {max_wait_seconds}s)...")
    
    start_time = time.time()
    last_status = None
    
    while (time.time() - start_time) < max_wait_seconds:
        try:
            response = requests.get("http://localhost:5688/training/status", timeout=5)
            if response.status_code == 200:
                status = response.json()
                is_training = status.get('training_in_progress')
                
                if is_training != last_status:
                    if is_training:
                        print("   ⚙️  Training in progress...")
                    else:
                        print("   ✓ Training completed!")
                        return True
                    last_status = is_training
                
                if not is_training and last_status is not None:
                    return True
            
            time.sleep(2)
        
        except KeyboardInterrupt:
            print("\n   ⚠️  Interrupted by user")
            return False
        except Exception as e:
            print(f"   ⚠️  Error checking status: {e}")
            time.sleep(2)
    
    print(f"   ⚠️  Timeout after {max_wait_seconds}s")
    return False

def check_results():
    """Check training results"""
    print("\n📊 Checking training results...")
    
    try:
        # Check if models exist
        response = requests.get("http://localhost:5688/models/latest", timeout=5)
        
        if response.status_code == 200:
            model = response.json()
            print("   ✓ Model trained successfully!")
            print(f"   - Model ID: {model.get('model_id')}")
            print(f"   - Timestamp: {model.get('timestamp')}")
            
            metrics = model.get('metrics', {})
            if metrics:
                print("   - Metrics:")
                r2 = metrics.get('r2_score', 0)
                mae = metrics.get('mae', 0)
                rmse = metrics.get('rmse', 0)
                
                print(f"     • R² Score: {r2:.4f}", end="")
                if r2 > 0.7:
                    print(" (GOOD)")
                elif r2 > 0.4:
                    print(" (MODERATE)")
                else:
                    print(" (NEEDS MORE DATA)")
                
                print(f"     • MAE: {mae:.4f}")
                print(f"     • RMSE: {rmse:.4f}")
            
            return True
        
        elif response.status_code == 404:
            print("   ✗ No model found")
            print("   → Training may have failed. Check logs:")
            print("      tail -f logs/trainer.log")
            return False
        else:
            print(f"   ✗ Error: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

def test_prediction():
    """Test making a prediction"""
    print("\n🔮 Testing prediction...")
    
    # Create test transaction
    test_transaction = {
        "transaction_id": "test_prediction",
        "timestamp": datetime.now().isoformat(),
        "input_format": "json",
        "input_payload": {
            "amount": 150,
            "currency": "USD",
            "customer_id": "CUST_TEST",
            "transaction_type": "payment"
        },
        "response_status": 200,
        "latency_ms": 55
    }
    
    try:
        response = requests.post(
            "http://localhost:5688/predict",
            json={"transactions": [test_transaction]},
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            print("   ✓ Prediction successful!")
            print(f"   - Predictions: {result.get('predictions')}")
            print(f"   - Model ID: {result.get('model_id')}")
            return True
        else:
            print(f"   ✗ Failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return False

def main():
    """Run end-to-end test"""
    print("="*70)
    print("🧪 TRAINING FLOW TEST")
    print("="*70)
    print()
    print("This script will:")
    print("  1. Create sample transaction data")
    print("  2. Check if service is running")
    print("  3. Trigger training")
    print("  4. Wait for completion")
    print("  5. Verify results")
    print("  6. Test predictions")
    print()
    
    input("Press Enter to start...")
    
    # Step 1: Create sample data
    try:
        create_sample_data(num_transactions=20)
    except Exception as e:
        print(f"✗ Failed to create sample data: {e}")
        return
    
    # Step 2: Check service
    if not check_service():
        print("\n❌ Service is not running. Please start it first:")
        print("   python main.py")
        return
    
    # Step 3: Trigger training
    if not trigger_training():
        print("\n❌ Failed to trigger training. Check service logs.")
        return
    
    # Step 4: Wait for completion
    if not wait_for_training(max_wait_seconds=120):
        print("\n⚠️  Training did not complete in time.")
        print("   You can monitor progress with:")
        print("   python watch_training.py")
        print("\n   Or check logs:")
        print("   tail -f logs/trainer.log")
        return
    
    # Step 5: Check results
    if not check_results():
        print("\n❌ Training may have failed. Check logs for details:")
        print("   tail -f logs/trainer.log")
        return
    
    # Step 6: Test prediction
    test_prediction()
    
    print("\n" + "="*70)
    print("✅ TEST COMPLETED SUCCESSFULLY!")
    print("="*70)
    print()
    print("Next steps:")
    print("  • View model details: curl http://localhost:5688/models/latest")
    print("  • Watch training live: python watch_training.py")
    print("  • Check full status: python check_training.py")
    print()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

"""
Diagnostic script to check IFM service connectivity and model availability.
"""
import requests
import os
from pathlib import Path

def check_ml_trainer_service():
    """Check if ML Trainer service is accessible"""
    print("="*70)
    print("CHECKING ML TRAINER SERVICE")
    print("="*70)
    
    ml_trainer_url = "http://localhost:5688"
    
    try:
        # Check health
        response = requests.get(f"{ml_trainer_url}/health", timeout=5)
        if response.status_code == 200:
            print(f"✓ ML Trainer is ACCESSIBLE at {ml_trainer_url}")
            health = response.json()
            print(f"  Status: {health.get('status')}")
            print(f"  Version: {health.get('version')}")
            print(f"  Model loaded: {health.get('model_loaded')}")
        else:
            print(f"✗ ML Trainer returned status code: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print(f"✗ ML Trainer is NOT ACCESSIBLE at {ml_trainer_url}")
        print(f"  Connection refused - service may not be running or not exposed")
    except Exception as e:
        print(f"✗ Error checking ML Trainer: {e}")
    
    print()

def check_nlq_service():
    """Check if NLQ service is accessible"""
    print("="*70)
    print("CHECKING NLQ SERVICE")
    print("="*70)
    
    nlq_url = "http://localhost:5689"
    
    try:
        # Check health
        response = requests.get(f"{nlq_url}/health", timeout=5)
        if response.status_code == 200:
            print(f"✓ NLQ Service is ACCESSIBLE at {nlq_url}")
            health = response.json()
            print(f"  Status: {health.get('status')}")
            print(f"  Engine initialized: {health.get('engine_initialized')}")
            print(f"  Model loaded: {health.get('model_loaded')}")
        else:
            print(f"✗ NLQ Service returned status code: {response.status_code}")
    except requests.exceptions.ConnectionError:
        print(f"✗ NLQ Service is NOT ACCESSIBLE at {nlq_url}")
        print(f"  Connection refused - service may not be running")
    except Exception as e:
        print(f"✗ Error checking NLQ Service: {e}")
    
    print()

def check_model_files():
    """Check if model files exist"""
    print("="*70)
    print("CHECKING MODEL FILES")
    print("="*70)
    
    # Check ML Trainer models
    ml_trainer_models = Path("C:/Users/matt/PycharmProjects/ifmAiAnalyzer/ifm-ml-trainer/models")
    if ml_trainer_models.exists():
        model_files = list(ml_trainer_models.glob("model_latest.pkl"))
        feature_files = list(ml_trainer_models.glob("feature_extractor_latest.pkl"))
        
        if model_files:
            print(f"✓ ML Trainer has model: {model_files[0].name}")
            print(f"  Size: {model_files[0].stat().st_size / 1024:.2f} KB")
        else:
            print("✗ ML Trainer does NOT have model_latest.pkl")
        
        if feature_files:
            print(f"✓ ML Trainer has feature extractor: {feature_files[0].name}")
            print(f"  Size: {feature_files[0].stat().st_size / 1024:.2f} KB")
        else:
            print("✗ ML Trainer does NOT have feature_extractor_latest.pkl")
    else:
        print(f"✗ ML Trainer models directory not found: {ml_trainer_models}")
    
    print()
    
    # Check NLQ Service models
    nlq_models = Path("C:/Users/matt/PycharmProjects/ifmAiAnalyzer/ifm-nlq-service/models")
    if nlq_models.exists():
        model_files = list(nlq_models.glob("model_latest.pkl"))
        feature_files = list(nlq_models.glob("feature_extractor_latest.pkl"))
        
        if model_files:
            print(f"✓ NLQ Service has model: {model_files[0].name}")
            print(f"  Size: {model_files[0].stat().st_size / 1024:.2f} KB")
        else:
            print("✗ NLQ Service does NOT have model_latest.pkl")
        
        if feature_files:
            print(f"✓ NLQ Service has feature extractor: {feature_files[0].name}")
            print(f"  Size: {feature_files[0].stat().st_size / 1024:.2f} KB")
        else:
            print("✗ NLQ Service does NOT have feature_extractor_latest.pkl")
    else:
        print(f"✗ NLQ Service models directory not found: {nlq_models}")
    
    print()

def recommend_solution():
    """Recommend solution based on findings"""
    print("="*70)
    print("RECOMMENDED SOLUTION")
    print("="*70)
    
    ml_trainer_accessible = False
    try:
        response = requests.get("http://localhost:5688/health", timeout=2)
        ml_trainer_accessible = response.status_code == 200
    except:
        pass
    
    ml_trainer_has_model = Path("C:/Users/matt/PycharmProjects/ifmAiAnalyzer/ifm-ml-trainer/models/model_latest.pkl").exists()
    nlq_has_model = Path("C:/Users/matt/PycharmProjects/ifmAiAnalyzer/ifm-nlq-service/models/model_latest.pkl").exists()
    
    if not ml_trainer_accessible and ml_trainer_has_model and not nlq_has_model:
        print("⚠ ML Trainer has models but is not accessible to NLQ Service")
        print()
        print("SOLUTION: Copy models to NLQ Service")
        print()
        print("Run these commands:")
        print('  copy "C:\\Users\\matt\\PycharmProjects\\ifmAiAnalyzer\\ifm-ml-trainer\\models\\model_latest.pkl" "C:\\Users\\matt\\PycharmProjects\\ifmAiAnalyzer\\ifm-nlq-service\\models\\"')
        print('  copy "C:\\Users\\matt\\PycharmProjects\\ifmAiAnalyzer\\ifm-ml-trainer\\models\\feature_extractor_latest.pkl" "C:\\Users\\matt\\PycharmProjects\\ifmAiAnalyzer\\ifm-nlq-service\\models\\"')
        print()
        print("Then restart the NLQ service.")
    
    elif ml_trainer_accessible and not nlq_has_model:
        print("✓ ML Trainer is accessible but NLQ Service hasn't loaded models yet")
        print()
        print("SOLUTION: Restart NLQ Service")
        print("  The NLQ service should automatically fetch models from ML Trainer on startup")
    
    elif not ml_trainer_has_model:
        print("✗ ML Trainer doesn't have trained models")
        print()
        print("SOLUTION: Train a model first")
        print("  POST http://localhost:5688/train")
    
    elif nlq_has_model:
        print("✓ NLQ Service has model files")
        print()
        print("If you're still seeing errors, check:")
        print("  1. Restart the NLQ service")
        print("  2. Check NLQ service logs for model loading errors")
        print("  3. Verify model files are not corrupted")
    
    print()

if __name__ == "__main__":
    print("\n")
    print("╔" + "═"*68 + "╗")
    print("║" + " "*20 + "IFM SERVICES DIAGNOSTIC" + " "*25 + "║")
    print("╚" + "═"*68 + "╝")
    print()
    
    check_ml_trainer_service()
    check_nlq_service()
    check_model_files()
    recommend_solution()
    
    print("="*70)
    print("DIAGNOSTIC COMPLETE")
    print("="*70)

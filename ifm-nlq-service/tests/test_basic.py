"""
Test script for IFM NLQ Service.
Validates configuration and basic imports.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    
    try:
        from src.utils.config import get_config, validate_config
        print("✓ Config module imported")
    except Exception as e:
        print(f"✗ Config import failed: {e}")
        return False
    
    try:
        from src.utils.logger import setup_logging, get_logger
        print("✓ Logger module imported")
    except Exception as e:
        print(f"✗ Logger import failed: {e}")
        return False
    
    try:
        from src.nlq.query_parser import QueryParser, QueryType
        print("✓ Query parser imported")
    except Exception as e:
        print(f"✗ Query parser import failed: {e}")
        return False
    
    try:
        from src.nlq.query_engine import QueryEngine
        print("✓ Query engine imported")
    except Exception as e:
        print(f"✗ Query engine import failed: {e}")
        return False
    
    try:
        from src.nlq.predictor import IFMPredictor
        print("✓ Predictor imported")
    except Exception as e:
        print(f"✗ Predictor import failed: {e}")
        return False
    
    try:
        from src.nlq.response_generator import ResponseGenerator
        print("✓ Response generator imported")
    except Exception as e:
        print(f"✗ Response generator import failed: {e}")
        return False
    
    try:
        from src.nlq.llm_manager import LLMManager
        print("✓ LLM manager imported")
    except Exception as e:
        print(f"✗ LLM manager import failed: {e}")
        return False
    
    print("\n✓ All imports successful!\n")
    return True


def test_config():
    """Test configuration loading"""
    print("Testing configuration...")
    
    try:
        from src.utils.config import get_config, validate_config
        
        config = get_config()
        print(f"✓ Config loaded from: config/")
        
        validate_config(config)
        print("✓ Config validation passed")
        
        print(f"\nService: {config.service.name} v{config.service.version}")
        print(f"Host: {config.service.host}:{config.service.port}")
        print(f"Models path: {config.nlq.models_path}")
        print(f"Classification mode: {config.nlq.classification_mode}")
        print(f"Response mode: {config.nlq.response_mode}")
        
        return True
        
    except Exception as e:
        print(f"✗ Config test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_query_parser():
    """Test query parser basic functionality"""
    print("\nTesting query parser...")
    
    try:
        from src.nlq.query_parser import QueryParser, QueryType
        
        parser = QueryParser()
        
        # Test prediction query
        query = "What will transactionAmount be if partyKey=12345?"
        parsed = parser.parse(query)
        
        print(f"Query: {query}")
        print(f"Type: {parsed['query_type'].value}")
        print(f"Fields: {parsed['fields']}")
        
        if parsed['query_type'] == QueryType.PREDICTION:
            print("✓ Query parser working")
            return True
        else:
            print("✗ Query type detection failed")
            return False
            
    except Exception as e:
        print(f"✗ Query parser test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("=" * 70)
    print("IFM NLQ Service - Test Suite")
    print("=" * 70)
    print()
    
    results = []
    
    # Test imports
    results.append(("Imports", test_imports()))
    
    # Test configuration
    results.append(("Configuration", test_config()))
    
    # Test query parser
    results.append(("Query Parser", test_query_parser()))
    
    # Summary
    print("\n" + "=" * 70)
    print("Test Summary")
    print("=" * 70)
    
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{name:.<50} {status}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✓ All tests passed!")
    else:
        print("✗ Some tests failed")
    print("=" * 70)
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

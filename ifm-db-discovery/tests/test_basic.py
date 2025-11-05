"""
Basic tests for IFM DB Discovery Service
"""
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent / 'src'
sys.path.insert(0, str(src_path))


def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    
    try:
        from src.utils.config import get_config
        from src.utils.logger import get_logger
        from src.discovery.scanner import DatabaseDiscoveryEngine
        from src.api.app import app
        
        print("✓ All imports successful")
        return True
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False


def test_config():
    """Test configuration loading"""
    print("\nTesting configuration...")
    
    try:
        from src.utils.config import get_config
        
        config = get_config()
        
        assert hasattr(config, 'service'), "Missing service config"
        assert hasattr(config, 'discovery'), "Missing discovery config"
        assert hasattr(config, 'databases'), "Missing databases config"
        
        print(f"✓ Configuration loaded: {config.service.name}")
        print(f"  Service port: {config.service.port}")
        print(f"  Cache enabled: {config.discovery.cache.enabled}")
        
        return True
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_discovery_engine_init():
    """Test discovery engine initialization"""
    print("\nTesting discovery engine initialization...")
    
    try:
        from src.utils.config import get_config
        from src.discovery.scanner import DatabaseDiscoveryEngine
        
        config = get_config()
        engine = DatabaseDiscoveryEngine(config)
        
        assert engine is not None, "Engine not created"
        assert hasattr(engine, 'engines'), "Missing engines dict"
        assert hasattr(engine, 'schemas'), "Missing schemas dict"
        
        print(f"✓ Discovery engine initialized")
        return True
    except Exception as e:
        print(f"✗ Discovery engine test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("IFM DB Discovery Service - Basic Tests")
    print("=" * 60)
    
    results = []
    
    results.append(("Imports", test_imports()))
    results.append(("Configuration", test_config()))
    results.append(("Discovery Engine", test_discovery_engine_init()))
    
    print("\n" + "=" * 60)
    print("Test Results:")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{status}: {name}")
    
    total = len(results)
    passed = sum(1 for _, p in results if p)
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

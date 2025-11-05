"""
Test prediction queries against the ML model
"""
import requests
import json
from typing import Dict, Any


def test_prediction(query_data: Dict[str, Any], nlq_url: str = "http://localhost:5689/query"):
    """
    Test a prediction query against the NLQ interface
    
    Args:
        query_data: Query to test
        nlq_url: URL of NLQ service
    """
    print("\n" + "="*80)
    print("🧪 TESTING PREDICTION QUERY")
    print("="*80)
    
    print("\n📤 Query:")
    print(json.dumps(query_data, indent=2))
    
    try:
        response = requests.post(
            nlq_url,
            json=query_data,
            timeout=30
        )
        
        print(f"\n📊 Response Status: {response.status_code}")
        
        result = response.json()
        print("\n📥 Response:")
        print(json.dumps(result, indent=2))
        
        # Analyze result
        print("\n" + "="*80)
        print("📈 ANALYSIS")
        print("="*80)
        
        if result.get('success'):
            confidence = result.get('result', {}).get('confidence', 0)
            predictions = result.get('result', {}).get('predictions', {})
            
            print(f"✅ Success: True")
            print(f"📊 Confidence: {confidence * 100:.1f}%")
            
            if predictions:
                print(f"🎯 Predictions:")
                for key, value in predictions.items():
                    print(f"   • {key}: {value}")
            else:
                print("⚠️  No predictions generated")
                print("\n💡 Possible reasons:")
                print("   1. Insufficient input fields provided")
                print("   2. Input values don't match training data patterns")
                print("   3. Model needs more context to make prediction")
                
            if confidence < 0.5:
                print(f"\n⚠️  Low confidence ({confidence * 100:.1f}%)")
                print("💡 Suggestions:")
                print("   1. Add more input fields from common fields list")
                print("   2. Use realistic values from your actual data")
                print("   3. Run: python inspect_fields.py")
            elif confidence < 0.7:
                print(f"\n✓ Moderate confidence ({confidence * 100:.1f}%)")
                print("💡 Could improve by adding more relevant fields")
            else:
                print(f"\n✅ Good confidence ({confidence * 100:.1f}%)")
                
        else:
            print(f"❌ Success: False")
            print(f"⚠️  Error: {result.get('error', 'Unknown error')}")
            
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Cannot connect to {nlq_url}")
        print("💡 Make sure the NLQ service is running:")
        print("   docker-compose up -d")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")


def run_test_suite():
    """Run a suite of test queries"""
    
    print("="*80)
    print("🧪 ML MODEL PREDICTION TEST SUITE")
    print("="*80)
    print("\nThis will test various query patterns to help diagnose issues")
    
    # Test 1: Minimal query (expected to fail/low confidence)
    test_prediction({
        "query": "Predict transaction amount for party 12345"
    })
    
    # Test 2: Natural language with more context
    test_prediction({
        "query": "What will the transaction amount be for party 12345 with merchant MERCH_001 in USD?"
    })
    
    # Test 3: Structured query format
    test_prediction({
        "query_type": "prediction",
        "target_field": "transactionamount",
        "input_data": {
            "partyKey": 12345,
            "accountNumber": "ACC123456",
            "transactionType": "purchase",
            "merchantId": "MERCH_001",
            "currency": "USD"
        }
    })
    
    print("\n" + "="*80)
    print("✅ TEST SUITE COMPLETE")
    print("="*80)
    print("\n💡 Next steps:")
    print("1. Review confidence scores above")
    print("2. If all tests show low confidence, run: python inspect_fields.py")
    print("3. Use actual field names and values from your training data")
    print("4. Provide 5-10 of the most common fields for best results")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test ML model predictions")
    parser.add_argument("--url", default="http://localhost:5689/query",
                       help="NLQ service URL")
    parser.add_argument("--query", help="Custom query to test (JSON string)")
    parser.add_argument("--suite", action="store_true",
                       help="Run full test suite")
    
    args = parser.parse_args()
    
    if args.suite:
        run_test_suite()
    elif args.query:
        try:
            query_data = json.loads(args.query)
            test_prediction(query_data, args.url)
        except json.JSONDecodeError as e:
            print(f"❌ Invalid JSON: {e}")
            print("\nExample usage:")
            print('python test_predictions.py --query \'{"query": "Predict amount for party 12345"}\'')
    else:
        # Default: run single basic test
        test_prediction({
            "query": "Predict transaction amount for party 12345"
        }, args.url)

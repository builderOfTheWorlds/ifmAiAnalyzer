"""
Inspect available fields in training data to help construct better queries.
"""
import json
import sys
from pathlib import Path
from collections import Counter, defaultdict
from typing import Dict, List, Any


def flatten_dict(data: Any, prefix: str = '') -> Dict[str, Any]:
    """Flatten nested dictionary structure"""
    flattened = {}
    
    if isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, (dict, list)) and len(str(value)) < 100:
                flattened.update(flatten_dict(value, new_key))
            else:
                flattened[new_key] = value
    
    elif isinstance(data, list):
        for idx, item in enumerate(data[:3]):  # Only first 3 items
            new_key = f"{prefix}[{idx}]"
            if isinstance(item, dict):
                flattened.update(flatten_dict(item, new_key))
            else:
                flattened[new_key] = item
    
    return flattened


def analyze_transactions(data_dir: str = "./data/captured", max_files: int = 5):
    """Analyze transaction structure and common fields"""
    
    data_path = Path(data_dir)
    if not data_path.exists():
        print(f"❌ Data directory not found: {data_dir}")
        return
    
    json_files = list(data_path.glob("transactions_*.json"))
    if not json_files:
        print(f"❌ No transaction files found in {data_dir}")
        return
    
    print(f"📊 Analyzing {len(json_files)} transaction files...\n")
    
    # Collect field statistics
    input_field_counts = Counter()
    input_field_samples = defaultdict(list)
    output_field_counts = Counter()
    amount_samples = []
    
    total_transactions = 0
    
    for json_file in json_files[:max_files]:
        try:
            with open(json_file, 'r') as f:
                transactions = json.load(f)
            
            for tx in transactions:
                total_transactions += 1
                
                # Analyze input fields
                if 'input_payload' in tx:
                    flattened = flatten_dict(tx['input_payload'])
                    
                    for field, value in flattened.items():
                        input_field_counts[field] += 1
                        
                        # Store sample values (max 5 per field)
                        if len(input_field_samples[field]) < 5:
                            input_field_samples[field].append(value)
                
                # Collect transaction amounts if present
                if 'input_payload' in tx:
                    payload = tx['input_payload']
                    if 'transactionamount' in str(payload).lower():
                        amount_samples.append(tx['input_payload'])
                
                # Analyze output fields
                if 'output_records' in tx and tx['output_records']:
                    flattened = flatten_dict(tx['output_records'])
                    for field in flattened.keys():
                        output_field_counts[field] += 1
                        
        except Exception as e:
            print(f"⚠️  Error reading {json_file.name}: {e}")
            continue
    
    print(f"✅ Analyzed {total_transactions} transactions\n")
    
    # Display results
    print("="*80)
    print("🔑 TOP 30 INPUT FIELDS (Most Common)")
    print("="*80)
    
    for field, count in input_field_counts.most_common(30):
        pct = (count / total_transactions) * 100
        samples = input_field_samples[field][:3]
        sample_str = ", ".join([str(s)[:30] for s in samples])
        
        print(f"\n{field}")
        print(f"  Frequency: {count:,} ({pct:.1f}%)")
        print(f"  Samples: {sample_str}")
    
    # Show sample transaction structure
    if json_files:
        print("\n" + "="*80)
        print("📄 SAMPLE TRANSACTION STRUCTURE")
        print("="*80)
        
        with open(json_files[0], 'r') as f:
            sample = json.load(f)[0]
        
        print("\nInput Payload Keys:")
        if 'input_payload' in sample:
            for key in sample['input_payload'].keys():
                print(f"  • {key}")
        
        print("\nFull Sample (first transaction):")
        print(json.dumps(sample.get('input_payload', {}), indent=2)[:1000])
    
    # Show output fields
    if output_field_counts:
        print("\n" + "="*80)
        print("🎯 OUTPUT FIELDS (Database Changes)")
        print("="*80)
        for field, count in output_field_counts.most_common(15):
            pct = (count / total_transactions) * 100
            print(f"  {field}: {count:,} ({pct:.1f}%)")
    
    # Generate example query
    print("\n" + "="*80)
    print("💡 EXAMPLE QUERY FOR NLQ")
    print("="*80)
    
    top_fields = dict(input_field_counts.most_common(10))
    example_query = {
        "predict": "transactionamount",
        "input": {}
    }
    
    for field in list(top_fields.keys())[:8]:
        if field in input_field_samples and input_field_samples[field]:
            sample_val = input_field_samples[field][0]
            # Use actual sample value
            example_query["input"][field] = sample_val
    
    print("\n```json")
    print(json.dumps(example_query, indent=2))
    print("```")
    
    print("\n" + "="*80)
    print("📝 RECOMMENDATIONS")
    print("="*80)
    print("""
1. Use the top fields shown above in your queries
2. Provide actual values from your data (not test values like '12345?')
3. Include at least 5-10 of the most common fields for better predictions
4. Match the data types (numbers as numbers, strings as strings)
5. Re-train the model after adjusting hyperparameters
    """)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Inspect transaction fields")
    parser.add_argument("--data-dir", default="data/captured", 
                       help="Path to captured transaction data")
    parser.add_argument("--max-files", type=int, default=10,
                       help="Maximum number of files to analyze")
    
    args = parser.parse_args()
    
    analyze_transactions(args.data_dir, args.max_files)

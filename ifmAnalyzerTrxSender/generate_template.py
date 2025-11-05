
import json
import pandas as pd
from datetime import datetime, timedelta
import random
import argparse
from pathlib import Path


def flatten_json(nested_json, parent_key='', sep='.'):
    """
    Flatten a nested JSON structure into a single level dictionary.

    Args:
        nested_json: The JSON object to flatten
        parent_key: The base key for recursion
        sep: Separator for nested keys

    Returns:
        Flattened dictionary
    """
    items = []

    if isinstance(nested_json, dict):
        for k, v in nested_json.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(flatten_json(v, new_key, sep=sep).items())
            elif isinstance(v, list):
                # Handle lists by indexing
                for i, item in enumerate(v):
                    items.extend(flatten_json(item, f"{new_key}[{i}]", sep=sep).items())
            else:
                items.append((new_key, v))
    else:
        items.append((parent_key, nested_json))

    return dict(items)


def generate_sample_value(original_value, field_name):
    """
    Generate a sample value based on the original value type and field name.

    Args:
        original_value: The original value from the template
        field_name: The name of the field (for context-aware generation)

    Returns:
        A generated sample value
    """
    if original_value is None:
        return None

    # Boolean
    if isinstance(original_value, bool):
        return random.choice([True, False])

    # Number (int or float)
    if isinstance(original_value, (int, float)):
        if 'amount' in field_name.lower() or 'balance' in field_name.lower():
            return round(random.uniform(100, 100000), 2)
        elif 'score' in field_name.lower():
            return round(random.uniform(0, 100), 2)
        elif 'limit' in field_name.lower():
            return round(random.uniform(1000, 50000), 2)
        else:
            return random.randint(1, 10000) if isinstance(original_value, int) else round(random.uniform(1, 1000), 2)

    # String
    if isinstance(original_value, str):
        # Date/DateTime
        if any(date_indicator in field_name.lower() for date_indicator in ['date', 'datetime']):
            base_date = datetime.now()
            random_days = random.randint(-365, 365)
            new_date = base_date + timedelta(days=random_days)
            # Preserve original format if possible
            if 'T' in original_value:
                return new_date.strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + '+01:00'
            return new_date.strftime('%Y-%m-%d')

        # Email
        if 'email' in field_name.lower():
            domains = ['example.com', 'test.com', 'demo.com', 'sample.com']
            return f"user{random.randint(1, 999)}@{random.choice(domains)}"

        # Phone
        if 'phone' in field_name.lower():
            return f"+1{random.randint(1000000000, 9999999999)}"

        # Country Code
        if 'countrycd' in field_name.lower() or field_name.lower().endswith('countrycd'):
            return random.choice(['US', 'FR', 'GB', 'DE', 'CA', 'JP', 'CN'])

        # Currency
        if 'currency' in field_name.lower():
            return random.choice(['USD', 'EUR', 'GBP', 'JPY', 'CAD'])

        # Transaction Type
        if 'transactiontype' in field_name.lower():
            return random.choice(['WIRE', 'ACH', 'CHECK', 'CASH', 'TRANSFER'])

        # Status
        if 'status' in field_name.lower():
            return random.choice(['active', 'inactive', 'pending', 'closed'])

        # Direction
        if 'direction' in field_name.lower() or field_name.lower().endswith('directioncd'):
            return random.choice(['I', 'O'])

        # Channel
        if 'channel' in field_name.lower():
            return random.choice(['WEB', 'MOBILE', 'BRANCH', 'ATM', 'PHONE'])

        # Key/ID fields
        if any(id_field in field_name.lower() for id_field in ['key', 'id', 'number']):
            if 'routing' in field_name.lower():
                return f"{random.randint(100000000, 999999999)}"
            return f"{field_name.split('.')[-1]}_{random.randint(1000, 9999)}"

        # City
        if 'city' in field_name.lower():
            return random.choice(['New York', 'London', 'Paris', 'Tokyo', 'Sydney', 'Toronto', 'Berlin'])

        # State
        if 'state' in field_name.lower():
            return random.choice(['NY', 'CA', 'TX', 'FL', 'IL', 'PA'])

        # Zip
        if 'zip' in field_name.lower() or 'postcode' in field_name.lower():
            return f"{random.randint(10000, 99999)}"

        # IP Address
        if 'ip' in field_name.lower():
            return f"{random.randint(1, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(0, 255)}"

        # Default string variation
        return f"{original_value}_{random.randint(1, 10)}"

    return original_value


def json_to_excel_template(json_file_path, output_excel_path, num_sample_rows=10):
    """
    Convert a JSON template file to an Excel file with flattened columns and sample data.

    Args:
        json_file_path: Path to the input JSON file
        output_excel_path: Path for the output Excel file
        num_sample_rows: Number of sample data rows to generate (default: 10)
    """
    # Read JSON file
    with open(json_file_path, 'r') as f:
        json_data = json.load(f)

    # Flatten the JSON
    flattened_template = flatten_json(json_data)

    # Generate sample rows
    sample_data = []
    for i in range(num_sample_rows):
        sample_row = {}
        for field_path, original_value in flattened_template.items():
            sample_row[field_path] = generate_sample_value(original_value, field_path)
        sample_data.append(sample_row)

    # Create DataFrame
    df = pd.DataFrame(sample_data)

    # Write to Excel
    df.to_excel(output_excel_path, index=False, sheet_name='Transactions')

    print(f"✓ Excel template generated: {output_excel_path}")
    print(f"  - Columns: {len(df.columns)}")
    print(f"  - Sample rows: {len(df)}")
    print(f"\nColumn names (first 10):")
    for col in list(df.columns)[:10]:
        print(f"  - {col}")
    if len(df.columns) > 10:
        print(f"  ... and {len(df.columns) - 10} more")


def main():
    parser = argparse.ArgumentParser(
        description='Generate Excel template from JSON transaction template'
    )
    parser.add_argument(
        'json_file',
        help='Path to input JSON template file'
    )
    parser.add_argument(
        '-o', '--output',
        default='transaction_template.xlsx',
        help='Output Excel file path (default: transaction_template.xlsx)'
    )
    parser.add_argument(
        '-n', '--num-rows',
        type=int,
        default=10,
        help='Number of sample rows to generate (default: 10)'
    )

    args = parser.parse_args()

    # Validate input file exists
    if not Path(args.json_file).exists():
        print(f"Error: JSON file not found: {args.json_file}")
        return 1

    # Generate Excel template
    json_to_excel_template(args.json_file, args.output, args.num_rows)

    return 0


if __name__ == '__main__':
    exit(main())



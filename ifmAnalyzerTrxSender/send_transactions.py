
import json
import pandas as pd
import requests
import time
import argparse
import logging
from pathlib import Path
from typing import Dict, Any
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('transaction_sender.log')
    ]
)
logger = logging.getLogger(__name__)


def unflatten_dict(flat_dict: Dict[str, Any], sep: str = '.') -> Dict[str, Any]:
    """
    Convert a flattened dictionary back to nested structure.

    Args:
        flat_dict: Dictionary with flattened keys
        sep: Separator used in flattened keys

    Returns:
        Nested dictionary
    """
    result = {}

    for key, value in flat_dict.items():
        # Skip NaN values
        if pd.isna(value):
            continue

        parts = key.split(sep)
        current = result

        for i, part in enumerate(parts[:-1]):
            if part not in current:
                current[part] = {}
            current = current[part]

        current[parts[-1]] = value

    return result


def send_transaction(transaction_data: Dict[str, Any], api_endpoint: str,
                     headers: Dict[str, str] = None, timeout: int = 30) -> Dict[str, Any]:
    """
    Send a transaction to the API endpoint.

    Args:
        transaction_data: The transaction payload
        api_endpoint: API endpoint URL
        headers: Optional HTTP headers
        timeout: Request timeout in seconds

    Returns:
        Response dictionary with status and data
    """
    if headers is None:
        headers = {'Content-Type': 'application/json'}

    try:
        response = requests.post(
            api_endpoint,
            json=transaction_data,
            headers=headers,
            timeout=timeout
        )

        return {
            'success': response.status_code in [200, 201, 202],
            'status_code': response.status_code,
            'response': response.text,
            'error': None
        }

    except requests.exceptions.Timeout:
        return {
            'success': False,
            'status_code': None,
            'response': None,
            'error': 'Request timeout'
        }
    except requests.exceptions.ConnectionError:
        return {
            'success': False,
            'status_code': None,
            'response': None,
            'error': 'Connection error'
        }
    except Exception as e:
        return {
            'success': False,
            'status_code': None,
            'response': None,
            'error': str(e)
        }


def process_excel_transactions(excel_file: str, api_endpoint: str,
                               rate_limit: float = 0, batch_size: int = 1,
                               retry_on_failure: bool = False, max_retries: int = 3,
                               api_key: str = None):
    """
    Read Excel file and send transactions to API.

    Args:
        excel_file: Path to Excel file
        api_endpoint: API endpoint URL
        rate_limit: Seconds to wait between requests (0 = no limit)
        batch_size: Number of transactions to send before logging progress
        retry_on_failure: Whether to retry failed transactions
        max_retries: Maximum number of retries per transaction
        api_key: Optional API key for authentication
    """
    logger.info(f"Reading Excel file: {excel_file}")

    # Read Excel file
    df = pd.read_excel(excel_file, sheet_name='Transactions')
    total_rows = len(df)

    logger.info(f"Loaded {total_rows} transactions with {len(df.columns)} fields")

    # Prepare headers
    headers = {'Content-Type': 'application/json'}
    if api_key:
        headers['Authorization'] = f'Bearer {api_key}'

    # Statistics
    stats = {
        'total': total_rows,
        'success': 0,
        'failed': 0,
        'errors': []
    }

    # Process each row
    for idx, row in df.iterrows():
        transaction_num = idx + 1

        # Convert row to dictionary and unflatten
        flat_transaction = row.to_dict()
        nested_transaction = unflatten_dict(flat_transaction)

        logger.info(f"Processing transaction {transaction_num}/{total_rows}")

        # Attempt to send transaction
        attempt = 0
        success = False

        while attempt < (max_retries if retry_on_failure else 1) and not success:
            attempt += 1

            if attempt > 1:
                logger.info(f"  Retry attempt {attempt}/{max_retries}")

            result = send_transaction(nested_transaction, api_endpoint, headers)

            if result['success']:
                stats['success'] += 1
                logger.info(f"  ✓ Success (Status: {result['status_code']})")
                success = True
            else:
                if attempt == (max_retries if retry_on_failure else 1):
                    stats['failed'] += 1
                    error_msg = result['error'] or f"HTTP {result['status_code']}"
                    logger.error(f"  ✗ Failed: {error_msg}")
                    stats['errors'].append({
                        'transaction_num': transaction_num,
                        'error': error_msg
                    })
                else:
                    logger.warning(f"  ⚠ Attempt {attempt} failed, retrying...")
                    time.sleep(1)  # Wait 1 second before retry

        # Rate limiting
        if rate_limit > 0 and transaction_num < total_rows:
            time.sleep(rate_limit)

        # Progress update
        if transaction_num % batch_size == 0:
            logger.info(f"Progress: {transaction_num}/{total_rows} "
                        f"(Success: {stats['success']}, Failed: {stats['failed']})")

    # Final summary
    logger.info("\n" + "=" * 60)
    logger.info("FINAL SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Total transactions: {stats['total']}")
    logger.info(f"Successful: {stats['success']} ({stats['success'] / stats['total'] * 100:.1f}%)")
    logger.info(f"Failed: {stats['failed']} ({stats['failed'] / stats['total'] * 100:.1f}%)")

    if stats['errors']:
        logger.info(f"\nFailed transactions:")
        for error in stats['errors'][:10]:  # Show first 10 errors
            logger.info(f"  - Transaction #{error['transaction_num']}: {error['error']}")
        if len(stats['errors']) > 10:
            logger.info(f"  ... and {len(stats['errors']) - 10} more errors")

    logger.info("=" * 60)

    return stats


def main():
    parser = argparse.ArgumentParser(
        description='Send transactions from Excel file to API'
    )
    parser.add_argument(
        'excel_file',
        help='Path to Excel file with transactions'
    )
    parser.add_argument(
        'api_endpoint',
        help='API endpoint URL'
    )
    parser.add_argument(
        '-r', '--rate-limit',
        type=float,
        default=0,
        help='Seconds to wait between requests (default: 0 = no limit)'
    )
    parser.add_argument(
        '-b', '--batch-size',
        type=int,
        default=10,
        help='Progress update frequency (default: 10)'
    )
    parser.add_argument(
        '--retry',
        action='store_true',
        help='Retry failed transactions'
    )
    parser.add_argument(
        '--max-retries',
        type=int,
        default=3,
        help='Maximum retry attempts (default: 3)'
    )
    parser.add_argument(
        '--api-key',
        help='API key for authentication'
    )

    args = parser.parse_args()

    # Validate input file
    if not Path(args.excel_file).exists():
        logger.error(f"Excel file not found: {args.excel_file}")
        return 1

    # Process transactions
    try:
        stats = process_excel_transactions(
            excel_file=args.excel_file,
            api_endpoint=args.api_endpoint,
            rate_limit=args.rate_limit,
            batch_size=args.batch_size,
            retry_on_failure=args.retry,
            max_retries=args.max_retries,
            api_key=args.api_key
        )

        # Exit with error code if any transactions failed
        return 0 if stats['failed'] == 0 else 1

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}", exc_info=True)
        return 1


if __name__ == '__main__':
    exit(main())

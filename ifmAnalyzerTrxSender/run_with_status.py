#!/usr/bin/env python3
"""
Wrapper script to run transaction sender and update status file
"""
import subprocess
import json
import re
import sys
from pathlib import Path
from datetime import datetime

# Status file location (shared with dashboard)
STATUS_FILE = Path('/tmp/ifm_transaction_sender_state.json')


def update_status(status, message, success_count=None, failed_count=None):
    """Update the status file"""
    try:
        state = {
            'last_run': datetime.utcnow().isoformat(),
            'status': status,
            'message': message,
            'success_count': success_count,
            'failed_count': failed_count
        }
        
        STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(STATUS_FILE, 'w') as f:
            json.dump(state, f, indent=2)
        
        print(f"Status updated: {status}")
    except Exception as e:
        print(f"Warning: Could not update status file: {e}")


def parse_summary(output):
    """Parse the final summary from send_transactions.py output"""
    try:
        # Look for the summary in the output
        lines = output.split('\n')
        
        success_count = None
        failed_count = None
        
        for line in lines:
            if 'Successful:' in line:
                match = re.search(r'Successful:\s*(\d+)', line)
                if match:
                    success_count = int(match.group(1))
            elif 'Failed:' in line:
                match = re.search(r'Failed:\s*(\d+)', line)
                if match:
                    failed_count = int(match.group(1))
        
        return success_count, failed_count
    except Exception as e:
        print(f"Warning: Could not parse summary: {e}")
        return None, None


def main():
    """Main execution"""
    print("Starting transaction sender with status tracking...")
    
    # Update status: starting
    update_status('running', 'Transaction sender is starting...')
    
    # Get command line arguments from environment
    import os
    excel_file = os.getenv('EXCEL_FILE', '/app/data/transactions.xlsx')
    api_endpoint = os.getenv('API_ENDPOINT', 'http://ifm_proxy:5687')
    rate_limit = os.getenv('RATE_LIMIT', '0')
    batch_size = os.getenv('BATCH_SIZE', '10')
    retry_flag = '--retry' if os.getenv('RETRY_ON_FAILURE', 'false').lower() == 'true' else ''
    max_retries = os.getenv('MAX_RETRIES', '3')
    api_key = os.getenv('API_KEY', '')
    
    # Check if Excel file exists
    if not Path(excel_file).exists():
        # Try to generate from template
        json_template = os.getenv('JSON_TEMPLATE', '/app/config/template.json')
        
        if Path(json_template).exists():
            print(f"Excel file not found. Generating from template: {json_template}")
            update_status('generating', 'Generating Excel file from template...')
            
            try:
                subprocess.run(
                    ['python', 'generate_template.py', json_template, '-o', excel_file, '-n', '10'],
                    check=True
                )
                print(f"Template generated: {excel_file}")
            except subprocess.CalledProcessError as e:
                update_status('failed', f'Failed to generate template: {e}')
                return 1
        else:
            update_status('failed', f'Excel file not found: {excel_file}')
            print(f"Error: Excel file not found and no template available")
            return 1
    
    # Build command
    cmd = [
        'python', 'send_transactions.py',
        excel_file,
        api_endpoint,
        '--rate-limit', rate_limit,
        '--batch-size', batch_size,
        '--max-retries', max_retries
    ]
    
    if retry_flag:
        cmd.append(retry_flag)
    
    if api_key:
        cmd.extend(['--api-key', api_key])
    
    print(f"Running: {' '.join(cmd)}")
    update_status('running', 'Sending transactions...')
    
    try:
        # Run the transaction sender and capture output
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True
        )
        
        # Print output in real-time
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        
        # Parse the summary
        success_count, failed_count = parse_summary(result.stdout)
        
        if result.returncode == 0:
            update_status(
                'completed',
                f'Successfully sent {success_count or "all"} transactions',
                success_count=success_count,
                failed_count=failed_count or 0
            )
            return 0
        else:
            update_status(
                'failed',
                f'Transaction sending failed with code {result.returncode}',
                success_count=success_count,
                failed_count=failed_count
            )
            return result.returncode
            
    except KeyboardInterrupt:
        print("\nTransaction sending interrupted by user")
        update_status('interrupted', 'Interrupted by user')
        return 130
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        update_status('error', f'Error: {str(e)}')
        return 1


if __name__ == '__main__':
    sys.exit(main())

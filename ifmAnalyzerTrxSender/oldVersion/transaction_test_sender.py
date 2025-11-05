#!/usr/bin/env python3
"""
Transaction Test Sender
Generates and sends permutations of transaction JSON to test API endpoint
"""

import requests
import json
import logging
import time
import itertools
from datetime import datetime, timedelta
from typing import List, Dict, Any, Iterator
import configparser
import random
import sys
import threading
from queue import Queue
from concurrent.futures import ThreadPoolExecutor, as_completed


class TransactionGenerator:
    """Generates permutations of transaction data"""

    def __init__(self, config: configparser.ConfigParser):
        self.config = config

        # Set random seed for reproducibility if specified
        seed = config.get('GENERATOR', 'random_seed', fallback='')
        if seed:
            random.seed(int(seed))

        # Get variation counts from config
        self.num_channels = config.getint('TEST_DATA', 'num_channels', fallback=4)
        self.num_transaction_types = config.getint('TEST_DATA', 'num_transaction_types', fallback=5)
        self.num_amounts = config.getint('TEST_DATA', 'num_amounts', fallback=10)
        self.num_party_types = config.getint('TEST_DATA', 'num_party_types', fallback=2)
        self.num_funds_directions = config.getint('TEST_DATA', 'num_funds_directions', fallback=2)
        self.num_routing_types = config.getint('TEST_DATA', 'num_routing_types', fallback=2)
        self.num_account_variations = config.getint('TEST_DATA', 'num_account_variations', fallback=5)
        self.num_timestamp_variations = config.getint('TEST_DATA', 'num_timestamp_variations', fallback=10)

        # Define value pools
        self.channels = ['WEB', 'MOBILE', 'BRANCH', 'ATM'][:self.num_channels]
        self.transaction_types = ['WIRE', 'ACH', 'CHECK', 'DEBIT', 'CREDIT'][:self.num_transaction_types]
        self.party_types = ['INDIVIDUAL', 'BUSINESS'][:self.num_party_types]
        self.funds_directions = ['I', 'O'][:self.num_funds_directions]
        self.routing_types = ['ABA', 'SWIFT'][:self.num_routing_types]
        self.is_originated_values = [True, False]

        # Generate amount variations
        self.amounts = self._generate_amounts()

        # Generate timestamp variations
        self.timestamps = self._generate_timestamps()

        # Account variation indices
        self.account_variations = list(range(1, self.num_account_variations + 1))

    def _generate_amounts(self) -> List[float]:
        """Generate a variety of transaction amounts"""
        amounts = [
            0.01, 1.00, 10.00, 50.00, 100.00,
            499.99, 500.00, 1000.00, 5000.00, 10000.00,
            25000.00, 50000.00, 100000.00
        ]
        return amounts[:self.num_amounts]

    def _generate_timestamps(self) -> List[str]:
        """Generate varied timestamps"""
        base_time = datetime.now()
        timestamps = []

        for i in range(self.num_timestamp_variations):
            # Generate timestamps spread over the last 30 days
            offset_days = random.randint(0, 30)
            offset_hours = random.randint(0, 23)
            offset_minutes = random.randint(0, 59)

            timestamp = base_time - timedelta(
                days=offset_days,
                hours=offset_hours,
                minutes=offset_minutes
            )

            # Format with timezone offset
            timestamps.append(timestamp.strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + '-06:00')

        return timestamps

    def _generate_routing_number(self, variation: int, routing_type: str) -> str:
        """Generate valid-looking routing numbers"""
        if routing_type == 'ABA':
            # ABA routing numbers are 9 digits
            base = 123125000
            return str(base + variation)
        else:  # SWIFT
            # SWIFT codes are 8-11 characters
            return f"SWIFT{variation:03d}XXX"

    def generate_transaction(self, variation_params: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a single transaction JSON with given parameters"""
        account_var = variation_params['account_variation']

        transaction = {
            "generic": {
                "baseTransactionA": {
                    "partyKey": f"SPT_partyKey_{account_var:03d}",
                    "userId": f"SPT_user_{account_var:03d}",
                    "transactionNormalizedDateTime": variation_params['timestamp'],
                    "channel": variation_params['channel']
                },
                "baseTransactionC": {
                    "transactionKey": variation_params['transaction_key'],
                    "transactionType": variation_params['transaction_type'],
                    "transactionNormalizedAmount": variation_params['amount']
                },
                "monetaryTransactionA": {
                    "isOriginated": variation_params['is_originated']
                },
                "monetaryTransactionB": {
                    "payeeAccountKey": f"payeeSPTAccountKey_{account_var:03d}",
                    "fundsDirectionCd": variation_params['funds_direction'],
                    "payeeDataAccountNumber": f"payeeSPTDataAccountNumber_{account_var:03d}"
                },
                "partyReference": {
                    "partyType": variation_params['party_type']
                },
                "trxPayeeAccountData": {
                    "routingNumber": self._generate_routing_number(
                        account_var,
                        variation_params['routing_type']
                    ),
                    "routingType": variation_params['routing_type']
                }
            }
        }

        return transaction

    def generate_all_permutations(self) -> Iterator[Dict[str, Any]]:
        """Generate all permutations of transaction variations"""
        counter = 0

        # Create all combinations using itertools.product
        for params in itertools.product(
            self.channels,
            self.transaction_types,
            self.amounts,
            self.party_types,
            self.funds_directions,
            self.routing_types,
            self.is_originated_values,
            self.account_variations,
            self.timestamps
        ):
            counter += 1

            variation_params = {
                'channel': params[0],
                'transaction_type': params[1],
                'amount': params[2],
                'party_type': params[3],
                'funds_direction': params[4],
                'routing_type': params[5],
                'is_originated': params[6],
                'account_variation': params[7],
                'timestamp': params[8],
                'transaction_key': f"test_trx_{counter:08d}"
            }

            yield self.generate_transaction(variation_params)

    def estimate_total_permutations(self) -> int:
        """Calculate total number of permutations"""
        return (
            len(self.channels) *
            len(self.transaction_types) *
            len(self.amounts) *
            len(self.party_types) *
            len(self.funds_directions) *
            len(self.routing_types) *
            len(self.is_originated_values) *
            len(self.account_variations) *
            len(self.timestamps)
        )


class TransactionSender:
    """Sends transactions to the API endpoint"""

    def __init__(self, config: configparser.ConfigParser):
        self.config = config
        self.endpoint = config.get('API', 'endpoint')
        self.delay = config.getfloat('TIMING', 'delay_between_requests', fallback=0.1)
        self.max_transactions = config.getint('GENERATOR', 'max_transactions', fallback=0)
        self.num_threads = config.getint('THREADING', 'num_threads', fallback=1)

        # Setup logging
        self._setup_logging()

        # Thread-safe statistics
        self.total_sent = 0
        self.total_success = 0
        self.total_failed = 0
        self.stats_lock = threading.Lock()
        self.start_time = None

    def _setup_logging(self):
        """Configure logging to file and console"""
        log_file = self.config.get('LOGGING', 'log_file', fallback='transaction_test_log.txt')
        log_level = self.config.get('LOGGING', 'log_level', fallback='INFO')

        # Create logger
        self.logger = logging.getLogger('TransactionSender')
        self.logger.setLevel(getattr(logging, log_level))

        # File handler
        file_handler = logging.FileHandler(log_file, mode='w')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)

        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level))
        console_format = logging.Formatter('%(levelname)s - %(message)s')
        console_handler.setFormatter(console_format)

        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def send_transaction(self, transaction: Dict[str, Any], transaction_num: int) -> bool:
        """Send a single transaction to the API"""
        try:
            self.logger.debug(f"Sending transaction #{transaction_num}")
            self.logger.debug(f"Payload: {json.dumps(transaction, indent=2)}")

            response = requests.post(
                self.endpoint,
                json=transaction,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )

            self.logger.debug(f"Response status: {response.status_code}")
            self.logger.debug(f"Response body: {response.text}")

            if response.status_code in [200, 201, 202]:
                with self.stats_lock:
                    self.total_success += 1
                self.logger.info(
                    f"Transaction #{transaction_num} sent successfully "
                    f"(status: {response.status_code})"
                )
                return True
            else:
                with self.stats_lock:
                    self.total_failed += 1
                self.logger.warning(
                    f"Transaction #{transaction_num} failed "
                    f"(status: {response.status_code}, response: {response.text})"
                )
                return False

        except requests.exceptions.RequestException as e:
            with self.stats_lock:
                self.total_failed += 1
            self.logger.error(f"Transaction #{transaction_num} error: {str(e)}")
            return False
        except Exception as e:
            with self.stats_lock:
                self.total_failed += 1
            self.logger.error(f"Transaction #{transaction_num} unexpected error: {str(e)}")
            return False

    def _send_with_delay(self, transaction_data: tuple) -> bool:
        """Helper method to send transaction with delay (thread-safe)"""
        transaction, transaction_num = transaction_data

        # Apply delay if configured
        if self.delay > 0:
            time.sleep(self.delay)

        # Send the transaction
        result = self.send_transaction(transaction, transaction_num)

        # Update sent counter (thread-safe)
        with self.stats_lock:
            self.total_sent += 1

        return result

    def run(self, generator: TransactionGenerator):
        """Main execution loop with multi-threading"""
        self.start_time = time.time()

        total_permutations = generator.estimate_total_permutations()
        max_to_send = total_permutations if self.max_transactions == 0 else min(
            self.max_transactions,
            total_permutations
        )

        print("=" * 70)
        print("Transaction Test Sender (Multi-threaded)")
        print("=" * 70)
        print(f"API Endpoint: {self.endpoint}")
        print(f"Total possible permutations: {total_permutations:,}")
        print(f"Transactions to send: {max_to_send:,}")
        print(f"Threads: {self.num_threads}")
        print(f"Delay between requests: {self.delay}s")
        if self.delay > 0:
            print(f"Estimated time (with delay): {max_to_send * self.delay / self.num_threads:.1f}s ({max_to_send * self.delay / self.num_threads / 60:.1f} minutes)")
        print("=" * 70)
        print()

        self.logger.info(f"Starting test run - sending {max_to_send:,} transactions with {self.num_threads} threads")

        # Prepare transactions list
        transactions_to_send = []
        for transaction_num, transaction in enumerate(generator.generate_all_permutations(), start=1):
            transactions_to_send.append((transaction, transaction_num))
            if transaction_num >= max_to_send:
                break

        try:
            # Use ThreadPoolExecutor for parallel execution
            with ThreadPoolExecutor(max_workers=self.num_threads) as executor:
                # Submit all tasks
                futures = {executor.submit(self._send_with_delay, trx_data): trx_data[1]
                          for trx_data in transactions_to_send}

                completed = 0
                last_report_time = time.time()
                report_interval = 0.5  # Report every 0.5 seconds

                # Process completed futures
                for future in as_completed(futures):
                    completed += 1

                    # Progress reporting
                    current_time = time.time()
                    if (current_time - last_report_time >= report_interval) or completed == max_to_send:
                        elapsed = current_time - self.start_time
                        rate = completed / elapsed if elapsed > 0 else 0
                        eta = (max_to_send - completed) / rate if rate > 0 else 0

                        with self.stats_lock:
                            success = self.total_success
                            failed = self.total_failed

                        print(
                            f"Progress: {completed:,}/{max_to_send:,} "
                            f"({completed/max_to_send*100:.1f}%) | "
                            f"Success: {success:,} | "
                            f"Failed: {failed:,} | "
                            f"Rate: {rate:.1f}/s | "
                            f"ETA: {eta:.0f}s"
                        )
                        last_report_time = current_time

        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
            self.logger.warning("Test run interrupted by user")

        finally:
            self._print_summary()

    def _print_summary(self):
        """Print final summary statistics"""
        elapsed = time.time() - self.start_time

        print("\n" + "=" * 70)
        print("Test Summary")
        print("=" * 70)
        print(f"Total sent: {self.total_sent:,}")
        print(f"Successful: {self.total_success:,} ({self.total_success/self.total_sent*100:.1f}%)")
        print(f"Failed: {self.total_failed:,} ({self.total_failed/self.total_sent*100:.1f}%)")
        print(f"Total time: {elapsed:.1f}s ({elapsed/60:.1f} minutes)")
        print(f"Average rate: {self.total_sent/elapsed:.2f} transactions/second")
        print("=" * 70)

        self.logger.info(
            f"Test complete - Sent: {self.total_sent:,}, "
            f"Success: {self.total_success:,}, "
            f"Failed: {self.total_failed:,}, "
            f"Time: {elapsed:.1f}s"
        )


def main():
    """Main entry point"""
    # Load configuration
    config = configparser.ConfigParser()

    try:
        config.read('conf.ini')

        if not config.sections():
            print("ERROR: conf.ini not found or empty")
            print("Please ensure conf.ini exists in the current directory")
            sys.exit(1)

        # Create generator and sender
        generator = TransactionGenerator(config)
        sender = TransactionSender(config)

        # Run the test
        sender.run(generator)

    except Exception as e:
        print(f"FATAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

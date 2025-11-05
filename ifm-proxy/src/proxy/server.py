"""
High-performance proxy server for IFM Analyzer.
Receives transactions, forwards them to target app, and captures data for ML analysis.
Designed to handle 1000+ transactions per second with minimal latency.
"""
import logging
import asyncio
from typing import Dict, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import json
from collections import deque
import time
import uuid
import xml.etree.ElementTree as ET
import aiohttp
import ssl

from ..utils.config import Config

logger = logging.getLogger(__name__)


class TransactionProxy:
    """
    High-performance proxy for transaction data collection.
    Forwards requests with minimal latency while capturing data for analysis.
    """

    def __init__(self, config: Config, db_engines: Optional[Dict] = None):
        """
        Initialize the proxy server.
        
        Args:
            config: Configuration object
            db_engines: Optional dictionary of SQLAlchemy engines for database monitoring
        """
        self.config = config
        self.db_engines = db_engines or {}

        # Transaction queue for background processing
        self.transaction_queue = asyncio.Queue(maxsize=self.config.proxy.max_queue_size)

        # Captured transactions (limited size)
        self.captured_transactions = deque(maxlen=self.config.proxy.max_captured_transactions)

        # HTTP client session for forwarding (connection pooling)
        self.client_session: Optional[aiohttp.ClientSession] = None

        # Statistics
        self.stats = {
            'total_received': 0,
            'total_forwarded': 0,
            'total_failed': 0,
            'total_queued': 0,
            'avg_latency_ms': 0,
            'queue_size': 0,
            'start_time': datetime.now()
        }

        # Storage
        self.data_dir = Path(self.config.storage.data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Background tasks
        self.background_tasks = []
        self.running = False

        logger.info("TransactionProxy initialized")

    async def start(self):
        """Start the proxy server and background tasks"""
        logger.info("Starting TransactionProxy...")
        self.running = True

        # Create HTTP client session with connection pooling
        ssl_context = ssl.create_default_context()
        
        if not self.config.proxy.verify_ssl:
            # Disable SSL verification for testing/development
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            logger.warning("SSL verification is disabled - not recommended for production")

        connector = aiohttp.TCPConnector(
            limit=self.config.proxy.max_connections,
            limit_per_host=self.config.proxy.max_connections_per_host,
            ttl_dns_cache=300,
            keepalive_timeout=30,
            ssl=ssl_context
        )

        timeout = aiohttp.ClientTimeout(
            total=self.config.proxy.request_timeout,
            connect=self.config.target.connect_timeout
        )

        self.client_session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout
        )

        # Start background workers
        self.background_tasks = [
            asyncio.create_task(self._process_transaction_queue()),
            asyncio.create_task(self._save_data_periodically()),
            asyncio.create_task(self._update_statistics())
        ]
        
        # Add database monitoring if enabled
        if self.config.database.monitor_enabled and self.db_engines:
            self.background_tasks.append(
                asyncio.create_task(self._monitor_databases())
            )
            logger.info("Database monitoring enabled")

        logger.info("TransactionProxy started successfully")

    async def stop(self):
        """Stop the proxy server and cleanup"""
        logger.info("Stopping TransactionProxy...")
        self.running = False

        # Wait for queue to drain (max 10 seconds)
        try:
            await asyncio.wait_for(
                self.transaction_queue.join(),
                timeout=10.0
            )
        except asyncio.TimeoutError:
            logger.warning("Queue did not drain within timeout")

        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()

        # Wait for tasks to complete
        await asyncio.gather(*self.background_tasks, return_exceptions=True)

        # Close HTTP session
        if self.client_session:
            await self.client_session.close()

        # Final save
        await self._save_collected_data()

        logger.info("TransactionProxy stopped")

    async def handle_transaction(
        self,
        request_body: bytes,
        content_type: str,
        headers: Dict[str, str],
        forward_url: Optional[str] = None
    ) -> Tuple[int, bytes, Dict[str, str]]:
        """
        Handle incoming transaction with minimal latency.
        
        Args:
            request_body: Request body bytes
            content_type: Content type of the request
            headers: Request headers
            forward_url: Optional override for target URL
        
        Returns:
            Tuple of (status_code, response_body, response_headers)
        """
        start_time = time.time()
        transaction_id = str(uuid.uuid4())

        try:
            self.stats['total_received'] += 1

            # Use configured endpoint if not overridden
            if forward_url is None:
                forward_url = self.config.target.endpoint

            # Forward request to target application immediately
            async with self.client_session.post(
                forward_url,
                data=request_body,
                headers=self._prepare_forward_headers(headers, content_type)
            ) as response:
                response_body = await response.read()
                response_headers = dict(response.headers)
                status_code = response.status

            self.stats['total_forwarded'] += 1

            # Queue transaction data for background processing (non-blocking)
            if self.config.proxy.capture_enabled:
                transaction_data = {
                    'transaction_id': transaction_id,
                    'timestamp': datetime.now(),
                    'request_body': request_body,
                    'content_type': content_type,
                    'request_headers': headers,
                    'response_status': status_code,
                    'response_body': response_body,
                    'response_headers': response_headers,
                    'latency_ms': (time.time() - start_time) * 1000
                }

                # Non-blocking queue add
                try:
                    self.transaction_queue.put_nowait(transaction_data)
                    self.stats['total_queued'] += 1
                except asyncio.QueueFull:
                    logger.warning(f"Transaction queue full, dropping transaction {transaction_id}")

            # Update latency stats
            self._update_latency_stats((time.time() - start_time) * 1000)

            return status_code, response_body, response_headers

        except aiohttp.ClientError as e:
            logger.error(f"Error forwarding transaction {transaction_id}: {e}")
            self.stats['total_failed'] += 1
            raise

        except Exception as e:
            logger.error(f"Unexpected error handling transaction {transaction_id}: {e}")
            self.stats['total_failed'] += 1
            raise

    def _prepare_forward_headers(self, original_headers: Dict[str, str], content_type: str) -> Dict[str, str]:
        """Prepare headers for forwarding request"""
        forward_headers = {}

        # Headers to forward
        forward_list = [
            'content-type', 'authorization', 'accept', 'accept-encoding',
            'user-agent', 'x-request-id', 'x-correlation-id'
        ]

        for header_name in forward_list:
            if header_name in original_headers:
                forward_headers[header_name] = original_headers[header_name]

        # Ensure content-type is set
        if 'content-type' not in forward_headers:
            forward_headers['content-type'] = content_type

        # Add proxy identifier
        forward_headers['x-proxied-by'] = 'IFM-Proxy'

        return forward_headers

    async def _process_transaction_queue(self):
        """Background worker to process queued transactions"""
        logger.info("Starting transaction queue processor")

        while self.running:
            try:
                # Collect batch of transactions
                batch = []
                deadline = asyncio.get_event_loop().time() + self.config.proxy.batch_timeout_seconds

                while len(batch) < self.config.proxy.batch_size:
                    timeout = deadline - asyncio.get_event_loop().time()
                    if timeout <= 0:
                        break

                    try:
                        transaction = await asyncio.wait_for(
                            self.transaction_queue.get(),
                            timeout=timeout
                        )
                        batch.append(transaction)
                    except asyncio.TimeoutError:
                        break

                if batch:
                    # Process batch
                    await self._process_transaction_batch(batch)

                    # Mark tasks as done
                    for _ in batch:
                        self.transaction_queue.task_done()

            except Exception as e:
                logger.error(f"Error processing transaction queue: {e}", exc_info=True)
                await asyncio.sleep(1)

        logger.info("Transaction queue processor stopped")

    async def _process_transaction_batch(self, batch: list):
        """Process a batch of transactions"""
        logger.debug(f"Processing batch of {len(batch)} transactions")

        for transaction_data in batch:
            try:
                # Parse transaction payload
                request_body = transaction_data['request_body']
                content_type = transaction_data['content_type']

                if 'json' in content_type.lower():
                    payload = json.loads(request_body)
                    input_format = 'json'
                elif 'xml' in content_type.lower():
                    payload = self._parse_xml_simple(request_body.decode('utf-8'))
                    input_format = 'xml'
                else:
                    payload = {'raw': request_body.decode('utf-8', errors='ignore')}
                    input_format = 'unknown'

                # Create transaction record
                transaction_record = {
                    'transaction_id': transaction_data['transaction_id'],
                    'timestamp': transaction_data['timestamp'].isoformat(),
                    'input_format': input_format,
                    'input_payload': payload,
                    'response_status': transaction_data['response_status'],
                    'latency_ms': transaction_data['latency_ms'],
                    'output_records': {},  # Will be populated by DB monitoring
                    'matched': False
                }

                # Add to captured transactions
                self.captured_transactions.append(transaction_record)

            except Exception as e:
                logger.error(f"Error processing transaction {transaction_data.get('transaction_id')}: {e}")

    async def _monitor_databases(self):
        """Background worker to monitor database changes"""
        logger.info("Starting database monitor")

        # Track last check time for each database
        last_check_times = {name: datetime.now() for name in self.db_engines.keys()}

        while self.running:
            try:
                await asyncio.sleep(self.config.database.monitor_interval_seconds)

                # Detect database changes since last check
                changes = await self._detect_changes_simplified(last_check_times)

                if changes:
                    # Match changes to recent unmatched transactions
                    await self._match_changes_to_transactions(changes)

                # Update last check times
                for db_name in last_check_times.keys():
                    last_check_times[db_name] = datetime.now()

            except Exception as e:
                logger.error(f"Error monitoring databases: {e}", exc_info=True)
                await asyncio.sleep(5)

        logger.info("Database monitor stopped")

    async def _detect_changes_simplified(self, last_check_times: dict) -> dict:
        """
        Simplified change detection using timestamp-based queries.
        
        Note: In production, consider using database triggers, CDC, or transaction logs
        for better performance and accuracy.
        """
        all_changes = {}

        try:
            for db_name, engine in self.db_engines.items():
                if db_name not in last_check_times:
                    continue

                last_check = last_check_times[db_name]
                
                # This is a placeholder - actual implementation would query tables
                # For now, we'll skip the actual querying since we don't have schema info
                # This will be integrated with the db-discovery service later
                
                logger.debug(f"Checking database {db_name} for changes since {last_check}")

            return all_changes

        except Exception as e:
            logger.error(f"Error detecting database changes: {e}")
            return {}

    async def _match_changes_to_transactions(self, changes: dict):
        """Match database changes to recent transactions"""
        cutoff_time = datetime.now().timestamp() - self.config.database.transaction_match_window_seconds

        unmatched = [
            t for t in self.captured_transactions
            if not t['matched'] and
            datetime.fromisoformat(t['timestamp']).timestamp() >= cutoff_time
        ]

        if not unmatched:
            return

        logger.debug(f"Attempting to match {len(unmatched)} unmatched transactions")
        
        # Matching logic here - simplified for now
        # Will be enhanced when integrated with db-discovery service

    async def _save_data_periodically(self):
        """Periodically save collected data to disk"""
        logger.info("Starting periodic data saver")

        while self.running:
            try:
                await asyncio.sleep(self.config.proxy.save_interval_seconds)
                await self._save_collected_data()
            except Exception as e:
                logger.error(f"Error saving data: {e}")

        logger.info("Periodic data saver stopped")

    async def _save_collected_data(self):
        """Save collected transactions to disk"""
        if not self.captured_transactions:
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.config.storage.filename_pattern.replace('{timestamp}', timestamp)
        output_file = self.data_dir / filename

        # Convert deque to list and save
        data = list(self.captured_transactions)

        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)

        logger.info(f"Saved {len(data)} transactions to {output_file}")

    async def _update_statistics(self):
        """Update statistics periodically"""
        while self.running:
            try:
                await asyncio.sleep(1)
                self.stats['queue_size'] = self.transaction_queue.qsize()
            except Exception as e:
                logger.error(f"Error updating statistics: {e}")

    def _update_latency_stats(self, latency_ms: float):
        """Update average latency statistics"""
        current_avg = self.stats['avg_latency_ms']
        total = self.stats['total_forwarded']

        if total == 1:
            self.stats['avg_latency_ms'] = latency_ms
        else:
            self.stats['avg_latency_ms'] = (current_avg * (total - 1) + latency_ms) / total

    def _parse_xml_simple(self, xml_string: str) -> dict:
        """Simple XML parsing"""
        try:
            root = ET.fromstring(xml_string)
            return self._xml_element_to_dict(root)
        except Exception as e:
            logger.error(f"Error parsing XML: {e}")
            return {'raw_xml': xml_string}

    def _xml_element_to_dict(self, element: ET.Element) -> dict:
        """Convert XML element to dictionary"""
        result = {}

        if element.attrib:
            result['@attributes'] = element.attrib

        if element.text and element.text.strip():
            if len(element) == 0:
                return element.text.strip()
            else:
                result['#text'] = element.text.strip()

        children = {}
        for child in element:
            child_data = self._xml_element_to_dict(child)

            if child.tag in children:
                if not isinstance(children[child.tag], list):
                    children[child.tag] = [children[child.tag]]
                children[child.tag].append(child_data)
            else:
                children[child.tag] = child_data

        result.update(children)
        return result if result else None

    def get_statistics(self) -> dict:
        """Get current proxy statistics"""
        uptime = (datetime.now() - self.stats['start_time']).total_seconds()

        return {
            **self.stats,
            'uptime_seconds': uptime,
            'transactions_per_second': self.stats['total_received'] / uptime if uptime > 0 else 0,
            'success_rate': (self.stats['total_forwarded'] / self.stats['total_received'] * 100) if self.stats['total_received'] > 0 else 0,
            'captured_count': len(self.captured_transactions)
        }

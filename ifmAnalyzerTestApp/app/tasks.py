"""
Celery tasks for asynchronous transaction processing
"""
from celery import Celery
import yaml
from pathlib import Path
from typing import Dict, Any

from app.logger import setup_logger
from app.database import db_manager
from app.models import (
    Transaction, Transaction2, TransactionMetadata, Profile,
    Party, Account, OppositeAccount, Branch, Session,
    AuthenticationData, MonitoredAccountData, ThirdPartyProvider
)
from app.processors.field_processor import FieldProcessor
from app.processors.metadata_generator import MetadataGenerator

logger = setup_logger(__name__)

# Load Celery configuration
config_path = Path(__file__).parent.parent / "config" / "config.yaml"
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

celery_config = config['celery']

# Initialize Celery
celery_app = Celery('ifm_analyzer')
celery_app.conf.update(
    broker_url=celery_config['broker_url'],
    result_backend=celery_config['result_backend'],
    task_serializer=celery_config['task_serializer'],
    result_serializer=celery_config['result_serializer'],
    accept_content=celery_config['accept_content'],
    timezone=celery_config['timezone'],
    task_track_started=True,
    task_time_limit=300,  # 5 minutes
    task_soft_time_limit=240,  # 4 minutes
)

logger.info("Celery app initialized")


@celery_app.task(name='process_transaction', bind=True)
def process_transaction(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Asynchronous task to process transaction data.

    This task:
    1. Processes all transaction fields
    2. Generates AI training metadata
    3. Writes to database tables (with rollback-all on error)
    4. Returns processing result

    Args:
        transaction_data: Raw transaction JSON payload

    Returns:
        Dictionary with processing result and status
    """
    task_id = self.request.id
    logger.info(f"Task {task_id} started - Processing transaction")
    logger.debug(f"Task {task_id} - Raw transaction data: {transaction_data}")

    try:
        # Step 1: Process all transaction fields
        logger.debug(f"Task {task_id} - Step 1: Processing fields")
        field_processor = FieldProcessor()
        processed_fields = field_processor.process_all_fields(transaction_data)
        logger.debug(f"Task {task_id} - Fields processed successfully")
        logger.debug(f"processed_fields : {processed_fields}")

        # Step 2: Use database transaction context for rollback-all semantics
        logger.debug(f"Task {task_id} - Step 2: Starting database transaction")

        with db_manager.transaction() as session:
            logger.debug(f"Task {task_id} - Database transaction opened")

            # Step 3: Create Transaction record
            logger.debug(f"Task {task_id} - Step 3: Creating Transaction record")
            transaction = Transaction(**processed_fields['table1'])
            session.add(transaction)
            session.flush()  # Get transaction ID without committing
            logger.debug(f"Task {task_id} - Transaction record created with ID: {transaction.id}")

            # Step 4: Create Transaction2 record
            logger.debug(f"Task {task_id} - Step 4: Creating Transaction2 record")
            transaction_2 = Transaction2(
                transaction_id=transaction.id,
                **processed_fields['table2']
            )
            session.add(transaction_2)
            logger.debug(f"Task {task_id} - Transaction2 record created")

            # Step 5: Create Party record
            logger.debug(f"Task {task_id} - Step 5: Creating Party record")
            party = Party(
                transaction_id=transaction.id,
                **processed_fields['party']
            )
            session.add(party)
            logger.debug(f"Task {task_id} - Party record created")

            # Step 6: Create Account record
            logger.debug(f"Task {task_id} - Step 6: Creating Account record")
            account = Account(
                transaction_id=transaction.id,
                **processed_fields['account']
            )
            session.add(account)
            logger.debug(f"Task {task_id} - Account record created")

            # Step 7: Create OppositeAccount record
            logger.debug(f"Task {task_id} - Step 7: Creating OppositeAccount record")
            opposite_account = OppositeAccount(
                transaction_id=transaction.id,
                **processed_fields['opposite_account']
            )
            session.add(opposite_account)
            logger.debug(f"Task {task_id} - OppositeAccount record created")

            # Step 8: Create Branch record
            logger.debug(f"Task {task_id} - Step 8: Creating Branch record")
            branch = Branch(
                transaction_id=transaction.id,
                **processed_fields['branch']
            )
            session.add(branch)
            logger.debug(f"Task {task_id} - Branch record created")

            # Step 9: Create Session record
            logger.debug(f"Task {task_id} - Step 9: Creating Session record")
            session_record = Session(
                transaction_id=transaction.id,
                **processed_fields['session']
            )
            session.add(session_record)
            logger.debug(f"Task {task_id} - Session record created")

            # Step 10: Create AuthenticationData record
            logger.debug(f"Task {task_id} - Step 10: Creating AuthenticationData record")
            authentication_data = AuthenticationData(
                transaction_id=transaction.id,
                **processed_fields['authentication']
            )
            session.add(authentication_data)
            logger.debug(f"Task {task_id} - AuthenticationData record created")

            # Step 11: Create MonitoredAccountData record
            logger.debug(f"Task {task_id} - Step 11: Creating MonitoredAccountData record")
            monitored_account_data = MonitoredAccountData(
                transaction_id=transaction.id,
                **processed_fields['monitored_account']
            )
            session.add(monitored_account_data)
            logger.debug(f"Task {task_id} - MonitoredAccountData record created")

            # Step 12: Create ThirdPartyProvider record
            logger.debug(f"Task {task_id} - Step 12: Creating ThirdPartyProvider record")
            third_party_provider = ThirdPartyProvider(
                transaction_id=transaction.id,
                **processed_fields['third_party_provider']
            )
            session.add(third_party_provider)
            logger.debug(f"Task {task_id} - ThirdPartyProvider record created")

            # Step 13: Generate metadata
            logger.debug(f"Task {task_id} - Step 13: Generating metadata")
            metadata_generator = MetadataGenerator(session)
            metadata = metadata_generator.generate_all_metadata(transaction_data, processed_fields)
            logger.debug(f"Task {task_id} - Metadata generated: {metadata}")

            # Step 14: Create TransactionMetadata record
            logger.debug(f"Task {task_id} - Step 14: Creating TransactionMetadata record")
            transaction_metadata = TransactionMetadata(
                transaction_id=transaction.id,
                **metadata
            )
            session.add(transaction_metadata)
            logger.debug(f"Task {task_id} - TransactionMetadata record created")

            # Step 15: Generate profiles
            logger.debug(f"Task {task_id} - Step 15: Generating profiles")
            profiles = metadata_generator.generate_all_profiles(transaction_data, processed_fields, metadata)
            logger.debug(f"Task {task_id} - Generated {len(profiles)} profiles")

            # Step 16: Create Profile records
            for idx, profile_data in enumerate(profiles):
                logger.debug(f"Task {task_id} - Step 16.{idx+1}: Creating Profile record ({profile_data['profile_type']}/{profile_data['entity_type']})")
                profile = Profile(**profile_data)
                session.add(profile)
            logger.debug(f"Task {task_id} - All {len(profiles)} Profile records created")

            # Transaction context manager will auto-commit here if no errors
            logger.debug(f"Task {task_id} - All records added, committing transaction")

            # Capture IDs before exiting the context
            transaction_id = transaction.id
            transaction_key = processed_fields['table1'].get('transaction_key')

        # Success!
        result = {
            'status': 'success',
            'task_id': task_id,
            'transaction_id': transaction_id,
            'transaction_key': transaction_key,
            'message': 'Transaction processed successfully with all snapshot tables and profiles',
            'metadata_generated': metadata,
            'profiles_generated': len(profiles),
            'tables_populated': [
                'transactions', 'transactions_2', 'parties', 'accounts', 'opposite_accounts',
                'branches', 'sessions', 'authentication_data', 'monitored_account_data',
                'third_party_providers', 'transaction_metadata', 'profiles'
            ]
        }

        logger.info(f"Task {task_id} completed successfully - Transaction ID: {transaction_id}")
        logger.debug(f"Task {task_id} - Result: {result}")

        return result

    except Exception as e:
        # Error occurred - transaction will be automatically rolled back
        error_message = f"Error processing transaction: {str(e)}"
        logger.error(f"Task {task_id} failed: {error_message}", exc_info=True)

        result = {
            'status': 'error',
            'task_id': task_id,
            'message': error_message,
            'error_type': type(e).__name__
        }

        logger.debug(f"Task {task_id} - Error result: {result}")

        return result


@celery_app.task(name='health_check')
def health_check() -> Dict[str, Any]:
    """
    Health check task to verify Celery worker and database connectivity.

    Returns:
        Health status dictionary
    """
    logger.debug("Health check task started")

    try:
        db_healthy = db_manager.health_check()

        result = {
            'status': 'healthy' if db_healthy else 'unhealthy',
            'database': 'connected' if db_healthy else 'disconnected',
            'celery': 'running'
        }

        logger.info(f"Health check result: {result}")
        return result

    except Exception as e:
        logger.error(f"Health check failed: {e}", exc_info=True)
        return {
            'status': 'unhealthy',
            'error': str(e)
        }

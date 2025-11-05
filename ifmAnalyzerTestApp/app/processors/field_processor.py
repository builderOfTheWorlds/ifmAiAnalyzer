"""
Field processor class - contains individual processing functions for each transaction field
Designed for easy extensibility - add new process_<field_name> methods as needed
Updated to handle all fields from reducedSample.json
"""
import random
from typing import Any, Dict, Optional
from app.logger import setup_logger

logger = setup_logger(__name__)


class FieldProcessor:
    """
    Processes individual transaction fields with dedicated methods for each field.
    Each field gets its own processing function for validation, transformation, and logging.
    """

    def __init__(self):
        logger.debug("FieldProcessor initialized")

    # ============================================================================
    # TRANSACTION CORE FIELDS (transactions table)
    # ============================================================================

    def process_transaction_key(self, value: Any) -> Optional[str]:
        """Process and validate transactionKey field"""
        logger.debug(f"Processing transaction_key: {value}")
        if value is None:
            return None
        randomNum = random.randint(0, 100000)
        result = f"{str(value).strip()}_{randomNum}"
        logger.debug(f"transaction_key processed: {result}")
        return result

    def process_transaction_type(self, value: Any) -> Optional[str]:
        """Process and validate transactionType field"""
        logger.debug(f"Processing transaction_type: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"transaction_type processed: {result}")
        return result

    def process_interbank_settlement_date(self, value: Any) -> Optional[str]:
        """Process and validate interbankSettlementDate field"""
        logger.debug(f"Processing interbank_settlement_date: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"interbank_settlement_date processed: {result}")
        return result

    def process_party_key(self, value: Any) -> Optional[str]:
        """Process and validate partyKey field"""
        logger.debug(f"Processing party_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"party_key processed: {result}")
        return result

    def process_user_id(self, value: Any) -> Optional[str]:
        """Process and validate userId field"""
        logger.debug(f"Processing user_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"user_id processed: {result}")
        return result

    def process_executing_user_id(self, value: Any) -> Optional[str]:
        """Process and validate executingUserId field"""
        logger.debug(f"Processing executing_user_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"executing_user_id processed: {result}")
        return result

    def process_channel(self, value: Any) -> Optional[str]:
        """Process and validate channel field"""
        logger.debug(f"Processing channel: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"channel processed: {result}")
        return result

    def process_transaction_local_datetime(self, value: Any) -> Optional[str]:
        """Process and validate transactionLocalDateTime field"""
        logger.debug(f"Processing transaction_local_datetime: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"transaction_local_datetime processed: {result}")
        return result

    def process_transaction_normalized_datetime(self, value: Any) -> Optional[str]:
        """Process and validate transactionNormalizedDateTime field"""
        logger.debug(f"Processing transaction_normalized_datetime: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"transaction_normalized_datetime processed: {result}")
        return result

    def process_session_key(self, value: Any) -> Optional[str]:
        """Process and validate sessionKey field"""
        logger.debug(f"Processing session_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"session_key processed: {result}")
        return result

    def process_employee_key(self, value: Any) -> Optional[str]:
        """Process and validate employeeKey field"""
        logger.debug(f"Processing employee_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"employee_key processed: {result}")
        return result

    def process_account_key(self, value: Any) -> Optional[str]:
        """Process and validate accountKey field"""
        logger.debug(f"Processing account_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"account_key processed: {result}")
        return result

    def process_branch_key(self, value: Any) -> Optional[str]:
        """Process and validate branchKey field"""
        logger.debug(f"Processing branch_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"branch_key processed: {result}")
        return result

    # Amount fields
    def process_original_amount(self, value: Any) -> Optional[float]:
        """Process and validate originalAmount field"""
        logger.debug(f"Processing original_amount: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"original_amount processed: {result}")
        return result

    def process_original_currency_cd(self, value: Any) -> Optional[str]:
        """Process and validate originalCurrencyCd field"""
        logger.debug(f"Processing original_currency_cd: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"original_currency_cd processed: {result}")
        return result

    def process_normalized_original_amount(self, value: Any) -> Optional[float]:
        """Process and validate normalizedOriginalAmount field"""
        logger.debug(f"Processing normalized_original_amount: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"normalized_original_amount processed: {result}")
        return result

    def process_account_amount(self, value: Any) -> Optional[float]:
        """Process and validate accountAmount field"""
        logger.debug(f"Processing account_amount: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"account_amount processed: {result}")
        return result

    def process_opp_account_amount(self, value: Any) -> Optional[float]:
        """Process and validate oppAccountAmount field"""
        logger.debug(f"Processing opp_account_amount: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"opp_account_amount processed: {result}")
        return result

    # ============================================================================
    # TRANSACTION_2 FIELDS (transactions_2 table)
    # ============================================================================

    def process_funds_direction_cd(self, value: Any) -> Optional[str]:
        """Process and validate fundsDirectionCd field"""
        logger.debug(f"Processing funds_direction_cd: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"funds_direction_cd processed: {result}")
        return result

    def process_instrument_number(self, value: Any) -> Optional[str]:
        """Process and validate instrumentNumber field"""
        logger.debug(f"Processing instrument_number: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"instrument_number processed: {result}")
        return result

    def process_instrument_type_cd(self, value: Any) -> Optional[str]:
        """Process and validate instrumentTypeCd field"""
        logger.debug(f"Processing instrument_type_cd: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"instrument_type_cd processed: {result}")
        return result

    def process_instrument_date(self, value: Any) -> Optional[str]:
        """Process and validate instrumentDate field"""
        logger.debug(f"Processing instrument_date: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"instrument_date processed: {result}")
        return result

    def process_memo(self, value: Any) -> Optional[str]:
        """Process and validate memo field"""
        logger.debug(f"Processing memo: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"memo processed: {result}")
        return result

    def process_transaction_id_field(self, value: Any) -> Optional[str]:
        """Process and validate transactionId field (from JSON)"""
        logger.debug(f"Processing transaction_id_field: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"transaction_id_field processed: {result}")
        return result

    def process_opp_account_key(self, value: Any) -> Optional[str]:
        """Process and validate oppAccountKey field"""
        logger.debug(f"Processing opp_account_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"opp_account_key processed: {result}")
        return result

    def process_opp_party_key(self, value: Any) -> Optional[str]:
        """Process and validate oppPartyKey field"""
        logger.debug(f"Processing opp_party_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"opp_party_key processed: {result}")
        return result

    def process_payee_account_key(self, value: Any) -> Optional[str]:
        """Process and validate payeeAccountKey field"""
        logger.debug(f"Processing payee_account_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"payee_account_key processed: {result}")
        return result

    def process_payee_party_key(self, value: Any) -> Optional[str]:
        """Process and validate payeePartyKey field"""
        logger.debug(f"Processing payee_party_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"payee_party_key processed: {result}")
        return result

    def process_is_trx_on_us(self, value: Any) -> Optional[bool]:
        """Process and validate isTrxOnUs field"""
        logger.debug(f"Processing is_trx_on_us: {value}")
        if value is None:
            return None
        if isinstance(value, bool):
            result = value
        else:
            result = str(value).lower() in ('true', '1', 'yes')
        logger.debug(f"is_trx_on_us processed: {result}")
        return result

    # ============================================================================
    # PARTY FIELDS (parties table)
    # ============================================================================

    def process_party_name(self, value: Any) -> Optional[str]:
        """Process and validate party name field"""
        logger.debug(f"Processing party_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"party_name processed: {result}")
        return result

    def process_party_last_name(self, value: Any) -> Optional[str]:
        """Process and validate party lastName field"""
        logger.debug(f"Processing party_last_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"party_last_name processed: {result}")
        return result

    def process_party_type(self, value: Any) -> Optional[str]:
        """Process and validate partyType field"""
        logger.debug(f"Processing party_type: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"party_type processed: {result}")
        return result

    def process_birth_incorp_date(self, value: Any) -> Optional[str]:
        """Process and validate birthIncorpDate field"""
        logger.debug(f"Processing birth_incorp_date: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"birth_incorp_date processed: {result}")
        return result

    def process_tax_id(self, value: Any) -> Optional[str]:
        """Process and validate taxId field"""
        logger.debug(f"Processing tax_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"tax_id processed: {result}")
        return result

    def process_is_our_employee(self, value: Any) -> Optional[bool]:
        """Process and validate isOurEmployee field"""
        logger.debug(f"Processing is_our_employee: {value}")
        if value is None:
            return None
        if isinstance(value, bool):
            result = value
        else:
            result = str(value).lower() in ('true', '1', 'yes')
        logger.debug(f"is_our_employee processed: {result}")
        return result

    # ============================================================================
    # ACCOUNT FIELDS (accounts table)
    # ============================================================================

    def process_account_name(self, value: Any) -> Optional[str]:
        """Process and validate accountName field"""
        logger.debug(f"Processing account_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"account_name processed: {result}")
        return result

    def process_account_type(self, value: Any) -> Optional[str]:
        """Process and validate accountType field"""
        logger.debug(f"Processing account_type: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"account_type processed: {result}")
        return result

    def process_account_status(self, value: Any) -> Optional[str]:
        """Process and validate account status field"""
        logger.debug(f"Processing account_status: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"account_status processed: {result}")
        return result

    def process_primary_party_key(self, value: Any) -> Optional[str]:
        """Process and validate primaryPartyKey field"""
        logger.debug(f"Processing primary_party_key: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"primary_party_key processed: {result}")
        return result

    def process_open_date(self, value: Any) -> Optional[str]:
        """Process and validate openDate field"""
        logger.debug(f"Processing open_date: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"open_date processed: {result}")
        return result

    def process_opening_channel_cd(self, value: Any) -> Optional[str]:
        """Process and validate openingChannelCd field"""
        logger.debug(f"Processing opening_channel_cd: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"opening_channel_cd processed: {result}")
        return result

    def process_overdraft_limit(self, value: Any) -> Optional[float]:
        """Process and validate overdraftLimit field"""
        logger.debug(f"Processing overdraft_limit: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"overdraft_limit processed: {result}")
        return result

    # ============================================================================
    # COMMON ADDRESS/CONTACT FIELDS (used across multiple tables)
    # ============================================================================

    def process_city(self, value: Any) -> Optional[str]:
        """Process and validate city field"""
        if value is None:
            return None
        return str(value).strip()

    def process_state(self, value: Any) -> Optional[str]:
        """Process and validate state field"""
        if value is None:
            return None
        return str(value).strip()

    def process_country_cd(self, value: Any) -> Optional[str]:
        """Process and validate countryCd field"""
        if value is None:
            return None
        return str(value).strip().upper()

    def process_zip_postcode(self, value: Any) -> Optional[str]:
        """Process and validate zipPostcode field"""
        if value is None:
            return None
        return str(value).strip()

    def process_email(self, value: Any) -> Optional[str]:
        """Process and validate email field"""
        if value is None:
            return None
        return str(value).strip().lower()

    def process_phone(self, value: Any) -> Optional[str]:
        """Process and validate phone field"""
        if value is None:
            return None
        return str(value).strip()

    def process_mobile_phone(self, value: Any) -> Optional[str]:
        """Process and validate mobilePhone field"""
        if value is None:
            return None
        return str(value).strip()

    # ============================================================================
    # BRANCH FIELDS (branches table)
    # ============================================================================

    def process_branch_name(self, value: Any) -> Optional[str]:
        """Process and validate branch name field"""
        logger.debug(f"Processing branch_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"branch_name processed: {result}")
        return result

    def process_routing_number(self, value: Any) -> Optional[str]:
        """Process and validate routingNumber field"""
        logger.debug(f"Processing routing_number: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"routing_number processed: {result}")
        return result

    # ============================================================================
    # SESSION FIELDS (sessions table)
    # ============================================================================

    def process_ip_address(self, value: Any) -> Optional[str]:
        """Process and validate ipAddress field"""
        logger.debug(f"Processing ip_address: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"ip_address processed: {result}")
        return result

    def process_login_name(self, value: Any) -> Optional[str]:
        """Process and validate loginName field"""
        logger.debug(f"Processing login_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"login_name processed: {result}")
        return result

    def process_start_datetime(self, value: Any) -> Optional[str]:
        """Process and validate startDateTime field"""
        logger.debug(f"Processing start_datetime: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"start_datetime processed: {result}")
        return result

    def process_second_factor_auth_ind(self, value: Any) -> Optional[bool]:
        """Process and validate secondFactorAuthInd field"""
        logger.debug(f"Processing second_factor_auth_ind: {value}")
        if value is None:
            return None
        if isinstance(value, bool):
            result = value
        else:
            result = str(value).lower() in ('true', '1', 'yes')
        logger.debug(f"second_factor_auth_ind processed: {result}")
        return result

    def process_online_device_id(self, value: Any) -> Optional[str]:
        """Process and validate onlineDeviceId field"""
        logger.debug(f"Processing online_device_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"online_device_id processed: {result}")
        return result

    def process_device_id_confidence(self, value: Any) -> Optional[float]:
        """Process and validate idConfidence field"""
        logger.debug(f"Processing device_id_confidence: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"device_id_confidence processed: {result}")
        return result

    def process_device_first_seen(self, value: Any) -> Optional[str]:
        """Process and validate firstSeen field"""
        logger.debug(f"Processing device_first_seen: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"device_first_seen processed: {result}")
        return result

    def process_device_last_event(self, value: Any) -> Optional[str]:
        """Process and validate lastEvent field"""
        logger.debug(f"Processing device_last_event: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"device_last_event processed: {result}")
        return result

    # ============================================================================
    # AUTHENTICATION FIELDS (authentication_data table)
    # ============================================================================

    def process_authentication_return_code(self, value: Any) -> Optional[str]:
        """Process and validate authenticationReturnCode field"""
        logger.debug(f"Processing authentication_return_code: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"authentication_return_code processed: {result}")
        return result

    def process_modality_score(self, value: Any) -> Optional[float]:
        """Process and validate modalityScore field"""
        logger.debug(f"Processing modality_score: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"modality_score processed: {result}")
        return result

    def process_fraudster_match_score(self, value: Any) -> Optional[float]:
        """Process and validate fraudsterMatchScore field"""
        logger.debug(f"Processing fraudster_match_score: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"fraudster_match_score processed: {result}")
        return result

    def process_fraudster_id(self, value: Any) -> Optional[int]:
        """Process and validate fraudsterID field"""
        logger.debug(f"Processing fraudster_id: {value}")
        if value is None:
            return None
        result = int(value)
        logger.debug(f"fraudster_id processed: {result}")
        return result

    def process_authentication_match_ind(self, value: Any) -> Optional[bool]:
        """Process and validate authenticationMatchInd field"""
        logger.debug(f"Processing authentication_match_ind: {value}")
        if value is None:
            return None
        if isinstance(value, bool):
            result = value
        else:
            result = str(value).lower() in ('true', '1', 'yes')
        logger.debug(f"authentication_match_ind processed: {result}")
        return result

    # ============================================================================
    # MONITORED ACCOUNT DATA FIELDS (monitored_account_data table)
    # ============================================================================

    def process_account_number(self, value: Any) -> Optional[str]:
        """Process and validate accountNumber field"""
        logger.debug(f"Processing account_number: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"account_number processed: {result}")
        return result

    def process_routing_type(self, value: Any) -> Optional[str]:
        """Process and validate routingType field"""
        logger.debug(f"Processing routing_type: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"routing_type processed: {result}")
        return result

    def process_current_balance(self, value: Any) -> Optional[float]:
        """Process and validate currentBalance field"""
        logger.debug(f"Processing current_balance: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"current_balance processed: {result}")
        return result

    def process_available_balance(self, value: Any) -> Optional[float]:
        """Process and validate availableBalance field"""
        logger.debug(f"Processing available_balance: {value}")
        if value is None:
            return None
        result = float(value)
        logger.debug(f"available_balance processed: {result}")
        return result

    def process_currency_cd(self, value: Any) -> Optional[str]:
        """Process and validate currencyCd field"""
        logger.debug(f"Processing currency_cd: {value}")
        if value is None:
            return None
        result = str(value).strip().upper()
        logger.debug(f"currency_cd processed: {result}")
        return result

    # ============================================================================
    # THIRD PARTY PROVIDER FIELDS (third_party_providers table)
    # ============================================================================

    def process_third_party_provider_id(self, value: Any) -> Optional[str]:
        """Process and validate thirdPartyProviderID field"""
        logger.debug(f"Processing third_party_provider_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"third_party_provider_id processed: {result}")
        return result

    def process_third_party_provider_name(self, value: Any) -> Optional[str]:
        """Process and validate thirdPartyProviderName field"""
        logger.debug(f"Processing third_party_provider_name: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"third_party_provider_name processed: {result}")
        return result

    def process_open_banking_api_id(self, value: Any) -> Optional[str]:
        """Process and validate openBankingAPIID field"""
        logger.debug(f"Processing open_banking_api_id: {value}")
        if value is None:
            return None
        result = str(value).strip()
        logger.debug(f"open_banking_api_id processed: {result}")
        return result

    # ============================================================================
    # ORCHESTRATION METHOD - Process all fields and distribute to tables
    # ============================================================================

    def process_all_fields(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process all fields from the transaction JSON payload.
        Returns a dictionary with processed values split into all database tables.

        Args:
            transaction_data: Raw transaction JSON

        Returns:
            Dictionary with keys for each table containing processed field data:
            - table1: transactions
            - table2: transactions_2
            - party: parties
            - account: accounts
            - opposite_account: opposite_accounts
            - branch: branches
            - session: sessions
            - authentication: authentication_data
            - monitored_account: monitored_account_data
            - third_party_provider: third_party_providers
        """
        logger.debug(f"Processing all fields from transaction data")
        logger.debug(f"Raw transaction data: {transaction_data}")

        generic = transaction_data.get('generic', {})

        # Extract nested data structures
        base_trx_a = generic.get('baseTransactionA', {})
        base_trx_b = generic.get('baseTransactionB', {})
        base_trx_c = generic.get('baseTransactionC', {})
        amount = generic.get('amount', {})
        monetary_trx_b = generic.get('monetaryTransactionB', {})
        party_ref = generic.get('partyReference', {})
        account_ref = generic.get('accountReference', {})
        opp_account_ref = generic.get('oppositeAccountReference', {})
        branch_ref = generic.get('executingBranchReference', {})
        session = generic.get('onlineSession', {})
        device_identifiers = generic.get('onlineDeviceIdentifiers', {})
        authentication = generic.get('authentication', {})
        monitored_account = generic.get('trxMonitoredAccountData', {})
        third_party = generic.get('openBankingAndThirdPartyProviderData', {})

        # Process fields for TRANSACTIONS table (core fields - kept lean)
        table1_data = {
            # Core identifiers
            'transaction_key': self.process_transaction_key(base_trx_c.get('transactionKey')),
            'transaction_type': self.process_transaction_type(base_trx_c.get('transactionType')),
            'interbank_settlement_date': self.process_interbank_settlement_date(base_trx_c.get('interbankSettlementDate')),

            # Party and user
            'party_key': self.process_party_key(base_trx_a.get('partyKey')),
            'user_id': self.process_user_id(base_trx_a.get('userId')),
            'executing_user_id': self.process_executing_user_id(base_trx_a.get('executingUserId')),

            # Channel and timestamps
            'channel': self.process_channel(base_trx_a.get('channel')),
            'transaction_local_datetime': self.process_transaction_local_datetime(base_trx_a.get('transactionLocalDateTime')),
            'transaction_normalized_datetime': self.process_transaction_normalized_datetime(base_trx_a.get('transactionNormalizedDateTime')),

            # Session and employee
            'session_key': self.process_session_key(base_trx_a.get('sessionKey')),
            'employee_key': self.process_employee_key(base_trx_a.get('employeeKey')),

            # Account and branch
            'account_key': self.process_account_key(base_trx_b.get('accountKey')),
            'branch_key': self.process_branch_key(base_trx_a.get('branchKey')),

            # Amounts
            'original_amount': self.process_original_amount(amount.get('originalAmount')),
            'original_currency_cd': self.process_original_currency_cd(amount.get('originalCurrencyCd')),
            'normalized_original_amount': self.process_normalized_original_amount(amount.get('normalizedOriginalAmount')),
            'account_amount': self.process_account_amount(amount.get('accountAmount')),
            'opp_account_amount': self.process_opp_account_amount(amount.get('oppAccountAmount')),
        }

        # Process fields for TRANSACTIONS_2 table
        table2_data = {
            'funds_direction_cd': self.process_funds_direction_cd(monetary_trx_b.get('fundsDirectionCd')),
            'instrument_number': self.process_instrument_number(monetary_trx_b.get('instrumentNumber')),
            'instrument_type_cd': self.process_instrument_type_cd(monetary_trx_b.get('instrumentTypeCd')),
            'instrument_date': self.process_instrument_date(monetary_trx_b.get('instrumentDate')),
            'memo': self.process_memo(monetary_trx_b.get('memo')),
            'transaction_id_field': self.process_transaction_id_field(monetary_trx_b.get('transactionId')),
            'opp_account_key': self.process_opp_account_key(monetary_trx_b.get('oppAccountKey')),
            'opp_party_key': self.process_opp_party_key(monetary_trx_b.get('oppPartyKey')),
            'payee_account_key': self.process_payee_account_key(monetary_trx_b.get('payeeAccountKey')),
            'payee_party_key': self.process_payee_party_key(monetary_trx_b.get('payeePartyKey')),
            'is_trx_on_us': self.process_is_trx_on_us(monetary_trx_b.get('isTrxOnUs')),
            'raw_json': str(transaction_data),  # Store raw JSON for reference
        }

        # Process fields for PARTIES table
        party_data = {
            'party_key': self.process_party_key(party_ref.get('partyKey')),  # May differ from transaction party_key
            'name': self.process_party_name(party_ref.get('name')),
            'last_name': self.process_party_last_name(party_ref.get('lastName')),
            'party_type': self.process_party_type(party_ref.get('partyType')),
            'birth_incorp_date': self.process_birth_incorp_date(party_ref.get('birthIncorpDate')),
            'tax_id': self.process_tax_id(party_ref.get('taxId')),
            'is_our_employee': self.process_is_our_employee(party_ref.get('isOurEmployee')),
            # Address
            'city': self.process_city(party_ref.get('addressData', {}).get('city')),
            'state': self.process_state(party_ref.get('addressData', {}).get('state')),
            'country_cd': self.process_country_cd(party_ref.get('addressData', {}).get('countryCd')),
            'zip_postcode': self.process_zip_postcode(party_ref.get('addressData', {}).get('zipPostcode')),
            # Contact
            'email': self.process_email(party_ref.get('contactReference', {}).get('email')),
            'phone': self.process_phone(party_ref.get('contactReference', {}).get('phone')),
            'mobile_phone': self.process_mobile_phone(party_ref.get('contactReference', {}).get('mobilePhone')),
        }

        # Process fields for ACCOUNTS table
        account_data = {
            'account_key': self.process_account_key(account_ref.get('accountKey')),
            'account_name': self.process_account_name(account_ref.get('accountName')),
            'account_type': self.process_account_type(account_ref.get('accountType')),
            'status': self.process_account_status(account_ref.get('status')),
            'primary_party_key': self.process_primary_party_key(account_ref.get('primaryPartyKey')),
            'open_date': self.process_open_date(account_ref.get('openDate')),
            'opening_channel_cd': self.process_opening_channel_cd(account_ref.get('openingChannelCd')),
            'overdraft_limit': self.process_overdraft_limit(account_ref.get('overdraftLimit')),
            # Address
            'city': self.process_city(account_ref.get('addressData', {}).get('city')),
            'state': self.process_state(account_ref.get('addressData', {}).get('state')),
            'country_cd': self.process_country_cd(account_ref.get('addressData', {}).get('countryCd')),
            'zip_postcode': self.process_zip_postcode(account_ref.get('addressData', {}).get('zipPostcode')),
            # Contact
            'email': self.process_email(account_ref.get('contactReference', {}).get('email')),
            'phone': self.process_phone(account_ref.get('contactReference', {}).get('phone')),
        }

        # Process fields for OPPOSITE_ACCOUNTS table
        opposite_account_data = {
            'account_key': self.process_account_key(opp_account_ref.get('accountKey')),
            'account_name': self.process_account_name(opp_account_ref.get('accountName')),
            'account_type': self.process_account_type(opp_account_ref.get('accountType')),
            'status': self.process_account_status(opp_account_ref.get('status')),
            'primary_party_key': self.process_primary_party_key(opp_account_ref.get('primaryPartyKey')),
            # Address
            'city': self.process_city(opp_account_ref.get('addressData', {}).get('city')),
            'state': self.process_state(opp_account_ref.get('addressData', {}).get('state')),
            'country_cd': self.process_country_cd(opp_account_ref.get('addressData', {}).get('countryCd')),
            'zip_postcode': self.process_zip_postcode(opp_account_ref.get('addressData', {}).get('zipPostcode')),
            # Contact
            'email': self.process_email(opp_account_ref.get('contactReference', {}).get('email')),
        }

        # Process fields for BRANCHES table
        branch_data = {
            'branch_key': self.process_branch_key(base_trx_a.get('branchKey')),  # Same as in table1
            'name': self.process_branch_name(branch_ref.get('name')),
            'routing_number': self.process_routing_number(branch_ref.get('routingNumber')),
            # Address
            'city': self.process_city(branch_ref.get('addressData', {}).get('city')),
            'state': self.process_state(branch_ref.get('addressData', {}).get('state')),
            'country_cd': self.process_country_cd(branch_ref.get('addressData', {}).get('countryCd')),
            'zip_postcode': self.process_zip_postcode(branch_ref.get('addressData', {}).get('zipPostcode')),
        }

        # Process fields for SESSIONS table
        session_data = {
            'session_key': self.process_session_key(base_trx_a.get('sessionKey')),  # Same as in table1
            'ip_address': self.process_ip_address(session.get('ipAddress')),
            'login_name': self.process_login_name(session.get('loginName')),
            'start_datetime': self.process_start_datetime(session.get('startDateTime')),
            'second_factor_auth_ind': self.process_second_factor_auth_ind(session.get('secondFactorAuthInd')),
            # Device data
            'online_device_id': self.process_online_device_id(device_identifiers.get('onlineDeviceId')),
            'device_id_confidence': self.process_device_id_confidence(device_identifiers.get('idConfidence')),
            'device_first_seen': self.process_device_first_seen(device_identifiers.get('firstSeen')),
            'device_last_event': self.process_device_last_event(device_identifiers.get('lastEvent')),
        }

        # Process fields for AUTHENTICATION_DATA table
        authentication_data = {
            'authentication_return_code': self.process_authentication_return_code(authentication.get('authenticationReturnCode')),
            'modality_score': self.process_modality_score(authentication.get('modalityScore')),
            'fraudster_match_score': self.process_fraudster_match_score(authentication.get('fraudsterMatchScore')),
            'fraudster_id': self.process_fraudster_id(authentication.get('fraudsterID')),
            'authentication_match_ind': self.process_authentication_match_ind(authentication.get('authenticationMatchInd')),
        }

        # Process fields for MONITORED_ACCOUNT_DATA table
        monitored_account_data = {
            'account_number': self.process_account_number(monitored_account.get('accountNumber')),
            'routing_number': self.process_routing_number(monitored_account.get('routingNumber')),
            'routing_type': self.process_routing_type(monitored_account.get('routingType')),
            'current_balance': self.process_current_balance(monitored_account.get('currentBalance')),
            'available_balance': self.process_available_balance(monitored_account.get('availableBalance')),
            'currency_cd': self.process_currency_cd(monitored_account.get('currencyCd')),
        }

        # Process fields for THIRD_PARTY_PROVIDERS table
        third_party_provider_data = {
            'third_party_provider_id': self.process_third_party_provider_id(third_party.get('thirdPartyProviderID')),
            'third_party_provider_name': self.process_third_party_provider_name(third_party.get('thirdPartyProviderName')),
            'open_banking_api_id': self.process_open_banking_api_id(third_party.get('openBankingAPIID')),
        }

        logger.debug(f"Table1 (transactions) data processed: {table1_data}")
        logger.debug(f"Table2 (transactions_2) data processed: {table2_data}")
        logger.debug(f"Party data processed: {party_data}")
        logger.debug(f"Account data processed: {account_data}")
        logger.debug(f"Opposite account data processed: {opposite_account_data}")
        logger.debug(f"Branch data processed: {branch_data}")
        logger.debug(f"Session data processed: {session_data}")
        logger.debug(f"Authentication data processed: {authentication_data}")
        logger.debug(f"Monitored account data processed: {monitored_account_data}")
        logger.debug(f"Third party provider data processed: {third_party_provider_data}")

        return {
            'table1': table1_data,
            'table2': table2_data,
            'party': party_data,
            'account': account_data,
            'opposite_account': opposite_account_data,
            'branch': branch_data,
            'session': session_data,
            'authentication': authentication_data,
            'monitored_account': monitored_account_data,
            'third_party_provider': third_party_provider_data,
        }

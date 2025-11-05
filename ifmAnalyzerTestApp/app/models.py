"""
Database models for transaction data and metadata storage
"""
from sqlalchemy import Column, String, Boolean, Float, Integer, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()


class Transaction(Base):
    """
    Main transaction table - mirrors the original application's first table
    Contains core transaction fields (kept lean per Option A)
    """
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # BaseTransactionC fields - Core identifiers
    transaction_key = Column(String(255), nullable=True, unique=True, index=True)
    transaction_type = Column(String(50), nullable=True, index=True)
    interbank_settlement_date = Column(String(255), nullable=True)

    # BaseTransactionA fields - Core transaction data
    party_key = Column(String(255), nullable=True, index=True)
    user_id = Column(String(255), nullable=True, index=True)
    executing_user_id = Column(String(255), nullable=True)
    channel = Column(String(50), nullable=True, index=True)
    transaction_local_datetime = Column(String(255), nullable=True)
    transaction_normalized_datetime = Column(String(255), nullable=True, index=True)
    session_key = Column(String(255), nullable=True)
    employee_key = Column(String(255), nullable=True)

    # BaseTransactionB fields
    account_key = Column(String(255), nullable=True, index=True)

    # Branch reference
    branch_key = Column(String(255), nullable=True)

    # Amount fields - Critical for fraud detection
    original_amount = Column(Float, nullable=True)
    original_currency_cd = Column(String(10), nullable=True)
    normalized_original_amount = Column(Float, nullable=True, index=True)
    account_amount = Column(Float, nullable=True)
    opp_account_amount = Column(Float, nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    transaction_2 = relationship("Transaction2", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    metadata_records = relationship("TransactionMetadata", back_populates="transaction", cascade="all, delete-orphan")
    party = relationship("Party", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    account = relationship("Account", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    opposite_account = relationship("OppositeAccount", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    branch = relationship("Branch", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    session = relationship("Session", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    authentication = relationship("AuthenticationData", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    monitored_account = relationship("MonitoredAccountData", back_populates="transaction", uselist=False, cascade="all, delete-orphan")
    third_party_provider = relationship("ThirdPartyProvider", back_populates="transaction", uselist=False, cascade="all, delete-orphan")


class Transaction2(Base):
    """
    Extended transaction table - mirrors the '_2' table created when original table hit field limit
    Contains additional fields that didn't fit in the original table
    """
    __tablename__ = 'transactions_2'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # MonetaryTransactionB fields
    funds_direction_cd = Column(String(10), nullable=True)
    instrument_number = Column(String(255), nullable=True)
    instrument_type_cd = Column(String(50), nullable=True)
    instrument_date = Column(String(255), nullable=True)
    memo = Column(Text, nullable=True)
    transaction_id_field = Column(String(255), nullable=True, comment="transactionId from JSON")

    # Opposite party and payee references
    opp_account_key = Column(String(255), nullable=True)
    opp_party_key = Column(String(255), nullable=True)
    payee_account_key = Column(String(255), nullable=True)
    payee_party_key = Column(String(255), nullable=True)

    # Transaction flags
    is_trx_on_us = Column(Boolean, nullable=True)

    # Raw JSON storage for future extensibility
    raw_json = Column(Text, nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="transaction_2")


class TransactionMetadata(Base):
    """
    AI training metadata generated from transaction data
    Used for fraud detection and anomaly detection model training
    """
    __tablename__ = 'transaction_metadata'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, index=True)

    # Velocity metrics (temporal patterns)
    transaction_velocity_1h = Column(Integer, nullable=True, comment="Transaction count in last 1 hour for this user")
    transaction_velocity_24h = Column(Integer, nullable=True, comment="Transaction count in last 24 hours for this user")
    transaction_velocity_7d = Column(Integer, nullable=True, comment="Transaction count in last 7 days for this user")

    # Amount analysis
    amount_deviation_score = Column(Float, nullable=True, comment="Deviation from user's average transaction amount (z-score)")

    # Temporal anomaly detection
    time_anomaly_score = Column(Float, nullable=True, comment="Score for unusual transaction time (0-1, higher = more unusual)")

    # Risk scores
    geographic_risk_score = Column(Float, nullable=True, comment="Geographic risk score based on location patterns (0-1)")
    routing_number_risk_score = Column(Float, nullable=True, comment="Known bad routing number risk (0-1)")

    # Account characteristics
    account_age_days = Column(Integer, nullable=True, comment="Age of account at time of transaction")

    # Behavioral flags
    payee_first_time_flag = Column(Boolean, nullable=True, comment="True if this is first transaction to this payee")
    cross_channel_activity_count = Column(Integer, nullable=True, comment="Number of different channels used recently")
    sequential_pattern_score = Column(Float, nullable=True, comment="Score for sequential transaction patterns (0-1)")
    rounded_amount_flag = Column(Boolean, nullable=True, comment="True if amount is suspiciously rounded")

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="metadata_records")


# Snapshot tables - capture point-in-time state at transaction time

class Party(Base):
    """
    Party/Customer snapshot at transaction time (Option B: transaction-specific snapshots)
    Captures the state of the party at the moment of transaction for fraud detection
    """
    __tablename__ = 'parties'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Party identification
    party_key = Column(String(255), nullable=True)
    name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    party_type = Column(String(50), nullable=True, comment="INDIVIDUAL, BUSINESS, etc.")

    # Party details
    birth_incorp_date = Column(String(255), nullable=True)
    tax_id = Column(String(255), nullable=True)
    is_our_employee = Column(Boolean, nullable=True)

    # Address snapshot
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country_cd = Column(String(10), nullable=True)
    zip_postcode = Column(String(20), nullable=True)

    # Contact snapshot
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    mobile_phone = Column(String(50), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="party")


class Account(Base):
    """
    Primary account snapshot at transaction time
    """
    __tablename__ = 'accounts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Account identification
    account_key = Column(String(255), nullable=True)
    account_name = Column(String(255), nullable=True)
    account_type = Column(String(100), nullable=True)
    status = Column(String(50), nullable=True)

    # Account details
    primary_party_key = Column(String(255), nullable=True)
    open_date = Column(String(255), nullable=True)
    opening_channel_cd = Column(String(50), nullable=True)
    overdraft_limit = Column(Float, nullable=True)

    # Address snapshot
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country_cd = Column(String(10), nullable=True)
    zip_postcode = Column(String(20), nullable=True)

    # Contact snapshot
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="account")


class OppositeAccount(Base):
    """
    Counterparty/Opposite account snapshot at transaction time
    Critical for network analysis and fraud detection
    """
    __tablename__ = 'opposite_accounts'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Account identification
    account_key = Column(String(255), nullable=True)
    account_name = Column(String(255), nullable=True)
    account_type = Column(String(100), nullable=True)
    status = Column(String(50), nullable=True)

    # Account details
    primary_party_key = Column(String(255), nullable=True)

    # Address snapshot
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country_cd = Column(String(10), nullable=True)
    zip_postcode = Column(String(20), nullable=True)

    # Contact snapshot
    email = Column(String(255), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="opposite_account")


class Branch(Base):
    """
    Branch information snapshot at transaction time
    """
    __tablename__ = 'branches'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Branch identification
    branch_key = Column(String(255), nullable=True)
    name = Column(String(255), nullable=True)
    routing_number = Column(String(50), nullable=True)

    # Address snapshot
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country_cd = Column(String(10), nullable=True)
    zip_postcode = Column(String(20), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="branch")


class Session(Base):
    """
    Session and device data snapshot at transaction time
    Critical for device fingerprinting and session analysis
    """
    __tablename__ = 'sessions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Session data
    session_key = Column(String(255), nullable=True)
    ip_address = Column(String(50), nullable=True, index=True)
    login_name = Column(String(255), nullable=True)
    start_datetime = Column(String(255), nullable=True)
    second_factor_auth_ind = Column(Boolean, nullable=True)

    # Device data
    online_device_id = Column(String(255), nullable=True, index=True)
    device_id_confidence = Column(Float, nullable=True)
    device_first_seen = Column(String(255), nullable=True)
    device_last_event = Column(String(255), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="session")


class AuthenticationData(Base):
    """
    Authentication data snapshot at transaction time
    Used for authentication scoring and fraud detection
    """
    __tablename__ = 'authentication_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Authentication scores
    authentication_return_code = Column(String(50), nullable=True)
    modality_score = Column(Float, nullable=True)
    fraudster_match_score = Column(Float, nullable=True)
    fraudster_id = Column(Integer, nullable=True)
    authentication_match_ind = Column(Boolean, nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="authentication")


class MonitoredAccountData(Base):
    """
    Account balance snapshot at transaction time
    Captures account balances for velocity and pattern analysis
    """
    __tablename__ = 'monitored_account_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Account identification
    account_number = Column(String(255), nullable=True)
    routing_number = Column(String(50), nullable=True, index=True)
    routing_type = Column(String(50), nullable=True)

    # Balance snapshot
    current_balance = Column(Float, nullable=True)
    available_balance = Column(Float, nullable=True)
    currency_cd = Column(String(10), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="monitored_account")


class ThirdPartyProvider(Base):
    """
    Third party provider snapshot at transaction time
    For open banking and third-party integrations
    """
    __tablename__ = 'third_party_providers'

    id = Column(Integer, primary_key=True, autoincrement=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True, index=True)

    # Provider identification
    third_party_provider_id = Column(String(255), nullable=True)
    third_party_provider_name = Column(String(255), nullable=True)
    open_banking_api_id = Column(String(255), nullable=True)

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    transaction = relationship("Transaction", back_populates="third_party_provider")


# Additional tables for supporting AI training data

class RoutingNumberRisk(Base):
    """
    Routing number risk database for geographic and institution risk scoring
    """
    __tablename__ = 'routing_number_risk'

    id = Column(Integer, primary_key=True, autoincrement=True)
    routing_number = Column(String(50), nullable=False, unique=True, index=True)
    risk_score = Column(Float, nullable=False, default=0.5, comment="Risk score 0-1")
    institution_name = Column(String(255), nullable=True)
    flagged_count = Column(Integer, default=0, comment="Times flagged in fraud cases")

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class UserTransactionHistory(Base):
    """
    Aggregated user transaction history for velocity and pattern analysis
    """
    __tablename__ = 'user_transaction_history'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(255), nullable=False, index=True)
    party_key = Column(String(255), nullable=True, index=True)

    # Aggregated statistics
    total_transactions = Column(Integer, default=0)
    avg_transaction_amount = Column(Float, nullable=True)
    stddev_transaction_amount = Column(Float, nullable=True)
    channels_used = Column(String(255), nullable=True, comment="Comma-separated list of channels")
    unique_payees_count = Column(Integer, default=0)
    account_creation_date = Column(DateTime, nullable=True)

    # Last updated
    last_transaction_date = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class Profile(Base):
    """
    Multi-purpose profiling data table for simulating production application behavior.
    Stores data quality, behavioral, and statistical profiles for AI model training.

    Profile Types:
    - data_quality: Field completeness, null rates, value distributions
    - behavioral: User spending patterns, channel usage, time-of-day patterns
    - statistical: Min/max/avg/stddev for numeric fields, cardinality for categorical
    - anomaly: Outlier detection results, deviation scores
    """
    __tablename__ = 'profiles'

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Profile categorization
    profile_type = Column(String(50), nullable=False, index=True, comment="data_quality, behavioral, statistical, anomaly")
    entity_type = Column(String(50), nullable=False, index=True, comment="user, account, party, transaction_type, channel, etc.")
    entity_id = Column(String(255), nullable=False, index=True, comment="The specific entity being profiled")

    # Flexible JSON-based storage for profile data
    profile_data = Column(JSON, nullable=True, comment="JSON object containing profile metrics based on profile_type")

    # Analysis metadata
    analysis_period_start = Column(DateTime, nullable=True, comment="Start of analysis window")
    analysis_period_end = Column(DateTime, nullable=True, comment="End of analysis window")
    records_analyzed = Column(Integer, nullable=True, comment="Number of records used in profile")

    # Record metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Create composite index for efficient lookups
    # Example: Get all behavioral profiles for a specific user
    # SQLAlchemy will create this via: Index('idx_profile_lookup', 'profile_type', 'entity_type', 'entity_id')

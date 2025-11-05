-- ============================================================================
-- Schema Update V2 for ifmAnalyzerTestApp
-- Adds ~50 new fields across 11 tables for comprehensive financial transaction
-- analysis and fraud detection AI model training
-- ============================================================================

-- ============================================================================
-- PART 1: UPDATE EXISTING TABLES
-- ============================================================================

-- Update transactions table with new core fields
ALTER TABLE transactions DROP COLUMN IF EXISTS is_originated CASCADE;
ALTER TABLE transactions DROP COLUMN IF EXISTS payee_account_key CASCADE;
ALTER TABLE transactions DROP COLUMN IF EXISTS funds_direction_cd CASCADE;
ALTER TABLE transactions DROP COLUMN IF EXISTS transaction_normalized_amount CASCADE;

-- Add new transaction core fields
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS interbank_settlement_date VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS executing_user_id VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS transaction_local_datetime VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS session_key VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS employee_key VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS account_key VARCHAR(255);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS branch_key VARCHAR(255);

-- Add amount fields
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS original_amount FLOAT;
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS original_currency_cd VARCHAR(10);
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS normalized_original_amount FLOAT;
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS account_amount FLOAT;
ALTER TABLE transactions ADD COLUMN IF NOT EXISTS opp_account_amount FLOAT;

-- Add indexes for new transaction fields
CREATE INDEX IF NOT EXISTS idx_transactions_transaction_type ON transactions(transaction_type);
CREATE INDEX IF NOT EXISTS idx_transactions_channel ON transactions(channel);
CREATE INDEX IF NOT EXISTS idx_transactions_normalized_datetime ON transactions(transaction_normalized_datetime);
CREATE INDEX IF NOT EXISTS idx_transactions_account_key ON transactions(account_key);
CREATE INDEX IF NOT EXISTS idx_transactions_normalized_amount ON transactions(normalized_original_amount);

-- Update transactions_2 table
ALTER TABLE transactions_2 DROP COLUMN IF EXISTS payee_data_account_number CASCADE;
ALTER TABLE transactions_2 DROP COLUMN IF EXISTS party_type CASCADE;
ALTER TABLE transactions_2 DROP COLUMN IF NOT EXISTS routing_number CASCADE;
ALTER TABLE transactions_2 DROP COLUMN IF NOT EXISTS routing_type CASCADE;

-- Add new transactions_2 fields
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS funds_direction_cd VARCHAR(10);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS instrument_number VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS instrument_type_cd VARCHAR(50);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS instrument_date VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS memo TEXT;
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS transaction_id_field VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS opp_account_key VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS opp_party_key VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS payee_account_key VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS payee_party_key VARCHAR(255);
ALTER TABLE transactions_2 ADD COLUMN IF NOT EXISTS is_trx_on_us BOOLEAN;

COMMENT ON COLUMN transactions_2.transaction_id_field IS 'transactionId from JSON';

-- ============================================================================
-- PART 2: CREATE NEW SNAPSHOT TABLES
-- ============================================================================

-- Parties table - Party/Customer snapshot at transaction time
CREATE TABLE IF NOT EXISTS parties (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Party identification
    party_key VARCHAR(255),
    name VARCHAR(255),
    last_name VARCHAR(255),
    party_type VARCHAR(50),

    -- Party details
    birth_incorp_date VARCHAR(255),
    tax_id VARCHAR(255),
    is_our_employee BOOLEAN,

    -- Address snapshot
    city VARCHAR(100),
    state VARCHAR(100),
    country_cd VARCHAR(10),
    zip_postcode VARCHAR(20),

    -- Contact snapshot
    email VARCHAR(255),
    phone VARCHAR(50),
    mobile_phone VARCHAR(50),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_parties_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_parties_transaction_id ON parties(transaction_id);
COMMENT ON TABLE parties IS 'Party/Customer snapshot at transaction time for fraud detection';
COMMENT ON COLUMN parties.party_type IS 'INDIVIDUAL, BUSINESS, etc.';

-- Accounts table - Primary account snapshot
CREATE TABLE IF NOT EXISTS accounts (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Account identification
    account_key VARCHAR(255),
    account_name VARCHAR(255),
    account_type VARCHAR(100),
    status VARCHAR(50),

    -- Account details
    primary_party_key VARCHAR(255),
    open_date VARCHAR(255),
    opening_channel_cd VARCHAR(50),
    overdraft_limit FLOAT,

    -- Address snapshot
    city VARCHAR(100),
    state VARCHAR(100),
    country_cd VARCHAR(10),
    zip_postcode VARCHAR(20),

    -- Contact snapshot
    email VARCHAR(255),
    phone VARCHAR(50),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_accounts_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_accounts_transaction_id ON accounts(transaction_id);
COMMENT ON TABLE accounts IS 'Primary account snapshot at transaction time';

-- Opposite Accounts table - Counterparty account snapshot
CREATE TABLE IF NOT EXISTS opposite_accounts (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Account identification
    account_key VARCHAR(255),
    account_name VARCHAR(255),
    account_type VARCHAR(100),
    status VARCHAR(50),

    -- Account details
    primary_party_key VARCHAR(255),

    -- Address snapshot
    city VARCHAR(100),
    state VARCHAR(100),
    country_cd VARCHAR(10),
    zip_postcode VARCHAR(20),

    -- Contact snapshot
    email VARCHAR(255),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_opposite_accounts_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_opposite_accounts_transaction_id ON opposite_accounts(transaction_id);
COMMENT ON TABLE opposite_accounts IS 'Counterparty/Opposite account snapshot for network analysis';

-- Branches table - Branch information snapshot
CREATE TABLE IF NOT EXISTS branches (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Branch identification
    branch_key VARCHAR(255),
    name VARCHAR(255),
    routing_number VARCHAR(50),

    -- Address snapshot
    city VARCHAR(100),
    state VARCHAR(100),
    country_cd VARCHAR(10),
    zip_postcode VARCHAR(20),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_branches_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_branches_transaction_id ON branches(transaction_id);
COMMENT ON TABLE branches IS 'Branch information snapshot at transaction time';

-- Sessions table - Session and device data snapshot
CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Session data
    session_key VARCHAR(255),
    ip_address VARCHAR(50),
    login_name VARCHAR(255),
    start_datetime VARCHAR(255),
    second_factor_auth_ind BOOLEAN,

    -- Device data
    online_device_id VARCHAR(255),
    device_id_confidence FLOAT,
    device_first_seen VARCHAR(255),
    device_last_event VARCHAR(255),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_sessions_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_transaction_id ON sessions(transaction_id);
CREATE INDEX IF NOT EXISTS idx_sessions_ip_address ON sessions(ip_address);
CREATE INDEX IF NOT EXISTS idx_sessions_device_id ON sessions(online_device_id);
COMMENT ON TABLE sessions IS 'Session and device data for device fingerprinting and session analysis';

-- Authentication Data table - Authentication snapshot
CREATE TABLE IF NOT EXISTS authentication_data (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Authentication scores
    authentication_return_code VARCHAR(50),
    modality_score FLOAT,
    fraudster_match_score FLOAT,
    fraudster_id INTEGER,
    authentication_match_ind BOOLEAN,

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_authentication_data_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_authentication_data_transaction_id ON authentication_data(transaction_id);
COMMENT ON TABLE authentication_data IS 'Authentication data for authentication scoring and fraud detection';

-- Monitored Account Data table - Account balance snapshot
CREATE TABLE IF NOT EXISTS monitored_account_data (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Account identification
    account_number VARCHAR(255),
    routing_number VARCHAR(50),
    routing_type VARCHAR(50),

    -- Balance snapshot
    current_balance FLOAT,
    available_balance FLOAT,
    currency_cd VARCHAR(10),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_monitored_account_data_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_monitored_account_data_transaction_id ON monitored_account_data(transaction_id);
CREATE INDEX IF NOT EXISTS idx_monitored_account_data_routing_number ON monitored_account_data(routing_number);
COMMENT ON TABLE monitored_account_data IS 'Account balance snapshot for velocity and pattern analysis';

-- Third Party Providers table - Third party provider snapshot
CREATE TABLE IF NOT EXISTS third_party_providers (
    id SERIAL PRIMARY KEY,
    transaction_id INTEGER NOT NULL UNIQUE,

    -- Provider identification
    third_party_provider_id VARCHAR(255),
    third_party_provider_name VARCHAR(255),
    open_banking_api_id VARCHAR(255),

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,

    -- Foreign key
    CONSTRAINT fk_third_party_providers_transaction FOREIGN KEY (transaction_id)
        REFERENCES transactions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_third_party_providers_transaction_id ON third_party_providers(transaction_id);
COMMENT ON TABLE third_party_providers IS 'Third party provider data for open banking and integrations';

-- ============================================================================
-- PART 3: CREATE PROFILES TABLE
-- ============================================================================

-- Profiles table - Multi-purpose profiling data
CREATE TABLE IF NOT EXISTS profiles (
    id SERIAL PRIMARY KEY,

    -- Profile categorization
    profile_type VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(255) NOT NULL,

    -- Flexible JSON-based storage for profile data
    profile_data JSONB,

    -- Analysis metadata
    analysis_period_start TIMESTAMP,
    analysis_period_end TIMESTAMP,
    records_analyzed INTEGER,

    -- Record metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Create composite index for efficient profile lookups
CREATE INDEX IF NOT EXISTS idx_profiles_lookup ON profiles(profile_type, entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_profiles_type ON profiles(profile_type);
CREATE INDEX IF NOT EXISTS idx_profiles_entity ON profiles(entity_type, entity_id);

-- GIN index for JSONB profile_data for efficient JSON queries
CREATE INDEX IF NOT EXISTS idx_profiles_data_gin ON profiles USING GIN (profile_data);

COMMENT ON TABLE profiles IS 'Multi-purpose profiling data for AI model training and data quality monitoring';
COMMENT ON COLUMN profiles.profile_type IS 'data_quality, behavioral, statistical, anomaly';
COMMENT ON COLUMN profiles.entity_type IS 'user, account, party, transaction_type, channel, etc.';
COMMENT ON COLUMN profiles.entity_id IS 'The specific entity being profiled';
COMMENT ON COLUMN profiles.profile_data IS 'JSON object containing profile metrics based on profile_type';
COMMENT ON COLUMN profiles.records_analyzed IS 'Number of records used in profile calculation';

-- ============================================================================
-- PART 4: SUMMARY
-- ============================================================================

-- Display summary of changes
DO $$
BEGIN
    RAISE NOTICE '============================================================================';
    RAISE NOTICE 'Schema Update V2 Complete!';
    RAISE NOTICE '============================================================================';
    RAISE NOTICE 'Updated Tables:';
    RAISE NOTICE '  - transactions (added 11 new fields)';
    RAISE NOTICE '  - transactions_2 (replaced 4 fields with 11 new fields)';
    RAISE NOTICE '';
    RAISE NOTICE 'New Snapshot Tables:';
    RAISE NOTICE '  - parties (13 fields)';
    RAISE NOTICE '  - accounts (14 fields)';
    RAISE NOTICE '  - opposite_accounts (10 fields)';
    RAISE NOTICE '  - branches (7 fields)';
    RAISE NOTICE '  - sessions (10 fields)';
    RAISE NOTICE '  - authentication_data (6 fields)';
    RAISE NOTICE '  - monitored_account_data (7 fields)';
    RAISE NOTICE '  - third_party_providers (4 fields)';
    RAISE NOTICE '';
    RAISE NOTICE 'New Profiling Table:';
    RAISE NOTICE '  - profiles (8 fields + JSONB data)';
    RAISE NOTICE '';
    RAISE NOTICE 'Total Fields Added: ~50 across all tables';
    RAISE NOTICE 'Total Tables: 13 (2 updated + 9 new + 2 existing support tables)';
    RAISE NOTICE '============================================================================';
END $$;

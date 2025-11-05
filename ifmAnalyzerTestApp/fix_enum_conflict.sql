-- Fix PostgreSQL enum type conflict
-- Run this to drop any conflicting custom types

-- Drop the conflicting type if it exists
DROP TYPE IF EXISTS transactions CASCADE;

-- Verify the type is gone
SELECT typname FROM pg_type WHERE typname = 'transactions';

-- Add transaction_normalized_amount column to transactions table
ALTER TABLE transactions
ADD COLUMN IF NOT EXISTS transaction_normalized_amount FLOAT;

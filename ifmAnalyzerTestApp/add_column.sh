#!/bin/bash
echo "Adding transaction_normalized_amount column to database..."
docker exec ifm-postgres psql -U ifm_user -d ifm_test_db -c "ALTER TABLE transactions ADD COLUMN IF NOT EXISTS transaction_normalized_amount FLOAT;"

echo "Verifying column was added..."
docker exec ifm-postgres psql -U ifm_user -d ifm_test_db -c "\d transactions" | grep transaction_normalized_amount

echo "Done!"

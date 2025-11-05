# IFM Analyzer Test Application

A test application for simulating bank transaction processing and AI model training data generation. This application receives transaction JSON payloads, processes them asynchronously, generates fraud detection metadata, and stores the data in a PostgreSQL database.

## Features

- **REST API** endpoint for receiving transaction JSON
- **Asynchronous processing** using Celery and Redis
- **Field-by-field processing** with extensible processor class
- **AI training metadata generation** for fraud detection models
- **Multi-table database storage** (mimics legacy table expansion pattern)
- **Transaction rollback** - all-or-nothing database writes
- **Verbose debug logging** to console and rotating log files
- **Dockerized** for easy deployment

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ POST /ifmAnalyzerTestApp/receive/json
       ▼
┌─────────────┐
│  Flask API  │────► Redis Queue
└─────────────┘
                      │
                      ▼
              ┌───────────────┐
              │ Celery Worker │
              └───────┬───────┘
                      │
        ┌─────────────┼─────────────┐
        │             │             │
        ▼             ▼             ▼
   ┌─────────┐  ┌─────────┐  ┌──────────┐
   │  Table  │  │ Table_2 │  │ Metadata │
   └─────────┘  └─────────┘  └──────────┘
              PostgreSQL Database
```

## Prerequisites

- **Docker** (version 20.10+)
- **Docker Compose** (version 2.0+)

That's it! All other dependencies are containerized.

## Quick Start

### 1. Start the Application

```bash
cd /PycharmProjects/ifmAnalyzerTestApp
docker-compose up
```

This will:
- Start PostgreSQL database on port 5432
- Start Redis on port 6379
- Start Flask API on port 2345
- Start Celery worker for async processing
- Auto-create all database tables

### 2. Send a Test Transaction

```bash
curl -X POST http://localhost:2345/ifmAnalyzerTestApp/receive/json \
  -H "Content-Type: application/json" \
  -d @test_transaction.json
```

Expected response:
```json
{
  "status": "queued",
  "task_id": "abc123...",
  "message": "Transaction queued for processing"
}
```

### 3. Check Task Status

```bash
curl http://localhost:2345/ifmAnalyzerTestApp/task/<task_id>
```

### 4. Health Check

```bash
curl http://localhost:2345/ifmAnalyzerTestApp/health
```

## API Endpoints

### POST /ifmAnalyzerTestApp/receive/json
Receive and queue a transaction for processing.

**Request:**
```json
{
  "generic": {
    "baseTransactionA": {
      "partyKey": "SPT_partyKey_001",
      "userId": "SPT_user_001",
      "transactionNormalizedDateTime": "2024-09-16T03:20:56.485-06:00",
      "channel": "WEB"
    },
    "baseTransactionC": {
      "transactionKey": "alert MK_min_100924_006",
      "transactionType": "WIRE"
    },
    "monetaryTransactionA": {
      "isOriginated": false
    },
    "monetaryTransactionB": {
      "payeeAccountKey": "payeeSPTAccountKey_001",
      "fundsDirectionCd": "O",
      "payeeDataAccountNumber": "payeeSPTDataAccountNumber_001"
    },
    "partyReference": {
      "partyType": "INDIVIDUAL"
    },
    "trxPayeeAccountData": {
      "routingNumber": "12312511",
      "routingType": "ABA"
    }
  }
}
```

**Response:**
```json
{
  "status": "queued",
  "task_id": "abc123...",
  "message": "Transaction queued for processing"
}
```

### GET /ifmAnalyzerTestApp/task/{task_id}
Check the status of a queued task.

**Response:**
```json
{
  "task_id": "abc123...",
  "status": "SUCCESS",
  "result": {
    "status": "success",
    "transaction_id": 1,
    "transaction_key": "alert MK_min_100924_006",
    "metadata_generated": {...}
  }
}
```

### GET /ifmAnalyzerTestApp/health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "api": "running",
  "database": "connected",
  "celery": "running"
}
```

## Database Schema

### transactions
Main transaction table with core fields:
- party_key, user_id, transaction_normalized_datetime, channel
- transaction_key, transaction_type
- is_originated, payee_account_key, funds_direction_cd

### transactions_2
Extended fields table (mirrors legacy expansion pattern):
- payee_data_account_number, party_type
- routing_number, routing_type
- raw_json (full payload storage)

### transaction_metadata
AI training metadata (12 fraud detection features):
- **Velocity metrics**: transaction_velocity_1h, transaction_velocity_24h, transaction_velocity_7d
- **Amount analysis**: amount_deviation_score
- **Temporal**: time_anomaly_score
- **Risk scores**: geographic_risk_score, routing_number_risk_score
- **Account**: account_age_days
- **Behavioral**: payee_first_time_flag, cross_channel_activity_count, sequential_pattern_score, rounded_amount_flag

## AI Training Metadata

The application generates 12 metadata fields optimized for fraud detection AI models:

1. **transaction_velocity_1h/24h/7d** - Transaction frequency patterns
2. **amount_deviation_score** - Deviation from user's normal amounts (z-score)
3. **time_anomaly_score** - Unusual transaction times (0-1)
4. **geographic_risk_score** - Location-based risk (0-1)
5. **routing_number_risk_score** - Known bad routing numbers (0-1)
6. **account_age_days** - Account age at transaction time
7. **payee_first_time_flag** - First transaction to this payee
8. **cross_channel_activity_count** - Multi-channel activity indicator
9. **sequential_pattern_score** - Sequential transaction patterns (0-1)
10. **rounded_amount_flag** - Suspiciously rounded amounts

## Extending the Application

### Adding New Transaction Fields

1. **Update models.py**: Add field to `Transaction` or `Transaction2` model
2. **Update field_processor.py**: Add `process_<field_name>()` method
3. **Update process_all_fields()**: Include new field in processing

Example:
```python
# In field_processor.py
def process_transaction_amount(self, value: Any) -> Optional[float]:
    """Process and validate transactionAmount field"""
    logger.debug(f"Processing transaction_amount: {value}")
    if value is None:
        return None
    result = float(value)
    logger.debug(f"transaction_amount processed: {result}")
    return result
```

### Adding New Metadata Fields

1. **Update models.py**: Add column to `TransactionMetadata`
2. **Update metadata_generator.py**: Add `generate_<field_name>()` method
3. **Update generate_all_metadata()**: Include in metadata dictionary
4. **Update config.yaml**: Add to metadata.fields list

## Logging

Verbose debug logging is enabled by default:

**Console output:**
```
2024-09-16 03:20:56 - app.api - DEBUG - [api.py:45] - Received transaction data: {...}
```

**Log files:**
- Location: `logs/ifm_analyzer.log`
- Rotation: 10MB max, 5 backup files
- Level: DEBUG

**View logs:**
```bash
# Follow all logs
docker-compose logs -f

# Follow specific service
docker-compose logs -f app
docker-compose logs -f celery_worker

# View log files
tail -f logs/ifm_analyzer.log
```

## Database Access

Connect to PostgreSQL:
```bash
# Using docker exec
docker exec -it ifm-postgres psql -U ifm_user -d ifm_test_db

# Example queries
SELECT * FROM transactions LIMIT 10;
SELECT * FROM transaction_metadata LIMIT 10;
SELECT COUNT(*) FROM transactions;
```

## Configuration

Edit `config/config.yaml` to modify:
- Database connection settings
- API host/port
- Logging levels and formats
- Celery queue settings
- Metadata fields

## Stopping the Application

```bash
# Stop and remove containers
docker-compose down

# Stop and remove containers + volumes (clears database)
docker-compose down -v
```

## Troubleshooting

### Application won't start
```bash
# Check if ports are in use
lsof -i :2345
lsof -i :5432
lsof -i :6379

# View container logs
docker-compose logs
```

### Database connection errors
```bash
# Verify PostgreSQL is running
docker ps | grep postgres

# Check database health
curl http://localhost:2345/ifmAnalyzerTestApp/health
```

### Task not processing
```bash
# Check Celery worker logs
docker-compose logs celery_worker

# Verify Redis is running
docker ps | grep redis
```

## Development

### Running tests
```bash
# TODO: Add pytest tests
docker-compose run app pytest
```

### Rebuilding after code changes
```bash
docker-compose down
docker-compose build
docker-compose up
```

## License

This is a test application for internal use.

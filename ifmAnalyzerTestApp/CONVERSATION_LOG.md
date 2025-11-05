# IFM Analyzer Test App - Development Log

**Date:** November 1, 2025
**Project:** IFM Analyzer Test Application
**Location:** /PycharmProjects/ifmAnalyzerTestApp

---

## Initial Requirements

User requested a test application to test a different application with the following specifications:

### Core Requirements:
1. **API Endpoint:** `localhost:2345/ifmAnalyzerTestApp/receive/json`
2. **Input:** JSON transaction payload (bank transaction data)
3. **Processing:**
   - Field-by-field processing with extensible template
   - Metadata generation for AI model training
4. **Storage:**
   - Multiple databases with multiple tables
   - Transaction fields written to 2 tables (main + "_2" suffix, mimicking legacy app)
5. **Architecture:**
   - Queue-based async processing
   - Transaction rollback-all on error
   - Verbose debug logging
   - Python-based, fully containerized

### Example Input JSON:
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

---

## Technology Stack Decisions

After discussion, decided on:

- **Python** - Primary language
- **Flask** - Lightweight REST API framework
- **PostgreSQL** - Network-accessible ACID-compliant database
- **Redis + Celery** - Queue-based async processing
- **SQLAlchemy** - ORM with transaction management
- **Docker Compose** - Container orchestration

### AI Training Metadata Fields (12 total):
1. transaction_velocity_1h - Transactions in last hour
2. transaction_velocity_24h - Transactions in last 24 hours
3. transaction_velocity_7d - Transactions in last 7 days
4. amount_deviation_score - Z-score from user average
5. time_anomaly_score - Unusual time detection (0-1)
6. geographic_risk_score - Location-based risk (0-1)
7. routing_number_risk_score - Known bad routing numbers (0-1)
8. account_age_days - Account age at transaction time
9. payee_first_time_flag - First transaction to payee
10. cross_channel_activity_count - Multi-channel usage
11. sequential_pattern_score - Sequential transaction patterns (0-1)
12. rounded_amount_flag - Suspiciously rounded amounts

---

## Project Creation Timeline

### Phase 1: Project Structure & Configuration

**Files Created:**
1. `/PycharmProjects/ifmAnalyzerTestApp/docker-compose.yml` - PostgreSQL, Redis, Flask, Celery orchestration
2. `/PycharmProjects/ifmAnalyzerTestApp/Dockerfile` - Python app container definition
3. `/PycharmProjects/ifmAnalyzerTestApp/requirements.txt` - Python dependencies
4. `/PycharmProjects/ifmAnalyzerTestApp/config/config.yaml` - Centralized configuration
5. `/PycharmProjects/ifmAnalyzerTestApp/.gitignore` - Git ignore rules

**Dependencies:**
- Flask==3.0.0
- Flask-CORS==4.0.0
- SQLAlchemy==2.0.23
- psycopg2-binary==2.9.9
- celery==5.3.4
- redis==5.0.1
- PyYAML==6.0.1
- python-dateutil==2.8.2

### Phase 2: Logging System

**File:** `app/logger.py`

Implemented verbose debug logging with:
- Console output (DEBUG level)
- Rotating file logs (10MB, 5 backups)
- Timestamp formatting: `YYYY-MM-DD HH:MM:SS - module - level - [file:line] - message`
- Location: `logs/ifm_analyzer.log`

### Phase 3: Database Models

**File:** `app/models.py`

Created 5 tables:

1. **transactions** (Main table)
   - party_key, user_id, transaction_normalized_datetime, channel
   - transaction_key (unique), transaction_type
   - is_originated, payee_account_key, funds_direction_cd
   - Relationships to transactions_2 and metadata

2. **transactions_2** (Extended fields - legacy pattern)
   - transaction_id (FK)
   - payee_data_account_number, party_type
   - routing_number, routing_type
   - raw_json (full payload storage)

3. **transaction_metadata** (AI training data)
   - All 12 metadata fields
   - Foreign key to transactions

4. **routing_number_risk** (Supporting data)
   - Routing number risk scoring database

5. **user_transaction_history** (Supporting data)
   - Aggregated user statistics for metadata generation

### Phase 4: Field Processing

**File:** `app/processors/field_processor.py`

Implemented extensible field processor:
- One method per field: `process_<field_name>()`
- Individual validation and transformation
- Verbose logging for each field
- Template comments for adding new fields
- `process_all_fields()` orchestration method

**Fields processed:**
- BaseTransactionA: partyKey, userId, transactionNormalizedDateTime, channel
- BaseTransactionC: transactionKey, transactionType
- MonetaryTransactionA: isOriginated
- MonetaryTransactionB: payeeAccountKey, fundsDirectionCd, payeeDataAccountNumber
- PartyReference: partyType
- TrxPayeeAccountData: routingNumber, routingType

### Phase 5: Metadata Generation

**File:** `app/processors/metadata_generator.py`

Implemented 12 metadata generation methods:
- Each method calculates one AI training feature
- Database queries for velocity and historical analysis
- Risk scoring algorithms
- Behavioral pattern detection
- All features designed for fraud detection ML models

### Phase 6: Database Management

**File:** `app/database.py`

Features:
- Connection pooling (pool_size=10, max_overflow=20)
- Context managers for sessions and transactions
- Automatic rollback-all on error
- Health check functionality
- Auto-initialization of tables

### Phase 7: Async Task Processing

**File:** `app/tasks.py`

Celery tasks:
1. **process_transaction** - Main async processing task
   - Process fields
   - Generate metadata
   - Write to all tables in single transaction
   - Rollback all on any error
   - Return detailed result

2. **health_check** - Celery/DB health verification

### Phase 8: Flask API

**File:** `app/api.py`

Endpoints:
1. **POST /ifmAnalyzerTestApp/receive/json**
   - Accept transaction JSON
   - Validate payload
   - Queue for async processing
   - Return task_id (202 Accepted)

2. **GET /ifmAnalyzerTestApp/task/{task_id}**
   - Check task status
   - Return result when complete

3. **GET /ifmAnalyzerTestApp/health**
   - Health check for API, DB, Celery

4. **GET /**
   - API information and endpoints

### Phase 9: Documentation & Testing

**Files:**
1. `README.md` - Comprehensive documentation
2. `test_transaction.json` - Example test payload

---

## User Modifications

User made several modifications to run the app in hybrid mode (databases in Docker/WSL, Flask API on Windows):

### 1. docker-compose.yml Changes:
- Commented out Flask app container
- Added `network_mode: "host"` to all services
- Kept only PostgreSQL, Redis, and Celery worker in Docker

### 2. config.yaml Changes:
- Changed database host from "postgres" to "localhost"
- Changed Redis URLs from "redis://redis:6379/0" to "redis://localhost:6379/0"

### 3. Database Schema Enhancement:
User added `transaction_normalized_amount` field to Transaction model:
```python
transaction_normalized_amount = Column(Float, nullable=True)
```

### 4. Field Processor Customizations:
- Modified `process_transaction_key()` to append random number for uniqueness
- Modified `process_routing_type()` to return "DEEZNUTZ" (test value)
- Added debug logging enhancement in tasks.py

### 5. Database Initialization:
- Commented out `Base.metadata.create_all()` in database.py (line 72)
- Manual table management approach

---

## Issues Encountered & Resolutions

### Issue 1: transactionNormalizedAmount Field Not Working

**Problem:**
- User added `transaction_normalized_amount` field but it remained NULL in database
- No processing logs appearing

**Root Causes:**
1. Method was named `transaction_normalized_amount()` instead of `process_transaction_normalized_amount()`
2. Return type was `Optional[str]` instead of `Optional[float]`
3. Docker Celery worker had old code (not mounted as volume)
4. Database column didn't exist (schema not updated)

**Solutions Applied:**

1. **Fixed method naming in field_processor.py:**
```python
# BEFORE:
def transaction_normalized_amount(self, value: Any) -> Optional[str]:
    result = str(value).strip()

# AFTER:
def process_transaction_normalized_amount(self, value: Any) -> Optional[float]:
    result = float(value)
```

2. **Updated method call in process_all_fields():**
```python
'transaction_normalized_amount': self.process_transaction_normalized_amount(
    base_trx_c.get('transactionNormalizedAmount')
),
```

3. **Fixed Docker volume mounting in docker-compose.yml:**
```yaml
celery_worker:
  volumes:
    - ./logs:/app/logs
    - ./config:/app/config
    - ./app:/app/app  # ADDED: Mount app code for live updates
  environment:
    - PYTHONUNBUFFERED=1  # ADDED: Better logging
```

4. **Created database migration script:**
```sql
-- add_amount_column.sql
ALTER TABLE transactions
ADD COLUMN IF NOT EXISTS transaction_normalized_amount FLOAT;
```

5. **Created helper scripts:**
   - `add_column.sh` - Adds column to database
   - `restart_celery.sh` - Restarts Celery worker and shows logs

6. **Updated test_transaction.json:**
```json
"baseTransactionC": {
  "transactionKey": "alert MK_min_100924_006",
  "transactionType": "WIRE",
  "transactionNormalizedAmount": 1250.50  // ADDED
}
```

### Issue 2: Development Workflow Optimization

**Problem:** Changes to Python files on Windows weren't reflected in Docker Celery worker

**Solution:**
- Added volume mount `./app:/app/app` to celery_worker in docker-compose.yml
- Now code changes are live without rebuild
- Only need to restart Celery worker: `./restart_celery.sh`

---

## Final Project Structure

```
/PycharmProjects/ifmAnalyzerTestApp/
├── docker-compose.yml          # Container orchestration
├── Dockerfile                  # Python app container
├── requirements.txt            # Dependencies
├── test_transaction.json       # Test payload
├── README.md                   # Documentation
├── .gitignore                  # Git ignore
├── add_amount_column.sql       # DB migration
├── add_column.sh              # Column migration script
├── restart_celery.sh          # Celery restart script
├── CONVERSATION_LOG.md        # This file
├── config/
│   └── config.yaml            # Configuration
├── app/
│   ├── __init__.py
│   ├── api.py                 # Flask API (port 2345)
│   ├── models.py              # SQLAlchemy models
│   ├── database.py            # DB connection management
│   ├── logger.py              # Logging configuration
│   ├── tasks.py               # Celery tasks
│   └── processors/
│       ├── __init__.py
│       ├── field_processor.py      # Field processing
│       └── metadata_generator.py   # AI metadata
└── logs/
    └── ifm_analyzer.log       # Application logs
```

**Total Files Created:** 19
**Lines of Code:** ~2,000+
**Token Usage:** ~57,000

---

## Deployment Architecture

```
┌─────────────────────┐
│  Windows Machine    │
│                     │
│  Flask API (api.py) │
│  Port: 2345         │
└──────────┬──────────┘
           │
           │ localhost
           │
┌──────────┴───────────────────────────────┐
│          WSL / Docker                     │
│                                           │
│  ┌─────────────┐  ┌──────────────┐      │
│  │ PostgreSQL  │  │    Redis     │      │
│  │ Port: 5432  │  │  Port: 6379  │      │
│  └─────────────┘  └──────┬───────┘      │
│                           │               │
│                    ┌──────┴───────┐      │
│                    │ Celery Worker│      │
│                    │ (processes    │      │
│                    │  transactions)│      │
│                    └──────────────┘      │
└───────────────────────────────────────────┘
```

---

## Running the Application

### Start Services (WSL):
```bash
cd /PycharmProjects/ifmAnalyzerTestApp
docker-compose up -d
```

### Start Flask API (Windows):
```bash
cd C:\Users\matt\PycharmProjects\ifmAnalyzerTestApp
python app/api.py
```

### Send Test Transaction (Windows):
```bash
curl -X POST http://localhost:2345/ifmAnalyzerTestApp/receive/json ^
  -H "Content-Type: application/json" ^
  -d @test_transaction.json
```

### Check Logs (WSL):
```bash
# Application logs
tail -f logs/ifm_analyzer.log

# Docker logs
docker-compose logs -f celery_worker
```

### Database Access (WSL):
```bash
docker exec -it ifm-postgres psql -U ifm_user -d ifm_test_db

# Query examples:
SELECT * FROM transactions ORDER BY id DESC LIMIT 5;
SELECT * FROM transaction_metadata ORDER BY id DESC LIMIT 5;
SELECT COUNT(*) FROM transactions;
```

---

## Development Workflow

### Making Code Changes:

1. **Edit files on Windows** (in PyCharm or any editor)

2. **For Flask API changes:**
   - Stop Flask app (Ctrl+C)
   - Restart: `python app/api.py`

3. **For Celery worker changes (WSL):**
   - Run: `./restart_celery.sh`
   - No rebuild needed (code is volume-mounted)

4. **For database schema changes:**
   - Add column to model in `app/models.py`
   - Create SQL migration or use `./add_column.sh`
   - Restart Celery worker

### Adding New Transaction Fields:

1. Update `app/models.py` - add column to Transaction or Transaction2
2. Update `app/processors/field_processor.py`:
   ```python
   def process_new_field(self, value: Any) -> Optional[str]:
       logger.debug(f"Processing new_field: {value}")
       if value is None:
           return None
       result = str(value).strip()
       logger.debug(f"new_field processed: {result}")
       return result
   ```
3. Add to `process_all_fields()` method
4. Run database migration
5. Restart Celery worker

### Adding New Metadata Fields:

1. Update `app/models.py` - add column to TransactionMetadata
2. Update `app/processors/metadata_generator.py`:
   ```python
   def generate_new_metric(self, ...params) -> float:
       logger.debug(f"Generating new_metric")
       # Calculate metric
       return score
   ```
3. Add to `generate_all_metadata()` method
4. Update `config/config.yaml` - add to metadata.fields list
5. Run database migration
6. Restart Celery worker

---

## Testing Checklist

- [x] PostgreSQL accessible from both Windows and WSL
- [x] Redis accessible from both Windows and WSL
- [x] Flask API receives JSON on port 2345
- [x] Celery worker processes tasks asynchronously
- [x] All 12 metadata fields generate correctly
- [x] Transaction rollback works on error
- [x] Verbose logging to console and file
- [x] Health check endpoint functional
- [x] Task status endpoint functional
- [x] Database writes to all tables (transactions, transactions_2, metadata)
- [x] Volume mounting for live code updates
- [x] Custom field processing (transactionNormalizedAmount)

---

## Key Learnings

1. **Hybrid Windows/WSL Development:**
   - Volume mounting essential for live code updates
   - network_mode: "host" allows Windows apps to connect to Docker services
   - Need to use "localhost" in config when using host networking

2. **SQLAlchemy Limitations:**
   - `create_all()` only creates new tables, not new columns
   - Requires manual migrations or schema updates for column changes
   - Must use `text()` wrapper for raw SQL in newer versions

3. **Docker Code Updates:**
   - Code baked into image at build time
   - Volume mounting required for development workflow
   - Must restart services after mounting volumes

4. **Field Processor Pattern:**
   - Naming convention critical: `process_<field_name>()`
   - Type hints must match database column types
   - Logging at each step invaluable for debugging

5. **Transaction Management:**
   - Context managers provide clean rollback semantics
   - `session.flush()` gets IDs without committing
   - All-or-nothing writes prevent partial data

---

## Future Enhancements

Potential improvements identified:

1. **Database Migrations:**
   - Add Alembic for proper schema versioning
   - Automated migration generation

2. **Testing:**
   - Add pytest test suite
   - Unit tests for processors
   - Integration tests for API endpoints

3. **Monitoring:**
   - Add Flower for Celery monitoring
   - Prometheus metrics
   - Grafana dashboards

4. **Performance:**
   - Add caching layer (Redis)
   - Batch processing option
   - Connection pool tuning

5. **Features:**
   - Add authentication/API keys
   - Rate limiting
   - Transaction replay capability
   - Bulk import endpoint

---

## Troubleshooting Guide

### Celery worker not picking up changes:
```bash
./restart_celery.sh
```

### Database column doesn't exist:
```bash
./add_column.sh
# OR
docker exec ifm-postgres psql -U ifm_user -d ifm_test_db -c "ALTER TABLE transactions ADD COLUMN new_field VARCHAR(255);"
```

### Can't connect to PostgreSQL from Windows:
- Check network_mode: "host" in docker-compose.yml
- Verify config.yaml has host: "localhost"
- Check PostgreSQL is running: `docker ps | grep postgres`

### Celery worker not processing tasks:
- Check Redis connection: `docker-compose logs redis`
- Check broker_url in config.yaml uses "localhost"
- Verify worker is running: `docker-compose ps`

### Logs not appearing:
- Check PYTHONUNBUFFERED=1 is set
- Verify logs/ directory exists and is writable
- Check LOG_LEVEL=DEBUG in environment

---

## Contact & Support

This project was built as a test harness for bank transaction AI model development.

For issues or questions:
- Check logs: `tail -f logs/ifm_analyzer.log`
- Review this conversation log
- Check README.md for detailed documentation

---

**End of Conversation Log**

**Status:** Project Complete and Operational
**Last Updated:** November 1, 2025
**Version:** 1.0.0

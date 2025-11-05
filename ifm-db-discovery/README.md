# IFM DB Discovery Service

Database schema discovery and metadata service for the IFM Analyzer system. Automatically discovers and analyzes database schemas, providing a REST API for schema information.

## 🎯 Purpose

The DB Discovery Service provides:

- **Schema Discovery**: Automatically discover database tables, columns, and relationships
- **Metadata Access**: REST API for accessing schema information
- **Cross-Database Analysis**: Support for multiple databases
- **Caching**: Cache discovered schemas to reduce database load
- **Auto-Discovery**: Periodic re-discovery to track schema changes

## 🏗️ Architecture

```
ifm-db-discovery/
├── src/
│   ├── api/              # FastAPI application
│   │   └── app.py        # REST API endpoints
│   ├── discovery/        # Discovery engine
│   │   └── scanner.py    # Schema discovery logic
│   └── utils/            # Utilities
│       ├── config.py     # Configuration loader
│       └── logger.py     # Logging setup
├── config/               # Configuration files
│   ├── config.yaml       # Main configuration
│   └── config.docker.yaml # Docker overrides
├── cache/                # Cached schemas
├── logs/                 # Service logs
└── tests/                # Unit tests
```

## 📋 Features

### Schema Discovery

- **Tables**: Discover all tables in configured databases
- **Columns**: Full column information (name, type, nullable, defaults)
- **Relationships**: Primary keys, foreign keys, indexes
- **Statistics**: Row counts, data analysis
- **Views**: Discover database views

### REST API

- **Get Schemas**: List all discovered databases
- **Get Tables**: List tables in a database
- **Get Columns**: Get column information for a table
- **Search Columns**: Search for columns across all databases
- **Summary**: Get high-level statistics

### Caching & Auto-Discovery

- **Caching**: Cache schemas to disk (configurable TTL)
- **Auto-Discovery**: Automatic periodic re-discovery
- **On-Startup**: Discover schemas on service startup

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- PostgreSQL (or other supported database)
- Database credentials with read access

### Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Configure databases**:
```bash
# Edit config/config.yaml
databases:
  primary:
    type: "postgresql"
    host: "localhost"
    port: 5432
    database: "your_database"
    user: "your_user"
    password: "your_password"
```

3. **Run the service**:
```bash
python -m src.api.app
```

The service will start on `http://localhost:5690`

### Docker Deployment

```bash
# Build image
docker build -t ifm-db-discovery .

# Run container
docker run -d \
  --name ifm-db-discovery \
  -p 5690:5690 \
  -v $(pwd)/cache:/app/cache \
  -v $(pwd)/logs:/app/logs \
  -e DB_HOST=postgres \
  -e DB_NAME=ifm_test_db \
  -e DB_USER=ifm_user \
  -e DB_PASSWORD=ifm_password \
  ifm-db-discovery
```

## 📡 API Endpoints

### Health Check
```bash
GET /health
```

Returns service health and database connection status.

### Trigger Discovery
```bash
POST /discover
Content-Type: application/json

{
  "databases": ["primary"],
  "force_refresh": false
}
```

Trigger schema discovery for specified databases.

### Get All Schemas
```bash
GET /schemas
```

Returns list of all discovered databases with high-level info.

### Get Specific Schema
```bash
GET /schema/{database}
```

Returns detailed schema for a specific database including all tables and columns.

### Get Tables
```bash
GET /schema/{database}/tables
```

Returns list of tables in a database.

### Get Table Details
```bash
GET /schema/{database}/table/{table}
```

Returns detailed information about a specific table.

### Get Table Columns
```bash
GET /schema/{database}/table/{table}/columns
```

Returns column information for a specific table.

### Search Columns
```bash
GET /search/columns?pattern=user_id
```

Search for columns across all databases matching a pattern.

### Get Summary
```bash
GET /summary
```

Returns high-level statistics about all discovered schemas.

## ⚙️ Configuration

### Main Configuration (`config/config.yaml`)

```yaml
service:
  name: "ifm-db-discovery"
  host: "0.0.0.0"
  port: 5690

discovery:
  cache:
    enabled: true
    ttl_seconds: 3600
  
  auto_discover:
    enabled: true
    interval_seconds: 86400
    on_startup: true
  
  analysis:
    enabled: true
    sample_size: 1000

databases:
  primary:
    enabled: true
    type: "postgresql"
    host: "${DB_HOST:localhost}"
    port: 5432
    database: "${DB_NAME}"
    user: "${DB_USER}"
    password: "${DB_PASSWORD}"
```

### Environment Variables

- `DB_HOST`: Database host
- `DB_PORT`: Database port
- `DB_NAME`: Database name
- `DB_USER`: Database user
- `DB_PASSWORD`: Database password
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

### Supported Databases

- **PostgreSQL** (primary support)
- **MySQL** (via pymysql)
- **MSSQL** (via pyodbc - requires additional setup)

To add MySQL support, ensure `pymysql` is installed and configure:
```yaml
databases:
  mysql_db:
    type: "mysql"
    host: "localhost"
    port: 3306
    database: "mydb"
    user: "user"
    password: "pass"
```

## 🔧 Development

### Running Tests

```bash
python tests/test_basic.py
```

### Debug Mode

```bash
# Edit config.yaml
service:
  debug: true

# Run with hot reload
uvicorn src.api.app:app --reload --port 5690
```

### Logging

Logs are written to:
- Console: All log levels
- File: `/app/logs/db-discovery.log` (rotating)

Configure log levels in `config.yaml`:
```yaml
logging:
  level: "INFO"
  modules:
    src.discovery: "DEBUG"
    src.api: "INFO"
    sqlalchemy.engine: "WARNING"
```

## 📊 API Examples

### Discover Schemas

```bash
curl -X POST http://localhost:5690/discover \
  -H "Content-Type: application/json" \
  -d '{"force_refresh": true}'
```

### Get All Databases

```bash
curl http://localhost:5690/schemas
```

Response:
```json
[
  {
    "database_name": "primary",
    "database_type": "postgresql",
    "table_count": 15,
    "tables": ["users", "transactions", "accounts"],
    "views": ["user_summary"],
    "subapplication": "transactions",
    "discovery_timestamp": "2024-01-15T10:30:00"
  }
]
```

### Get Table Details

```bash
curl http://localhost:5690/schema/primary/table/users
```

Response:
```json
{
  "database_name": "primary",
  "table_name": "users",
  "columns": [
    {
      "name": "user_id",
      "type": "INTEGER",
      "nullable": false,
      "default": null,
      "autoincrement": true
    },
    {
      "name": "username",
      "type": "VARCHAR(50)",
      "nullable": false,
      "default": null,
      "autoincrement": false
    }
  ],
  "primary_keys": ["user_id"],
  "foreign_keys": [],
  "indexes": [
    {
      "name": "idx_username",
      "columns": ["username"],
      "unique": true
    }
  ],
  "row_count": 1523,
  "statistics": {...}
}
```

### Search for Columns

```bash
curl "http://localhost:5690/search/columns?pattern=email"
```

Response:
```json
[
  {
    "database": "primary",
    "table": "users",
    "column": "email",
    "type": "VARCHAR(100)",
    "nullable": false
  },
  {
    "database": "primary",
    "table": "contacts",
    "column": "contact_email",
    "type": "VARCHAR(100)",
    "nullable": true
  }
]
```

## 🔄 Integration with Other Services

### ML Trainer Service
- Provides schema information for feature extraction
- Validates field names in training data
- URL: configurable via environment

### NLQ Service
- Provides field lists for query parsing
- Validates field names in queries
- URL: configurable via environment

### Proxy Service
- Can query schemas for transaction validation
- Understands expected fields
- URL: configurable via environment

## 🐛 Troubleshooting

### Cannot Connect to Database

**Problem**: "Failed to connect to database" error

**Solutions**:
1. Verify database credentials in config
2. Check network connectivity
3. Ensure database allows remote connections
4. Check firewall rules

### No Schemas Discovered

**Problem**: `/schemas` returns empty

**Solutions**:
1. Trigger discovery: `POST /discover`
2. Check logs for connection errors
3. Verify database user has SELECT permissions
4. Check database configuration is correct

### Cache Not Working

**Problem**: Discovery is slow every time

**Solutions**:
1. Ensure cache is enabled: `discovery.cache.enabled: true`
2. Check cache directory is writable
3. Verify cache TTL is appropriate
4. Check logs for cache errors

### High Memory Usage

**Problem**: Service uses too much memory

**Solutions**:
1. Reduce sample size: `discovery.analysis.sample_size: 100`
2. Disable analysis: `discovery.analysis.enabled: false`
3. Reduce worker count: `discovery.max_workers: 2`
4. Increase cache TTL to reduce re-discovery

## 📈 Performance

- **Discovery Time**: 5-30 seconds (depends on database size)
- **Memory Usage**: ~200MB base + database metadata
- **Cache Size**: Varies by schema complexity
- **API Response**: < 50ms (when cached)

## 🔒 Security Considerations

- Store database passwords in environment variables
- Use read-only database users
- Implement authentication on API (via API gateway)
- Restrict database access to required schemas only
- Log all discovery operations

## 🚦 Service Dependencies

**Required**:
- Database (PostgreSQL, MySQL, or MSSQL)

**Optional**:
- None (standalone service)

## 📝 Future Enhancements

- [ ] Real-time schema change detection
- [ ] Schema versioning and history
- [ ] Cross-database relationship discovery
- [ ] Data profiling and quality metrics
- [ ] Schema comparison between databases
- [ ] Export schemas to various formats
- [ ] GraphQL API support
- [ ] Webhook notifications for schema changes

## 🤝 Contributing

When modifying the DB Discovery service:

1. Add new database types in `scanner.py`
2. Update API endpoints in `app.py`
3. Add tests for new features
4. Update documentation
5. Test with multiple database types

## 📄 License

Part of the IFM Analyzer system.

## 📞 Support

For issues or questions:
- Check logs: `/app/logs/db-discovery.log`
- Verify configuration: `GET /status`
- Test health: `GET /health`
- Check database connectivity

---

**Service Port**: 5690  
**Health Endpoint**: `GET /health`  
**Documentation**: `http://localhost:5690/docs`

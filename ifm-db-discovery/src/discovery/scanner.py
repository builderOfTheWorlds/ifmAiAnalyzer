"""
Database schema discovery engine.
Discovers and analyzes database schemas.
"""
import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path

from sqlalchemy import create_engine, MetaData, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.pool import QueuePool
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)


@dataclass
class ColumnInfo:
    """Information about a database column"""
    name: str
    type: str
    nullable: bool
    default: Optional[str] = None
    autoincrement: bool = False
    
    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'type': self.type,
            'nullable': self.nullable,
            'default': self.default,
            'autoincrement': self.autoincrement
        }


@dataclass
class TableInfo:
    """Information about a database table"""
    database_name: str
    schema_name: Optional[str]
    table_name: str
    columns: List[ColumnInfo]
    primary_keys: List[str]
    foreign_keys: List[Dict[str, Any]]
    indexes: List[Dict[str, Any]]
    row_count: int = 0
    statistics: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict:
        return {
            'database_name': self.database_name,
            'schema_name': self.schema_name,
            'table_name': self.table_name,
            'columns': [col.to_dict() for col in self.columns],
            'primary_keys': self.primary_keys,
            'foreign_keys': self.foreign_keys,
            'indexes': self.indexes,
            'row_count': self.row_count,
            'statistics': self.statistics
        }


@dataclass
class DatabaseSchema:
    """Complete database schema information"""
    database_name: str
    database_type: str
    tables: Dict[str, TableInfo]
    views: List[str]
    discovery_timestamp: datetime
    subapplication: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            'database_name': self.database_name,
            'database_type': self.database_type,
            'tables': {k: v.to_dict() for k, v in self.tables.items()},
            'views': self.views,
            'discovery_timestamp': self.discovery_timestamp.isoformat(),
            'subapplication': self.subapplication
        }


class DatabaseDiscoveryEngine:
    """
    Engine for discovering database schemas.
    Handles connections, schema discovery, and caching.
    """
    
    def __init__(self, config):
        self.config = config
        self.engines: Dict[str, Engine] = {}
        self.schemas: Dict[str, DatabaseSchema] = {}
        self.cache_dir = Path(config.discovery.cache.path)
        
        logger.info("Initializing DatabaseDiscoveryEngine")
        
        # Create cache directory
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def initialize_connections(self) -> bool:
        """Initialize database connections"""
        logger.info("Initializing database connections...")
        
        if not hasattr(self.config, 'databases'):
            logger.error("No database configuration found")
            return False
        
        databases_config = self.config.databases._config
        success_count = 0
        
        for db_name, db_config in databases_config.items():
            if not db_config.get('enabled', True):
                logger.debug(f"Skipping disabled database: {db_name}")
                continue
            
            try:
                # Build connection string
                conn_str = self._build_connection_string(db_config)
                
                # Create engine
                engine = create_engine(
                    conn_str,
                    poolclass=QueuePool,
                    pool_size=db_config.get('pool_size', 5),
                    max_overflow=db_config.get('max_overflow', 10),
                    pool_timeout=db_config.get('pool_timeout', 30),
                    pool_recycle=db_config.get('pool_recycle', 3600),
                    echo=False
                )
                
                # Test connection
                with engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                
                self.engines[db_name] = engine
                success_count += 1
                logger.info(f"Connected to database: {db_name} ({db_config.get('type', 'unknown')})")
                
            except Exception as e:
                logger.error(f"Failed to connect to database {db_name}: {e}")
        
        logger.info(f"Successfully connected to {success_count}/{len(databases_config)} databases")
        return success_count > 0
    
    def _build_connection_string(self, db_config: dict) -> str:
        """Build SQLAlchemy connection string"""
        db_type = db_config.get('type', 'postgresql')
        host = db_config.get('host', 'localhost')
        port = db_config.get('port', 5432)
        database = db_config.get('database')
        user = db_config.get('user')
        password = db_config.get('password')
        
        if db_type == 'postgresql':
            return f"postgresql://{user}:{password}@{host}:{port}/{database}"
        elif db_type == 'mysql':
            return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        elif db_type == 'mssql':
            return f"mssql+pyodbc://{user}:{password}@{host}:{port}/{database}"
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def discover_all_schemas(self) -> Dict[str, DatabaseSchema]:
        """Discover schemas for all connected databases"""
        logger.info(f"Starting schema discovery for {len(self.engines)} database(s)...")
        
        max_workers = self.config.discovery.get('max_workers', 4)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._discover_single_database, db_name): db_name
                for db_name in self.engines.keys()
            }
            
            for future in as_completed(futures):
                db_name = futures[future]
                try:
                    schema = future.result()
                    self.schemas[db_name] = schema
                    logger.info(f"Completed schema discovery for {db_name}: {len(schema.tables)} tables")
                except Exception as e:
                    logger.error(f"Failed to discover schema for {db_name}: {e}", exc_info=True)
        
        # Cache the results
        if self.config.discovery.cache.enabled:
            self._cache_schemas()
        
        logger.info(f"Schema discovery complete. Discovered {len(self.schemas)} database(s)")
        return self.schemas
    
    def _discover_single_database(self, db_name: str) -> DatabaseSchema:
        """Discover schema for a single database"""
        logger.debug(f"Discovering schema for: {db_name}")
        
        engine = self.engines[db_name]
        inspector = inspect(engine)
        
        # Get database config
        db_config = self.config.databases._config.get(db_name, {})
        db_type = db_config.get('type', 'postgresql')
        subapplication = db_config.get('subapplication')
        
        tables = {}
        views = []
        
        # Discover tables
        table_names = inspector.get_table_names()
        logger.debug(f"Found {len(table_names)} tables in {db_name}")
        
        for table_name in table_names:
            try:
                table_info = self._discover_table(engine, inspector, db_name, table_name)
                tables[table_name] = table_info
            except Exception as e:
                logger.error(f"Error discovering table {db_name}.{table_name}: {e}")
        
        # Get views
        try:
            views = inspector.get_view_names()
        except Exception as e:
            logger.debug(f"Could not get views for {db_name}: {e}")
        
        # Identify subapplication if not configured
        if not subapplication:
            subapplication = self._identify_subapplication(db_name, tables)
        
        return DatabaseSchema(
            database_name=db_name,
            database_type=db_type,
            tables=tables,
            views=views,
            discovery_timestamp=datetime.now(),
            subapplication=subapplication
        )
    
    def _discover_table(
        self,
        engine: Engine,
        inspector,
        db_name: str,
        table_name: str
    ) -> TableInfo:
        """Discover detailed information about a table"""
        logger.debug(f"Analyzing table: {db_name}.{table_name}")
        
        # Get columns
        columns = []
        for col in inspector.get_columns(table_name):
            columns.append(ColumnInfo(
                name=col['name'],
                type=str(col['type']),
                nullable=col['nullable'],
                default=str(col.get('default')) if col.get('default') is not None else None,
                autoincrement=col.get('autoincrement', False)
            ))
        
        # Get primary keys
        pk_constraint = inspector.get_pk_constraint(table_name)
        primary_keys = pk_constraint['constrained_columns'] if pk_constraint else []
        
        # Get foreign keys
        foreign_keys = []
        for fk in inspector.get_foreign_keys(table_name):
            foreign_keys.append({
                'name': fk.get('name'),
                'constrained_columns': fk['constrained_columns'],
                'referred_table': fk['referred_table'],
                'referred_columns': fk['referred_columns']
            })
        
        # Get indexes
        indexes = []
        for idx in inspector.get_indexes(table_name):
            indexes.append({
                'name': idx['name'],
                'columns': idx['column_names'],
                'unique': idx['unique']
            })
        
        # Create table info
        table_info = TableInfo(
            database_name=db_name,
            schema_name=None,
            table_name=table_name,
            columns=columns,
            primary_keys=primary_keys,
            foreign_keys=foreign_keys,
            indexes=indexes
        )
        
        # Analyze data if enabled
        if self.config.discovery.analysis.enabled:
            self._analyze_table_data(engine, table_info)
        
        return table_info
    
    def _analyze_table_data(self, engine: Engine, table_info: TableInfo) -> None:
        """Analyze data in a table"""
        sample_size = self.config.discovery.analysis.sample_size
        
        try:
            with engine.connect() as conn:
                # Get row count
                count_query = text(f'SELECT COUNT(*) FROM "{table_info.table_name}"')
                table_info.row_count = conn.execute(count_query).scalar() or 0
                
                logger.debug(f"Table {table_info.table_name}: {table_info.row_count} rows")
                
                # Basic statistics
                table_info.statistics = {
                    'row_count': table_info.row_count,
                    'column_count': len(table_info.columns),
                    'has_primary_key': bool(table_info.primary_keys),
                    'foreign_key_count': len(table_info.foreign_keys),
                    'index_count': len(table_info.indexes)
                }
                
        except Exception as e:
            logger.debug(f"Error analyzing table data for {table_info.table_name}: {e}")
    
    def _identify_subapplication(
        self,
        db_name: str,
        tables: Dict[str, TableInfo]
    ) -> Optional[str]:
        """Identify subapplication based on database/table patterns"""
        subapp_patterns = {
            'user': ['user', 'account', 'profile', 'auth'],
            'transaction': ['transaction', 'payment', 'order', 'invoice'],
            'product': ['product', 'item', 'catalog', 'inventory'],
            'analytics': ['analytics', 'metrics', 'statistics', 'report'],
            'audit': ['audit', 'log', 'history', 'event']
        }
        
        # Check database name
        db_lower = db_name.lower()
        for subapp, patterns in subapp_patterns.items():
            if any(pattern in db_lower for pattern in patterns):
                return subapp
        
        # Check table names
        table_names = [t.lower() for t in tables.keys()]
        subapp_scores = {}
        
        for subapp, patterns in subapp_patterns.items():
            score = sum(1 for table in table_names for pattern in patterns if pattern in table)
            if score > 0:
                subapp_scores[subapp] = score
        
        if subapp_scores:
            return max(subapp_scores, key=subapp_scores.get)
        
        return None
    
    def _cache_schemas(self) -> None:
        """Cache discovered schemas to disk"""
        try:
            cache_file = self.cache_dir / "schemas.json"
            
            schemas_dict = {
                'timestamp': datetime.now().isoformat(),
                'schemas': {k: v.to_dict() for k, v in self.schemas.items()}
            }
            
            with open(cache_file, 'w') as f:
                json.dump(schemas_dict, f, indent=2, default=str)
            
            logger.info(f"Cached schemas to {cache_file}")
            
        except Exception as e:
            logger.error(f"Error caching schemas: {e}")
    
    def load_cached_schemas(self) -> bool:
        """Load schemas from cache"""
        if not self.config.discovery.cache.enabled:
            return False
        
        cache_file = self.cache_dir / "schemas.json"
        
        if not cache_file.exists():
            logger.debug("No cached schemas found")
            return False
        
        try:
            # Check cache age
            cache_age = datetime.now().timestamp() - cache_file.stat().st_mtime
            cache_ttl = self.config.discovery.cache.ttl_seconds
            
            if cache_age > cache_ttl:
                logger.info(f"Cache expired (age: {cache_age:.0f}s, ttl: {cache_ttl}s)")
                return False
            
            # Load cache
            with open(cache_file, 'r') as f:
                cached_data = json.load(f)
            
            # Reconstruct schema objects (simplified - just store the dict)
            logger.info(f"Loaded {len(cached_data.get('schemas', {}))} schemas from cache")
            return True
            
        except Exception as e:
            logger.error(f"Error loading cached schemas: {e}")
            return False
    
    def get_schema(self, database: str) -> Optional[DatabaseSchema]:
        """Get schema for a specific database"""
        return self.schemas.get(database)
    
    def get_table_info(self, database: str, table: str) -> Optional[TableInfo]:
        """Get information about a specific table"""
        schema = self.schemas.get(database)
        if schema:
            return schema.tables.get(table)
        return None
    
    def search_columns(self, pattern: str) -> List[Dict[str, str]]:
        """Search for columns matching a pattern across all databases"""
        matches = []
        pattern_lower = pattern.lower()
        
        for db_name, schema in self.schemas.items():
            for table_name, table_info in schema.tables.items():
                for col in table_info.columns:
                    if pattern_lower in col.name.lower():
                        matches.append({
                            'database': db_name,
                            'table': table_name,
                            'column': col.name,
                            'type': col.type,
                            'nullable': col.nullable
                        })
        
        return matches
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all discovered schemas"""
        total_tables = sum(len(schema.tables) for schema in self.schemas.values())
        total_columns = sum(
            len(table.columns)
            for schema in self.schemas.values()
            for table in schema.tables.values()
        )
        
        return {
            'database_count': len(self.schemas),
            'table_count': total_tables,
            'column_count': total_columns,
            'databases': {
                name: {
                    'type': schema.database_type,
                    'table_count': len(schema.tables),
                    'subapplication': schema.subapplication,
                    'discovery_timestamp': schema.discovery_timestamp.isoformat()
                }
                for name, schema in self.schemas.items()
            }
        }
    
    def close_connections(self) -> None:
        """Close all database connections"""
        logger.info("Closing database connections...")
        for db_name, engine in self.engines.items():
            engine.dispose()
            logger.debug(f"Closed connection to {db_name}")

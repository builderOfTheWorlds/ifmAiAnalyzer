"""
Database connection management with pooling and transaction support
"""
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
import yaml
from pathlib import Path

from app.logger import setup_logger
from app.models import Base

logger = setup_logger(__name__)


class DatabaseManager:
    """
    Manages database connections with connection pooling and transaction support.
    Provides context managers for safe transaction handling with rollback-all on error.
    """

    def __init__(self):
        logger.debug("Initializing DatabaseManager")

        # Load configuration
        config_path = Path(__file__).parent.parent / "config" / "config.yaml"
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        db_config = config['database']

        # Build connection string
        self.connection_string = (
            f"postgresql://{db_config['user']}:{db_config['password']}"
            # f"localhost://{db_config['user']}:{db_config['password']}"
            f"@{db_config['host']}:{db_config['port']}/{db_config['name']}"
        )

        logger.debug(f"Database connection string: postgresql://{db_config['user']}:***@{db_config['host']}:{db_config['port']}/{db_config['name']}")
        # logger.debug(f"Database connection string: localhost://{db_config['user']}:***@{db_config['host']}:{db_config['port']}/{db_config['name']}")

        # Create engine with connection pooling
        self.engine = create_engine(
            self.connection_string,
            poolclass=QueuePool,
            pool_size=db_config['pool_size'],
            max_overflow=db_config['max_overflow'],
            pool_pre_ping=db_config['pool_pre_ping'],
            pool_recycle=3600,  # Recycle connections after 1 hour to prevent stale connections
            pool_timeout=30,    # Connection timeout to prevent hanging
            echo=False,  # Set to True for SQL query logging
        )

        logger.debug(f"Database engine created with pool_size={db_config['pool_size']}, max_overflow={db_config['max_overflow']}")

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        logger.debug("Session factory created")

        # Initialize database tables
        self.init_db()

    def init_db(self):
        """
        Initialize database tables if they don't exist.
        """
        logger.debug("Initializing database tables")
        try:
            # Create all tables from models
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database tables: {e}", exc_info=True)
            raise

    @contextmanager
    def get_session(self) -> Session:
        """
        Context manager for database sessions.
        Provides automatic session cleanup.

        Usage:
            with db_manager.get_session() as session:
                # use session
                pass
        """
        session = self.SessionLocal()
        logger.debug(f"Database session created: {id(session)}")
        try:
            yield session
        finally:
            session.close()
            logger.debug(f"Database session closed: {id(session)}")

    def ensure_connection(self, session: Session, retry_count: int = 1) -> None:
        """
        Force connection test before critical database operations.
        Helps prevent 'PGRES_TUPLES_OK with no message' errors.
        Will dispose pool and retry if connection fails.
        
        Args:
            session: SQLAlchemy session to test
            retry_count: Number of retries with fresh connections
            
        Raises:
            Exception: If connection test fails after retries
        """
        for attempt in range(retry_count + 1):
            try:
                session.execute(text("SELECT 1"))
                session.commit()  # Ensure the test completes
                logger.debug(f"Connection test successful for session: {id(session)}")
                return
            except Exception as e:
                logger.warning(f"Connection test failed for session {id(session)} (attempt {attempt + 1}/{retry_count + 1}): {e}")
                session.rollback()
                
                if attempt < retry_count:
                    # Dispose all connections in the pool and get a fresh one
                    logger.info("Disposing stale connection pool and retrying...")
                    self.engine.dispose()
                    session.close()
                    session = self.SessionLocal()
                else:
                    raise

    @contextmanager
    def transaction(self) -> Session:
        """
        Context manager for database transactions with automatic rollback on error.
        Implements rollback-all semantics - if any operation fails, all changes are rolled back.
        Includes connection health check to prevent stale connection errors.

        Usage:
            with db_manager.transaction() as session:
                # perform database operations
                # auto-commits on success, auto-rolls back on error
                pass

        Raises:
            Exception: Re-raises any exception after rolling back
        """
        session = self.SessionLocal()
        logger.debug(f"Transaction started: {id(session)}")

        try:
            # Test connection before allowing operations
            self.ensure_connection(session)
            
            yield session
            session.commit()
            logger.debug(f"Transaction committed successfully: {id(session)}")

        except Exception as e:
            session.rollback()
            logger.error(f"Transaction rolled back due to error: {e}", exc_info=True)
            logger.debug(f"All changes rolled back for session: {id(session)}")
            raise

        finally:
            session.close()
            logger.debug(f"Transaction session closed: {id(session)}")

    def health_check(self) -> bool:
        """
        Check if database connection is healthy.

        Returns:
            True if database is accessible, False otherwise
        """
        logger.debug("Performing database health check")
        try:
            with self.get_session() as session:
                session.execute(text("SELECT 1"))
                logger.debug("Database health check: OK")
                return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}", exc_info=True)
            return False

    def close(self):
        """
        Close database engine and all connections.
        """
        logger.debug("Closing database engine")
        self.engine.dispose()
        logger.info("Database engine closed")


# Global database manager instance
db_manager = DatabaseManager()

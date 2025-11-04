"""Database connection and session management."""
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, pool
from sqlalchemy.orm import sessionmaker, Session, scoped_session
from sqlalchemy.pool import QueuePool
from loguru import logger

from src.config import settings
from src.database.models import Base


class Database:
    """Database connection manager."""
    
    def __init__(self):
        """Initialize database connection."""
        self.engine = None
        self.SessionLocal = None
        self._initialized = False
    
    def init(self):
        """Initialize database engine and session factory."""
        if self._initialized:
            logger.warning("Database already initialized")
            return
        
        logger.info(f"Initializing database connection to {settings.database_url}")
        
        # Create engine with connection pooling
        self.engine = create_engine(
            settings.database_url,
            poolclass=QueuePool,
            pool_size=settings.database_pool_size,
            max_overflow=settings.database_max_overflow,
            pool_pre_ping=True,  # Enable connection health checks
            pool_recycle=3600,  # Recycle connections after 1 hour
            echo=settings.debug,
            future=True,
        )
        
        # Add connection pool logging
        @event.listens_for(self.engine, "connect")
        def receive_connect(dbapi_conn, connection_record):
            logger.debug("Database connection established")
        
        @event.listens_for(self.engine, "checkout")
        def receive_checkout(dbapi_conn, connection_record, connection_proxy):
            logger.debug("Connection checked out from pool")
        
        # Create session factory
        self.SessionLocal = scoped_session(
            sessionmaker(
                autocommit=False,
                autoflush=False,
                bind=self.engine,
                expire_on_commit=False,
            )
        )
        
        self._initialized = True
        logger.info("Database initialization complete")
    
    def create_tables(self):
        """Create all database tables."""
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init() first.")
        
        logger.info("Creating database tables")
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created successfully")
    
    def drop_tables(self):
        """Drop all database tables (use with caution)."""
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init() first.")
        
        logger.warning("Dropping all database tables")
        Base.metadata.drop_all(bind=self.engine)
        logger.info("Database tables dropped")
    
    def get_session(self) -> Session:
        """Get a new database session."""
        if not self._initialized:
            raise RuntimeError("Database not initialized. Call init() first.")
        
        return self.SessionLocal()
    
    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations."""
        session = self.get_session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def close(self):
        """Close database connection and cleanup."""
        if self._initialized:
            logger.info("Closing database connections")
            self.SessionLocal.remove()
            self.engine.dispose()
            self._initialized = False
    
    def get_connection_pool_status(self) -> dict:
        """Get current connection pool status."""
        if not self._initialized or not self.engine:
            return {}
        
        pool = self.engine.pool
        return {
            "size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
            "total": pool.size() + pool.overflow(),
        }


# Global database instance
db = Database()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency function for getting database sessions.
    Usage: session = next(get_db())
    """
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()


def init_database():
    """Initialize database and create tables if needed."""
    db.init()
    
    # Create tables
    try:
        db.create_tables()
        logger.info("Database schema initialized")
    except Exception as e:
        logger.error(f"Error creating database schema: {e}")
        raise


def close_database():
    """Close database connections."""
    db.close()
    logger.info("Database connections closed")

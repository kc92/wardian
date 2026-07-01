"""
Database Connection and Session Management
Version: 1.0.0
Created: 2025-10-24

This module provides database connection, session management,
and health check utilities for the AI Game Moderator.
Enhanced with AWS Secrets Manager support for secure credential storage.
"""

import os
from typing import Generator, Optional
from contextlib import contextmanager

from sqlalchemy import create_engine, text, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

# Import Base from models
from .models import Base

# Import secrets manager
from ..config import get_secret

# ============================================================================
# CONFIGURATION
# ============================================================================

# Database URL from AWS Secrets Manager or environment variable
DATABASE_URL = get_secret(
    "DATABASE_URL",
    default="postgresql://aimod:dev_password@localhost:5432/aimod_development"
)

# Connection pool configuration (Production-ready settings)
# For development: 5-10 connections sufficient
# For production (100+ servers): 20-60 connections recommended
POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "20"))  # Increased from 5 to 20
MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "40"))  # Increased from 10 to 40
POOL_TIMEOUT = int(os.getenv("DB_POOL_TIMEOUT", "60"))  # Increased from 30 to 60
POOL_RECYCLE = int(os.getenv("DB_POOL_RECYCLE", "3600"))  # 1 hour
POOL_PRE_PING = os.getenv("DB_POOL_PRE_PING", "true").lower() == "true"

# Echo SQL statements (for debugging)
ECHO_SQL = os.getenv("DB_ECHO_SQL", "false").lower() == "true"

# ============================================================================
# ENGINE AND SESSION FACTORY
# ============================================================================

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
    pool_timeout=POOL_TIMEOUT,
    pool_recycle=POOL_RECYCLE,
    pool_pre_ping=POOL_PRE_PING,  # Verify connections before using
    echo=ECHO_SQL,
    # Additional production settings
    connect_args={
        "connect_timeout": 10,  # Connection timeout
        "options": "-c statement_timeout=30000"  # 30 second statement timeout
    }
)

# Create session factory
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# ============================================================================
# EVENT LISTENERS
# ============================================================================

@event.listens_for(Engine, "connect")
def set_postgres_params(dbapi_conn, connection_record):
    """
    Set connection parameters on connect.

    Configures:
    - statement_timeout: Kill queries running longer than 30 seconds
    - idle_in_transaction_session_timeout: Kill idle transactions after 60 seconds
    - lock_timeout: Fail queries waiting for locks longer than 10 seconds
    """
    cursor = dbapi_conn.cursor()

    # Kill long-running queries (prevents DB hogging)
    cursor.execute("SET statement_timeout = '30s'")

    # Kill idle transactions (prevents connection leaks)
    cursor.execute("SET idle_in_transaction_session_timeout = '60s'")

    # Timeout on lock waits (prevents deadlocks)
    cursor.execute("SET lock_timeout = '10s'")

    cursor.close()

    print(f"PostgreSQL connection configured with timeouts: statement=30s, idle_tx=60s, lock=10s")


# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

def get_db() -> Generator[Session, None, None]:
    """
    Dependency function for FastAPI to get database session.

    Usage in FastAPI endpoint:
        @app.get("/items")
        def read_items(db: Session = Depends(get_db)):
            items = db.query(Item).all()
            return items

    Yields:
        Session: SQLAlchemy database session

    Example:
        >>> from fastapi import Depends
        >>> @app.get("/customers")
        >>> def get_customers(db: Session = Depends(get_db)):
        >>>     return db.query(Customer).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def get_db_context():
    """
    Context manager for database session (for non-FastAPI usage).

    Usage:
        with get_db_context() as db:
            customer = db.query(Customer).first()
            print(customer)

    Yields:
        Session: SQLAlchemy database session
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_all_tables():
    """
    Create all tables in the database.
    Use this for initial setup or testing. In production, use Alembic migrations.

    Example:
        >>> create_all_tables()
    """
    Base.metadata.create_all(bind=engine)


def drop_all_tables():
    """
    Drop all tables in the database.
    WARNING: This will delete all data! Use with caution.

    Example:
        >>> drop_all_tables()
    """
    Base.metadata.drop_all(bind=engine)


# ============================================================================
# HEALTH CHECK
# ============================================================================

def check_database_connection() -> bool:
    """
    Check if database connection is healthy.

    Returns:
        bool: True if connection is healthy, False otherwise

    Example:
        >>> if check_database_connection():
        >>>     print("Database is healthy")
        >>> else:
        >>>     print("Database connection failed")
    """
    try:
        with engine.connect() as conn:
            # Execute a simple query
            result = conn.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:
        print(f"Database health check failed: {e}")
        return False


def get_database_info() -> dict:
    """
    Get database information and statistics.

    Returns:
        dict: Database information including version, connection pool stats

    Example:
        >>> info = get_database_info()
        >>> print(f"PostgreSQL version: {info['version']}")
    """
    try:
        with engine.connect() as conn:
            # Get PostgreSQL version
            version_result = conn.execute(text("SELECT version()"))
            version = version_result.scalar()

            # Get database name
            db_name_result = conn.execute(text("SELECT current_database()"))
            db_name = db_name_result.scalar()

            # Pool statistics
            pool = engine.pool
            pool_size = pool.size()
            pool_overflow = pool.overflow()
            checked_out = pool.checkedout()
            checked_in = pool.checkedin()
            total_capacity = pool_size + MAX_OVERFLOW

            pool_stats = {
                "size": pool_size,
                "checked_in": checked_in,
                "checked_out": checked_out,
                "overflow": pool_overflow,
                "total_capacity": total_capacity,
                "total_connections": pool_size + pool_overflow,
                "utilization_percent": round((checked_out / total_capacity) * 100, 2) if total_capacity > 0 else 0,
                "available": total_capacity - checked_out
            }

            # Warn if pool utilization is high
            if pool_stats["utilization_percent"] > 80:
                print(f"WARNING: High database pool utilization: {pool_stats['utilization_percent']}%")

            return {
                "version": version,
                "database": db_name,
                "url": str(engine.url).replace(engine.url.password or "", "***"),
                "pool": pool_stats,
                "healthy": True,
            }
    except Exception as e:
        return {
            "healthy": False,
            "error": str(e),
        }


def get_pool_utilization() -> float:
    """
    Get current connection pool utilization percentage.

    Returns:
        float: Utilization percentage (0-100)

    Example:
        >>> utilization = get_pool_utilization()
        >>> if utilization > 90:
        >>>     print("CRITICAL: Pool nearly exhausted!")
    """
    try:
        pool = engine.pool
        checked_out = pool.checkedout()
        total_capacity = POOL_SIZE + MAX_OVERFLOW
        return (checked_out / total_capacity) * 100 if total_capacity > 0 else 0
    except Exception:
        return -1.0  # Error state


def check_required_extensions() -> dict:
    """
    Check if required PostgreSQL extensions are installed.

    Returns:
        dict: Status of each required extension

    Example:
        >>> extensions = check_required_extensions()
        >>> if not all(extensions.values()):
        >>>     print("Missing required extensions!")
    """
    required_extensions = ["uuid-ossp", "pgcrypto", "pg_trgm", "vector"]
    extension_status = {}

    try:
        with engine.connect() as conn:
            for ext in required_extensions:
                result = conn.execute(
                    text(
                        "SELECT COUNT(*) FROM pg_extension WHERE extname = :ext"
                    ),
                    {"ext": ext}
                )
                extension_status[ext] = result.scalar() > 0
    except Exception as e:
        print(f"Error checking extensions: {e}")
        extension_status["error"] = str(e)

    return extension_status


# ============================================================================
# TRANSACTION HELPERS
# ============================================================================

@contextmanager
def transaction(session: Optional[Session] = None):
    """
    Context manager for database transactions.

    Args:
        session: Existing session to use, or None to create a new one

    Usage:
        with transaction() as db:
            customer = Customer(email="test@example.com")
            db.add(customer)
            # Automatically commits on success, rolls back on error

    Yields:
        Session: SQLAlchemy database session
    """
    own_session = session is None
    db = session or SessionLocal()

    try:
        yield db
        if own_session:
            db.commit()
    except Exception:
        if own_session:
            db.rollback()
        raise
    finally:
        if own_session:
            db.close()


# ============================================================================
# TESTING UTILITIES
# ============================================================================

def reset_database_for_testing():
    """
    Reset database for testing by dropping and recreating all tables.
    WARNING: This deletes all data! Only use in test environments.

    Example:
        >>> # In test setup
        >>> reset_database_for_testing()
    """
    if "test" not in DATABASE_URL.lower():
        raise ValueError(
            "reset_database_for_testing can only be used with test databases"
        )
    drop_all_tables()
    create_all_tables()


# ============================================================================
# EXPORTS
# ============================================================================

__all__ = [
    "engine",
    "SessionLocal",
    "get_db",
    "get_db_context",
    "create_all_tables",
    "drop_all_tables",
    "check_database_connection",
    "get_database_info",
    "check_required_extensions",
    "transaction",
    "reset_database_for_testing",
]

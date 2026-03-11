import os
import logging
from typing import Optional

import mysql.connector
from mysql.connector import pooling, Error


logger = logging.getLogger(__name__)


class DatabasePool:
    """
    Simple wrapper around mysql-connector-python connection pooling.

    Intended for a single-process WSGI container (e.g., gunicorn workers).
    """

    def __init__(
        self,
        host: str,
        user: str,
        password: str,
        database: str,
        pool_name: str = "flask_mysql_pool",
        pool_size: int = 10,
    ) -> None:
        try:
            self._pool = pooling.MySQLConnectionPool(
                pool_name=pool_name,
                pool_size=pool_size,
                pool_reset_session=True,
                host=host,
                user=user,
                password=password,
                database=database,
                autocommit=True,
            )
            logger.info("Initialized MySQL connection pool '%s'", pool_name)
        except Error as exc:
            logger.exception("Failed to initialize MySQL connection pool: %s", exc)
            raise

    def get_connection(self) -> mysql.connector.MySQLConnection:
        return self._pool.get_connection()


_pool: Optional[DatabasePool] = None


def init_db_pool() -> None:
    """
    Initialize the global connection pool from environment variables.
    Safe to call multiple times; only the first call has effect.
    """
    global _pool
    if _pool is not None:
        return

    host = os.getenv("DB_HOST")
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    database = os.getenv("DB_NAME")

    missing = [name for name, value in [
        ("DB_HOST", host),
        ("DB_USER", user),
        ("DB_PASSWORD", password),
        ("DB_NAME", database),
    ] if not value]

    if missing:
        raise RuntimeError(f"Missing required DB environment variables: {', '.join(missing)}")

    pool_size_str = os.getenv("DB_POOL_SIZE", "10")
    try:
        pool_size = int(pool_size_str)
    except ValueError:
        pool_size = 10

    logger.info(
        "Initializing DB pool: host=%s db=%s user=%s pool_size=%s",
        host,
        database,
        user,
        pool_size,
    )

    _set_pool(DatabasePool(host=host, user=user, password=password, database=database, pool_size=pool_size))


def _set_pool(pool: DatabasePool) -> None:
    global _pool
    _pool = pool


def get_connection() -> mysql.connector.MySQLConnection:
    if _pool is None:
        raise RuntimeError("Database pool not initialized. Call init_db_pool() first.")
    return _pool.get_connection()


from __future__ import annotations

import os
import ssl as ssl_lib

import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# Prevent "No module named MySQLdb" on Windows
pymysql.install_as_MySQLdb()


def connect() -> Engine | None:
    """
    Create SQLAlchemy engine for TiDB.

    - Requires env var: TIDB_URL
    - Forces TLS using PyMySQL ssl context
    """
    url = os.getenv("TIDB_URL")
    if not url:
        return None

    # If user accidentally used mysql://, convert it.
    if url.startswith("mysql://"):
        url = url.replace("mysql://", "mysql+pymysql://", 1)

    # Create a default SSL context (uses OS trusted CAs)
    ssl_ctx = ssl_lib.create_default_context()

    # Force TLS by passing ssl context to PyMySQL
    engine = create_engine(
        url,
        connect_args={"ssl": ssl_ctx},
    )
    return engine


def ping() -> bool:
    """Test TiDB connection."""
    try:
        engine = connect()
        if engine is None:
            return False
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
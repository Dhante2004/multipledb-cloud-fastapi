from __future__ import annotations

import os

import certifi
import pymysql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

# Prevent "No module named MySQLdb" on Windows
pymysql.install_as_MySQLdb()


def connect() -> Engine | None:
    """
    Create SQLAlchemy engine for TiDB using PyMySQL + TLS.

    Env:
      TIDB_URL=mysql+pymysql://user:pass@host:4000/dbname
    """
    url = os.getenv("TIDB_DSN")
    if not url:
        return None

    # If user accidentally used mysql://, convert it.
    if url.startswith("mysql://"):
        url = url.replace("mysql://", "mysql+pymysql://", 1)

    # Force TLS by providing CA cert bundle path
    ca_path = certifi.where()

    engine = create_engine(
        url,
        connect_args={
            "ssl": {
                "ca": ca_path,
            }
        },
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
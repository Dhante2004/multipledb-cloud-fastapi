import os
import psycopg2
from psycopg2.extensions import connection

def connect() -> connection | None:
    url = os.getenv("POSTGRES_URL")
    if not url:
        return None
    
    return psycopg2.connect(url)

def ping() -> bool:
    try:
        conn = connect()
        if not conn:
            return False
        
        cur = conn.cursor()
        cur.execute("SELECT 1;")
        cur.close()
        conn.close()
        return True
    except Exception:
        return False
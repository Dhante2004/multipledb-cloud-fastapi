import os
from pymongo import MongoClient
from pymongo.database import Database

def connect() -> Database | None:
    url = os.getenv("MONGODB_URI")
    if not url:
        return None
    
    client = MongoClient(url)
    db_name = url.split("/")[-1].split("?")[0]
    return client[db_name]

def ping() -> bool:
    try:
        db = connect()
        if db is None:
            return False
        
        db.command("ping")
        return True
    except Exception:
        return False
import os
from typing import Any, Optional
from neo4j import GraphDatabase

def connect() -> Optional[Any]:
    uri = os.getenv("NEO4J_URI")
    user = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")

    if not uri or not user or not password:
        return None
    
    return GraphDatabase.driver(uri, auth=(user, password))

def ping() -> bool:
    try:
        driver = connect()
        if not driver:
            return False

        with driver.session() as session:
            session.run("RETURN 1")
            driver.close()
            return True
    except Exception:
        return False 

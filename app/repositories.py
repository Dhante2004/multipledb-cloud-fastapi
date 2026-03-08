from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import text

from app.db.postgres import connect as pg_connect
from app.db.mongodb import connect as mongo_connect
from app.db.redis import connect as redis_connect
from app.db.neo4j import connect as neo4j_connect
from app.db.tidb import connect as tidb_connect


# ---------------------------
# Users (Supabase Postgres)
# ---------------------------

def _pg_init_users_table() -> None:
    conn = pg_connect()
    if not conn:
        raise HTTPException(status_code=500, detail="POSTGRES_URL is not set")

    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
              id UUID PRIMARY KEY,
              name TEXT NOT NULL,
              email TEXT NOT NULL,
              created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            """
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()


def pg_create_user(name: str, email: str) -> dict[str, Any]:
    _pg_init_users_table()
    conn = pg_connect()
    assert conn is not None

    user_id = str(uuid4())
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO users (id, name, email)
            VALUES (%s, %s, %s)
            RETURNING id::text, name, email, created_at::text;
            """,
            (user_id, name, email),
        )
        row = cur.fetchone()
        conn.commit()
        cur.close()
        return {"id": row[0], "name": row[1], "email": row[2], "created_at": row[3]}
    finally:
        conn.close()


def pg_list_users() -> list[dict[str, Any]]:
    _pg_init_users_table()
    conn = pg_connect()
    assert conn is not None

    try:
        cur = conn.cursor()
        cur.execute("SELECT id::text, name, email, created_at::text FROM users ORDER BY created_at DESC;")
        rows = cur.fetchall()
        cur.close()
        return [
            {"id": r[0], "name": r[1], "email": r[2], "created_at": r[3]}
            for r in rows
        ]
    finally:
        conn.close()


def pg_get_user(user_id: str) -> dict[str, Any] | None:
    _pg_init_users_table()
    conn = pg_connect()
    assert conn is not None

    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id::text, name, email, created_at::text FROM users WHERE id = %s;",
            (user_id,),
        )
        row = cur.fetchone()
        cur.close()
        if not row:
            return None
        return {"id": row[0], "name": row[1], "email": row[2], "created_at": row[3]}
    finally:
        conn.close()


def pg_delete_user(user_id: str) -> bool:
    _pg_init_users_table()
    conn = pg_connect()
    assert conn is not None

    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE id = %s RETURNING id;", (user_id,))
        deleted = cur.fetchone() is not None
        conn.commit()
        cur.close()
        return deleted
    finally:
        conn.close()


# ---------------------------
# Posts (MongoDB Atlas)
# ---------------------------

def mongo_create_post(user_id: str, content: str) -> dict[str, Any]:
    db = mongo_connect()
    if db is None:
        raise HTTPException(status_code=500, detail="MONGO_URL is not set")

    posts = db["posts"]
    post_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    posts.insert_one({"_id": post_id, "user_id": user_id, "content": content, "created_at": created_at})
    return {"id": post_id, "user_id": user_id, "content": content, "created_at": created_at}


def mongo_list_posts() -> list[dict[str, Any]]:
    db = mongo_connect()
    if db is None:
        raise HTTPException(status_code=500, detail="MONGO_URL is not set")

    posts = db["posts"]
    docs = posts.find({}, sort=[("created_at", -1)])

    results: list[dict[str, Any]] = []
    for d in docs:
        results.append(
            {
                "id": str(d.get("_id")),
                "user_id": d.get("user_id", ""),
                "content": d.get("content", ""),
                "created_at": d.get("created_at", ""),
            }
        )
    return results


def mongo_get_post(post_id: str) -> dict[str, Any] | None:
    db = mongo_connect()
    if db is None:
        raise HTTPException(status_code=500, detail="MONGO_URL is not set")

    posts = db["posts"]
    d = posts.find_one({"_id": post_id})
    if not d:
        return None
    return {
        "id": str(d.get("_id")),
        "user_id": d.get("user_id", ""),
        "content": d.get("content", ""),
        "created_at": d.get("created_at", ""),
    }


# ---------------------------
# Follows (Neo4j Aura)
# ---------------------------

def neo4j_create_follow(follower_id: str, following_id: str) -> dict[str, Any]:
    driver = neo4j_connect()
    if not driver:
        raise HTTPException(status_code=500, detail="Neo4j env vars are not set")

    created_at = datetime.now(timezone.utc).isoformat()

    cypher = """
    MERGE (a:User {id: $follower_id})
    MERGE (b:User {id: $following_id})
    MERGE (a)-[r:FOLLOWS]->(b)
    ON CREATE SET r.created_at = $created_at
    RETURN a.id AS follower_id, b.id AS following_id, r.created_at AS created_at
    """

    try:
        with driver.session() as session:
            record = session.run(
                cypher,
                follower_id=follower_id,
                following_id=following_id,
                created_at=created_at,
            ).single()

        if not record:
            raise HTTPException(status_code=500, detail="Failed to create follow relationship")

        return {
            "follower_id": record["follower_id"],
            "following_id": record["following_id"],
            "created_at": record["created_at"],
        }
    finally:
        driver.close()


def neo4j_get_followers(user_id: str) -> list[str]:
    driver = neo4j_connect()
    if not driver:
        raise HTTPException(status_code=500, detail="Neo4j env vars are not set")

    cypher = """
    MATCH (f:User)-[:FOLLOWS]->(u:User {id: $user_id})
    RETURN f.id AS follower_id
    ORDER BY follower_id
    """

    try:
        with driver.session() as session:
            result = session.run(cypher, user_id=user_id)
            return [r["follower_id"] for r in result]
    finally:
        driver.close()


# ---------------------------
# Likes (Upstash Redis)
# ---------------------------

def redis_like_post(post_id: str) -> int:
    client = redis_connect()
    if not client:
        raise HTTPException(status_code=503, detail="Redis is unavailable")

    key = f"likes:count:{post_id}"
    try:
        return int(client.incr(key))
    except Exception:
        raise HTTPException(status_code=503, detail="Redis is unavailable")


def redis_get_likes(post_id: str) -> int:
    client = redis_connect()
    if not client:
        raise HTTPException(status_code=503, detail="Redis is unavailable")

    key = f"likes:count:{post_id}"
    try:
        val = client.get(key)
        return int(val) if val else 0
    except Exception:
        raise HTTPException(status_code=503, detail="Redis is unavailable")


# ---------------------------
# Notifications (TiDB)
# ---------------------------

def _tidb_init_notifications_table() -> None:
    engine = tidb_connect()
    if not engine:
        raise HTTPException(status_code=500, detail="TIDB_URL is not set")

    # Simple MySQL-compatible table
    sql = """
    CREATE TABLE IF NOT EXISTS notifications (
      id VARCHAR(36) PRIMARY KEY,
      user_id VARCHAR(36) NOT NULL,
      message TEXT NOT NULL,
      created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    """

    with engine.begin() as conn:
        conn.execute(text(sql))


def tidb_create_notification(user_id: str, message: str) -> dict[str, Any]:
    _tidb_init_notifications_table()
    engine = tidb_connect()
    assert engine is not None

    notif_id = str(uuid4())

    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO notifications (id, user_id, message) VALUES (:id, :user_id, :message);"),
            {"id": notif_id, "user_id": user_id, "message": message},
        )

        row = conn.execute(
            text("SELECT id, user_id, message, created_at FROM notifications WHERE id = :id;"),
            {"id": notif_id},
        ).mappings().first()

    if not row:
        raise HTTPException(status_code=500, detail="Failed to create notification")

    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "message": row["message"],
        "created_at": str(row["created_at"]),
    }


def tidb_list_notifications() -> list[dict[str, Any]]:
    _tidb_init_notifications_table()
    engine = tidb_connect()
    assert engine is not None

    with engine.begin() as conn:
        rows = conn.execute(
            text("SELECT id, user_id, message, created_at FROM notifications ORDER BY created_at DESC;")
        ).mappings().all()

    return [
        {
            "id": r["id"],
            "user_id": r["user_id"],
            "message": r["message"],
            "created_at": str(r["created_at"]),
        }
        for r in rows
    ]
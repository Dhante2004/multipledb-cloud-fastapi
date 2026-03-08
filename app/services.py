from __future__ import annotations

from fastapi import HTTPException

from app import repositories as repo


# -------- Users --------

def create_user(name: str, email: str) -> dict:
    return repo.pg_create_user(name=name, email=email)


def list_users() -> list[dict]:
    return repo.pg_list_users()


def get_user(user_id: str) -> dict:
    user = repo.pg_get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def delete_user(user_id: str) -> dict:
    deleted = repo.pg_delete_user(user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="User not found")
    return {"deleted": True, "id": user_id}


# -------- Posts --------

def create_post(user_id: str, content: str) -> dict:
    return repo.mongo_create_post(user_id=user_id, content=content)


def list_posts() -> list[dict]:
    return repo.mongo_list_posts()


def get_post(post_id: str) -> dict:
    post = repo.mongo_get_post(post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


# -------- Follows --------

def create_follow(follower_id: str, following_id: str) -> dict:
    if follower_id == following_id:
        raise HTTPException(status_code=400, detail="You cannot follow yourself")
    return repo.neo4j_create_follow(follower_id=follower_id, following_id=following_id)


def get_followers(user_id: str) -> dict:
    followers = repo.neo4j_get_followers(user_id=user_id)
    return {"user_id": user_id, "followers": followers}


# -------- Likes --------

def like_post(post_id: str) -> dict:
    count = repo.redis_like_post(post_id)
    return {"post_id": post_id, "likes": count}


def get_likes(post_id: str) -> dict:
    count = repo.redis_get_likes(post_id)
    return {"post_id": post_id, "likes": count}


# -------- Notifications --------

def create_notification(user_id: str, message: str) -> dict:
    return repo.tidb_create_notification(user_id=user_id, message=message)


def list_notifications() -> list[dict]:
    return repo.tidb_list_notifications()
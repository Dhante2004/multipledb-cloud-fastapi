from __future__ import annotations

from fastapi import APIRouter

from app.core.response import ok
from app.schemas import (
    UserCreate,
    PostCreate,
    FollowCreate,
    NotificationCreate,
)
from app import services

router = APIRouter()


# -------- Users (Supabase Postgres) --------

@router.post("/users")
def create_user(payload: UserCreate) -> dict:
    user = services.create_user(name=payload.name, email=str(payload.email))
    return ok(user)


@router.get("/users")
def list_users() -> dict:
    users = services.list_users()
    return ok(users)


@router.get("/users/{user_id}")
def get_user(user_id: str) -> dict:
    user = services.get_user(user_id)
    return ok(user)


@router.delete("/users/{user_id}")
def delete_user(user_id: str) -> dict:
    result = services.delete_user(user_id)
    return ok(result)


# -------- Posts (MongoDB) --------

@router.post("/posts")
def create_post(payload: PostCreate) -> dict:
    post = services.create_post(user_id=payload.user_id, content=payload.content)
    return ok(post)


@router.get("/posts")
def list_posts() -> dict:
    posts = services.list_posts()
    return ok(posts)


@router.get("/posts/{post_id}")
def get_post(post_id: str) -> dict:
    post = services.get_post(post_id)
    return ok(post)


# -------- Follows (Neo4j) --------

@router.post("/follows")
def create_follow(payload: FollowCreate) -> dict:
    follow = services.create_follow(payload.follower_id, payload.following_id)
    return ok(follow)


@router.get("/users/{user_id}/followers")
def get_followers(user_id: str) -> dict:
    data = services.get_followers(user_id)
    return ok(data)


# -------- Likes (Redis) --------

@router.post("/posts/{post_id}/like")
def like_post(post_id: str) -> dict:
    data = services.like_post(post_id)
    return ok(data)


@router.get("/posts/{post_id}/likes")
def get_likes(post_id: str) -> dict:
    data = services.get_likes(post_id)
    return ok(data)


# -------- Notifications (TiDB) --------

@router.post("/notifications")
def create_notification(payload: NotificationCreate) -> dict:
    notif = services.create_notification(user_id=payload.user_id, message=payload.message)
    return ok(notif)


@router.get("/notifications")
def list_notifications() -> dict:
    notifs = services.list_notifications()
    return ok(notifs)
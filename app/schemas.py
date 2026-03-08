from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


# -------- Users (Postgres) --------

class UserCreate(BaseModel):
    name: str = Field(min_length=1)
    email: EmailStr


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    created_at: str


# -------- Posts (MongoDB) --------

class PostCreate(BaseModel):
    user_id: str = Field(min_length=1)
    content: str = Field(min_length=1)


class PostOut(BaseModel):
    id: str
    user_id: str
    content: str
    created_at: str


# -------- Follows (Neo4j) --------

class FollowCreate(BaseModel):
    follower_id: str = Field(min_length=1)
    following_id: str = Field(min_length=1)


class FollowersOut(BaseModel):
    user_id: str
    followers: list[str]


# -------- Notifications (TiDB) --------

class NotificationCreate(BaseModel):
    user_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class NotificationOut(BaseModel):
    id: str
    user_id: str
    message: str
    created_at: str
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class User(BaseModel):
    """Admin user model - no personal data stored"""
    username: str
    hashed_password: str
    role: str = "admin"
    created_at: datetime = datetime.utcnow()


class UserInDB(User):
    """User model with ID from database"""
    id: Optional[str] = None


class LoginRequest(BaseModel):
    """Login request payload"""
    username: str
    password: str


class Token(BaseModel):
    """JWT token response"""
    access_token: str
    token_type: str = "bearer"
    role: str


class TokenData(BaseModel):
    """Data stored in JWT token"""
    username: Optional[str] = None
    role: Optional[str] = None

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class EmailAddress(BaseModel):
    """Model for storing email addresses"""
    id: Optional[str] = Field(None, alias="_id")
    email: EmailStr
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}


class EmailCreate(BaseModel):
    """Request model for creating an email"""
    email: EmailStr


class EligibleAd(BaseModel):
    """Response model for eligible ads (ads with enough sessions for ML)"""
    ad_id: str
    session_count: int

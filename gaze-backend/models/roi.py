from pydantic import BaseModel, Field
from typing import List, Optional

class ROI(BaseModel):
    """Single Region of Interest"""
    name: str            # e.g., "Logo", "CTA Button", "Product"
    x: float             # Normalized 0-1 (relative to image width)
    y: float             # Normalized 0-1 (relative to image height)
    width: float         # Normalized 0-1
    height: float        # Normalized 0-1

class AdROI(BaseModel):
    """ROI configuration for an ad"""
    id: Optional[str] = Field(None, alias="_id")
    ad_id: str           # e.g., "/ads/ad.jpeg"
    rois: List[ROI] = []
    
    class Config:
        populate_by_name = True

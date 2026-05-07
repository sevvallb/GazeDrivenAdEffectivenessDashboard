from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class GazePoint(BaseModel):
    x: float
    y: float
    timestamp: float

class ScreenInfo(BaseModel):
    screen_width: int
    screen_height: int
    ad_width: float
    ad_height: float
    ad_position_x: float
    ad_position_y: float

class SessionCreate(BaseModel):
    ad_id: str
    screen_info: ScreenInfo

class ProcessSessionRequest(BaseModel):
    gaze_points: List[GazePoint]
    heatmap_image: str # Base64 encoded image

class Metrics(BaseModel):
    total_fixation_duration: float = 0.0
    avg_fixation_duration: float = 0.0
    fixation_count: int = 0
    saccade_count: int = 0
    heatmap_entropy: float = 0.0
    roi_interest_scores: dict = {}
    classification_method: str = "ivt"  # "ivt" or "cnn"
    cnn_confidence: float = 0.0  # Average CNN prediction confidence

class SessionData(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    ad_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    screen_info: ScreenInfo
    gaze_points: List[GazePoint] = []
    fixations: List[GazePoint] = []
    saccades: List[GazePoint] = []
    heatmap_image: Optional[str] = None # Stores base64 image
    metrics: Metrics = Field(default_factory=Metrics)

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}

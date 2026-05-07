from fastapi import APIRouter, HTTPException, Body
from typing import List, Dict
from models.session import SessionCreate, SessionData, GazePoint, Metrics, ProcessSessionRequest
from database.connection import get_database
from utils.gaze_processing import process_gaze_data
import uuid
from datetime import datetime

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])

@router.post("/", response_model=Dict[str, str])
async def create_session(session_data: SessionCreate):
    """Create a new session with sequential integer ID."""
    try:
        db = get_database()
        
        # Get next sequence_value
        # Using find_one_and_update for atomic increment
        counter = db.counters.find_one_and_update(
            {"_id": "session_id"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=True
        )
        
        # If upserted, it might be the first time, seq will be 1. 
        # User asked for starting from 0. 
        # If we start at 0, we can adjust logic.
        # Let's say existing seq=0 (after $inc -> 0 if default was -1? No).
        # Standard: seq starts at 1. If we want 0, we can modify.
        # Let's treat seq as the ID.
        # To strictly start at 0:
        # If upserted, seq=1. So ID=0 would need seq-1.
        
        seq_id = counter["seq"] - 1 # 1 -> 0, 2 -> 1, etc.
        
        new_session = SessionData(
            ad_id=session_data.ad_id,
            screen_info=session_data.screen_info,
            created_at=datetime.utcnow()
        )
        
        session_dict = new_session.dict(by_alias=True, exclude={"id"})
        session_dict["_id"] = str(seq_id) # Store as string "0", "1" etc. or int? String is safer for URLs usually but user asked 0.
        
        # Let's keep it as String for consistency with route param typing, but content is number
        
        result = db.sessions.insert_one(session_dict)
        return {"session_id": session_dict["_id"]}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{session_id}/process", response_model=Metrics)
async def process_session(session_id: str, request: ProcessSessionRequest):
    """
    Receive gaze points and heatmap image, process them to calculate metrics, 
    update the session, and return the metrics.
    Classification method (CNN/IVT) is determined by admin settings.
    """
    db = get_database()
    session = db.sessions.find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    screen_info_data = session.get("screen_info")
    ad_id = session.get("ad_id")
    from models.session import ScreenInfo
    screen_info = ScreenInfo(**screen_info_data)
    
    # Read admin setting for CNN usage
    settings = db.settings.find_one({"_id": "app_settings"})
    use_cnn = settings.get("use_cnn", False) if settings else False
    
    fixations, saccades, metrics = process_gaze_data(request.gaze_points, screen_info, ad_id, use_cnn=use_cnn)
    
    # Update session in DB
    update_data = {
        "gaze_points": [p.dict() for p in request.gaze_points],
        "fixations": [p.dict() for p in fixations],
        "saccades": [p.dict() for p in saccades],
        "metrics": metrics.dict(),
        "heatmap_image": request.heatmap_image,
        "processed_at": datetime.utcnow()
    }
    
    db.sessions.update_one({"_id": session_id}, {"$set": update_data})
    
    return metrics

@router.get("/{session_id}", response_model=SessionData)
async def get_session(session_id: str):
    """Get full session details."""
    db = get_database()
    session = db.sessions.find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@router.get("/{session_id}/metrics", response_model=Metrics)
async def get_session_metrics(session_id: str):
    """Get processed metrics for a session."""
    db = get_database()
    session = db.sessions.find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if "metrics" not in session:
        raise HTTPException(status_code=400, detail="Session metrics not yet calculated")
        
    return session["metrics"]

@router.get("/", response_model=List[dict])
async def list_sessions(skip: int = 0, limit: int = 50):
    """List all sessions (for admin dashboard) - returns summary only, without heavy data."""
    db = get_database()
    # Exclude heavy fields to improve performance
    # heatmap_image alone can be 1-2MB per session!
    projection = {
        "heatmap_image": 0,  # Exclude large base64 image
        "gaze_points": 0,     # Exclude raw gaze data
        "fixations": 0,       # Exclude processed fixations
        "saccades": 0         # Exclude processed saccades
    }
    sessions = list(
        db.sessions.find({}, projection)
        .sort("created_at", -1)  # Newest first
        .skip(skip)
        .limit(limit)
    )
    return sessions

@router.delete("/{session_id}", status_code=204)
async def delete_session(session_id: str):
    """Delete a session by ID."""
    db = get_database()
    result = db.sessions.delete_one({"_id": session_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")
    return

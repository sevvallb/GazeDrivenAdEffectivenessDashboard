from fastapi import APIRouter, HTTPException
from typing import List
from models.roi import ROI, AdROI
from database.connection import get_database

router = APIRouter(prefix="/api/rois", tags=["ROIs"])

def serialize_ad_roi(doc: dict) -> dict:
    """Convert MongoDB document to serializable dict."""
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc

@router.get("/{ad_id:path}", response_model=AdROI)
async def get_ad_rois(ad_id: str):
    """Get ROIs for a specific ad."""
    db = get_database()
    ad_roi = db.ad_rois.find_one({"ad_id": ad_id})
    
    if not ad_roi:
        # Return empty ROI config if not found
        return AdROI(ad_id=ad_id, rois=[])
    
    return serialize_ad_roi(ad_roi)

@router.put("/{ad_id:path}", response_model=AdROI)
async def set_ad_rois(ad_id: str, rois: List[ROI]):
    """Set/Replace ROIs for a specific ad."""
    db = get_database()
    
    ad_roi_data = {
        "ad_id": ad_id,
        "rois": [roi.dict() for roi in rois]
    }
    
    # Upsert: update if exists, insert if not
    result = db.ad_rois.update_one(
        {"ad_id": ad_id},
        {"$set": ad_roi_data},
        upsert=True
    )
    
    # Return the updated document
    updated = db.ad_rois.find_one({"ad_id": ad_id})
    return serialize_ad_roi(updated)

@router.get("/", response_model=List[AdROI])
async def list_all_ad_rois():
    """List all ads that have ROIs defined."""
    db = get_database()
    ad_rois = list(db.ad_rois.find())
    return [serialize_ad_roi(doc) for doc in ad_rois]

@router.delete("/{ad_id:path}", status_code=204)
async def delete_ad_rois(ad_id: str):
    """Delete all ROIs for a specific ad."""
    db = get_database()
    result = db.ad_rois.delete_one({"ad_id": ad_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="No ROIs found for this ad")
    return


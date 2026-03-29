from fastapi import APIRouter, HTTPException
from typing import List, Optional
from pydantic import BaseModel
from models.email import EmailAddress, EmailCreate, EligibleAd
from database.connection import get_database
from bson import ObjectId
from datetime import datetime


class GenerateReportRequest(BaseModel):
    email: str
    ad_id: str

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/eligible-ads", response_model=List[EligibleAd])
async def get_eligible_ads():
    """
    Get list of ads that have more than 30 sessions.
    These are eligible for ML-based report generation.
    """
    db = get_database()
    
    # Aggregate pipeline to count sessions per ad_id
    pipeline = [
        {"$group": {"_id": "$ad_id", "session_count": {"$sum": 1}}},
        {"$match": {"session_count": {"$gt": 30}}},
        {"$sort": {"session_count": -1}}
    ]
    
    results = list(db.sessions.aggregate(pipeline))
    
    eligible_ads = [
        EligibleAd(ad_id=result["_id"], session_count=result["session_count"])
        for result in results
    ]
    
    return eligible_ads


@router.get("/emails", response_model=List[EmailAddress])
async def get_emails():
    """Get all saved email addresses"""
    db = get_database()
    emails = list(db.emails.find().sort("created_at", -1))
    
    # Convert ObjectId to string for each email
    for email in emails:
        email["_id"] = str(email["_id"])
    
    return emails


@router.post("/emails", response_model=EmailAddress)
async def create_email(email_data: EmailCreate):
    """Save a new email address"""
    db = get_database()
    
    # Check if email already exists
    existing = db.emails.find_one({"email": email_data.email})
    if existing:
        existing["_id"] = str(existing["_id"])
        return EmailAddress(**existing)
    
    # Create new email entry
    email_doc = {
        "email": email_data.email,
        "created_at": datetime.utcnow()
    }
    
    result = db.emails.insert_one(email_doc)
    email_doc["_id"] = str(result.inserted_id)
    
    return EmailAddress(**email_doc)


@router.delete("/emails/{email_id}")
async def delete_email(email_id: str):
    """Delete an email address"""
    db = get_database()
    
    try:
        result = db.emails.delete_one({"_id": ObjectId(email_id)})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Email not found")
        return {"message": "Email deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/latest")
async def get_latest_report(ad_id: str):
    """Get the latest saved report for an ad"""
    db = get_database()
    
    report = db.reports.find_one(
        {"ad_id": ad_id},
        sort=[("created_at", -1)]
    )
    
    if not report:
        raise HTTPException(status_code=404, detail="No report found for this ad")
    
    report["_id"] = str(report["_id"])
    return {
        "ad_id": report["ad_id"],
        "report_text": report.get("report_text", ""),
        "session_count": report.get("session_count", 0),
        "created_at": report.get("created_at", "").isoformat() if report.get("created_at") else None,
        "metrics_summary": report.get("avg_metrics", {}),
        "roi_summary": report.get("avg_roi_scores", {})
    }


@router.post("/generate")
async def generate_report(request: GenerateReportRequest):
    """
    Generate an AI-based ad effectiveness report using Gemini.
    1. Aggregates all session metrics for the given ad
    2. Sends aggregated data to Gemini AI
    3. Returns the generated report text
    """
    db = get_database()
    ad_id = request.ad_id
    
    # Fetch all sessions for this ad that have metrics
    sessions = list(db.sessions.find(
        {"ad_id": ad_id, "metrics": {"$exists": True}},
        {"metrics": 1, "_id": 0}
    ))
    
    session_count = len(sessions)
    if session_count <= 30:
        raise HTTPException(
            status_code=400,
            detail=f"Ad '{ad_id}' only has {session_count} processed sessions. Minimum 31 required."
        )
    
    # Aggregate metrics - calculate averages
    total_fixation_duration = 0.0
    avg_fixation_duration = 0.0
    fixation_count = 0.0
    saccade_count = 0.0
    heatmap_entropy = 0.0
    roi_scores_sum = {}
    roi_scores_count = {}
    
    for session in sessions:
        metrics = session.get("metrics", {})
        total_fixation_duration += metrics.get("total_fixation_duration", 0)
        avg_fixation_duration += metrics.get("avg_fixation_duration", 0)
        fixation_count += metrics.get("fixation_count", 0)
        saccade_count += metrics.get("saccade_count", 0)
        heatmap_entropy += metrics.get("heatmap_entropy", 0)
        
        # Aggregate ROI scores
        roi_scores = metrics.get("roi_interest_scores", {})
        for roi_name, score in roi_scores.items():
            if roi_name not in roi_scores_sum:
                roi_scores_sum[roi_name] = 0.0
                roi_scores_count[roi_name] = 0
            roi_scores_sum[roi_name] += score
            roi_scores_count[roi_name] += 1
    
    # Calculate averages
    avg_metrics = {
        "total_fixation_duration": total_fixation_duration / session_count,
        "avg_fixation_duration": avg_fixation_duration / session_count,
        "fixation_count": fixation_count / session_count,
        "saccade_count": saccade_count / session_count,
        "heatmap_entropy": heatmap_entropy / session_count,
    }
    
    # Average ROI scores
    avg_roi_scores = {}
    for roi_name in roi_scores_sum:
        avg_roi_scores[roi_name] = roi_scores_sum[roi_name] / roi_scores_count[roi_name]
    
    # Generate report using Gemini
    try:
        from services.gemini_service import generate_ad_report
        
        report_text = generate_ad_report(
            ad_id=ad_id,
            session_count=session_count,
            avg_metrics=avg_metrics,
            roi_scores=avg_roi_scores
        )
        
        # Save report to database
        report_doc = {
            "ad_id": ad_id,
            "session_count": session_count,
            "avg_metrics": avg_metrics,
            "avg_roi_scores": avg_roi_scores,
            "report_text": report_text,
            "target_email": request.email,
            "created_at": datetime.utcnow()
        }
        db.reports.insert_one(report_doc)
        
        # Send report via email
        from services.email_service import send_report_email
        email_sent = send_report_email(request.email, ad_id, report_text)
        
        return {
            "status": "completed",
            "message": "Report generated successfully using Gemini AI.",
            "ad_id": ad_id,
            "session_count": session_count,
            "target_email": request.email,
            "report_text": report_text,
            "metrics_summary": avg_metrics,
            "roi_summary": avg_roi_scores
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate report: {str(e)}"
        )

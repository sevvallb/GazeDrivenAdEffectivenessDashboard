from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database.connection import get_database
from utils.cnn_classifier import is_model_loaded

router = APIRouter(prefix="/api/settings", tags=["Settings"])


class AppSettings(BaseModel):
    use_cnn: bool = False


class SettingsResponse(BaseModel):
    use_cnn: bool = False
    cnn_model_loaded: bool = False


@router.get("/", response_model=SettingsResponse)
async def get_settings():
    """Get current application settings."""
    db = get_database()
    settings = db.settings.find_one({"_id": "app_settings"})
    
    use_cnn = settings.get("use_cnn", False) if settings else False
    
    return SettingsResponse(
        use_cnn=use_cnn,
        cnn_model_loaded=is_model_loaded()
    )


@router.put("/", response_model=SettingsResponse)
async def update_settings(new_settings: AppSettings):
    """Update application settings (admin only)."""
    db = get_database()
    
    # CNN model must be loaded to enable it
    if new_settings.use_cnn and not is_model_loaded():
        raise HTTPException(
            status_code=400, 
            detail="CNN model yuklenemedi. ONNX dosyasini kontrol edin."
        )
    
    db.settings.update_one(
        {"_id": "app_settings"},
        {"$set": {"use_cnn": new_settings.use_cnn}},
        upsert=True
    )
    
    return SettingsResponse(
        use_cnn=new_settings.use_cnn,
        cnn_model_loaded=is_model_loaded()
    )

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.connection import connect_to_mongodb, close_mongodb_connection
from routes import auth, session, roi, report, settings
import os
from dotenv import load_dotenv

load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Gaze Dashboard API",
    description="Backend API for Gaze-Driven Ad Effectiveness Dashboard",
    version="1.0.0"
)

# CORS Configuration
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:4200")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database connection and load CNN model on startup"""
    print("🚀 Starting Gaze Dashboard API...")
    connect_to_mongodb()
    
    # Preload CNN model
    from utils.cnn_classifier import load_model
    load_model()
    
    print("✅ API ready!")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    """Close database connection on shutdown"""
    print("🛑 Shutting down...")
    close_mongodb_connection()


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    from utils.cnn_classifier import is_model_loaded
    return {
        "status": "healthy",
        "service": "Gaze Dashboard API",
        "version": "1.0.0",
        "cnn_model_loaded": is_model_loaded()
    }


# Include routers
app.include_router(auth.router)
app.include_router(session.router)
app.include_router(roi.router)
app.include_router(report.router)
app.include_router(settings.router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Gaze Dashboard API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

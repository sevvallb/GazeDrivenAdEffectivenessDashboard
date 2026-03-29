# Gaze Dashboard Backend

FastAPI backend for Gaze-Driven Ad Effectiveness Dashboard with role-based authentication.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure MongoDB Atlas:
   - Create a free cluster at https://www.mongodb.com/cloud/atlas
   - Get your connection string
   - Copy `.env.example` to `.env` and update `MONGODB_URL`

3. Run the server:
```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Default Admin Credentials

- Username: `admin`
- Password: `admin123`

**⚠️ Change these credentials after first login!**

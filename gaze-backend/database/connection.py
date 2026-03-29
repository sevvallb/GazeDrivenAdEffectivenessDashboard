from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import os
from dotenv import load_dotenv
from utils.jwt import get_password_hash

load_dotenv()

# MongoDB Configuration
MONGODB_URL = os.getenv("MONGODB_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME", "gaze_dashboard")

# Default admin credentials
DEFAULT_ADMIN_USERNAME = os.getenv("DEFAULT_ADMIN_USERNAME", "admin")
DEFAULT_ADMIN_PASSWORD = os.getenv("DEFAULT_ADMIN_PASSWORD", "admin123")

# Global database client
db_client = None
database = None


def connect_to_mongodb():
    """Connect to MongoDB Atlas"""
    global db_client, database
    
    try:
        db_client = MongoClient(MONGODB_URL)
        # Test connection
        db_client.admin.command('ping')
        database = db_client[DATABASE_NAME]
        print(f"✅ Connected to MongoDB Atlas: {DATABASE_NAME}")
        
        # Initialize default admin user
        initialize_admin_user()
        
        return database
    except ConnectionFailure as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        raise


def get_database():
    """Get database instance"""
    global database
    if database is None:
        connect_to_mongodb()
    return database


def initialize_admin_user():
    """Create default admin user if it doesn't exist"""
    global database
    
    users_collection = database["users"]
    
    # Check if admin exists
    existing_admin = users_collection.find_one({"username": DEFAULT_ADMIN_USERNAME})
    
    if not existing_admin:
        # Create default admin
        admin_user = {
            "username": DEFAULT_ADMIN_USERNAME,
            "hashed_password": get_password_hash(DEFAULT_ADMIN_PASSWORD),
            "role": "admin",
            "created_at": None  # Will be set by MongoDB
        }
        users_collection.insert_one(admin_user)
        print(f"✅ Default admin user created: {DEFAULT_ADMIN_USERNAME}")
    else:
        print(f"ℹ️ Admin user already exists: {DEFAULT_ADMIN_USERNAME}")


def close_mongodb_connection():
    """Close MongoDB connection"""
    global db_client
    if db_client:
        db_client.close()
        print("✅ MongoDB connection closed")

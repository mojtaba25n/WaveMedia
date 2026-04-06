from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'royah_dashboard')

client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

# Collections
users_collection = db['users']
projects_collection = db['projects']
maintenance_collection = db['maintenance']
sales_collection = db['sales']
finance_collection = db['finance']
hr_collection = db['hr_employees']
safety_collection = db['safety']
lowvoltage_collection = db['lowvoltage']
audit_logs_collection = db['audit_logs']

async def init_db():
    """Initialize database with indexes"""
    # Create indexes for better performance
    await users_collection.create_index('username', unique=True)
    await users_collection.create_index('email', unique=True)
    await projects_collection.create_index('created_at')
    await audit_logs_collection.create_index('timestamp')
    await audit_logs_collection.create_index('user_id')
    print("✅ Database indexes created")

async def close_db():
    """Close database connection"""
    client.close()
    print("✅ Database connection closed")

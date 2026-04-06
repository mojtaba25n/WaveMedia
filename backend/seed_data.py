"""
Script to create initial admin user and seed data
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent))

from models import User, UserRole, Permission
from auth import get_password_hash

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

async def create_admin_user():
    """Create default admin user"""
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db_name = os.environ.get('DB_NAME', 'royah_dashboard')
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    # Check if admin exists
    existing = await db.users.find_one({"username": "admin"})
    if existing:
        print("⚠️  Admin user already exists")
        client.close()
        return
    
    # Create admin user
    admin = User(
        username="admin",
        email="admin@royahvision.com",
        full_name="مدير النظام",
        hashed_password=get_password_hash("admin123"),
        role=UserRole.ADMIN,
        department="الإدارة العليا",
        is_active=True,
        permissions=[Permission.READ, Permission.WRITE, Permission.DELETE, Permission.ADMIN]
    )
    
    admin_doc = admin.model_dump()
    admin_doc['created_at'] = admin_doc['created_at'].isoformat()
    admin_doc['updated_at'] = admin_doc['updated_at'].isoformat()
    if admin_doc.get('last_login'):
        admin_doc['last_login'] = admin_doc['last_login'].isoformat()
    if admin_doc.get('password_changed_at'):
        admin_doc['password_changed_at'] = admin_doc['password_changed_at'].isoformat()
    
    await db.users.insert_one(admin_doc)
    print("✅ Admin user created successfully!")
    print("   Username: admin")
    print("   Password: admin123")
    print("   ⚠️  Please change the password after first login!")
    
    # Create other department users
    departments = [
        ("executive", "الإدارة التنفيذية", UserRole.EXECUTIVE),
        ("projects", "إدارة المشاريع", UserRole.PROJECTS),
        ("lowvoltage", "التيار الخفيف", UserRole.LOWVOLTAGE),
        ("maintenance", "إدارة الصيانة", UserRole.MAINTENANCE),
        ("sales", "إدارة المبيعات", UserRole.SALES),
        ("safety", "إدارة السلامة", UserRole.SAFETY),
        ("finance", "الإدارة المالية", UserRole.FINANCE),
        ("hr", "الموارد البشرية", UserRole.HR),
    ]
    
    for username, dept_ar, role in departments:
        existing = await db.users.find_one({"username": username})
        if not existing:
            user = User(
                username=username,
                email=f"{username}@royahvision.com",
                full_name=f"مدير {dept_ar}",
                hashed_password=get_password_hash("password123"),
                role=role,
                department=dept_ar,
                is_active=True,
                permissions=[Permission.READ, Permission.WRITE]
            )
            
            user_doc = user.model_dump()
            user_doc['created_at'] = user_doc['created_at'].isoformat()
            user_doc['updated_at'] = user_doc['updated_at'].isoformat()
            if user_doc.get('last_login'):
                user_doc['last_login'] = user_doc['last_login'].isoformat()
            if user_doc.get('password_changed_at'):
                user_doc['password_changed_at'] = user_doc['password_changed_at'].isoformat()
            
            await db.users.insert_one(user_doc)
            print(f"✅ User '{username}' created (password: password123)")
    
    client.close()
    print("\n🎉 Database seeded successfully!")
    print("\n📝 Test Credentials:")
    print("=" * 50)
    print("Admin:      username: admin      | password: admin123")
    print("Executive:  username: executive  | password: password123")
    print("Projects:   username: projects   | password: password123")
    print("=" * 50)

if __name__ == "__main__":
    asyncio.run(create_admin_user())

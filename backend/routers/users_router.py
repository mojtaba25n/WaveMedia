from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from datetime import datetime

from models import (
    User, UserCreate, UserResponse, UserUpdate,
    AuditLogCreate, AuditAction
)
from auth import (
    get_current_active_user,
    require_admin,
    get_password_hash
)
from database import users_collection, audit_logs_collection

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", response_model=List[UserResponse])
async def get_all_users(current_user: User = Depends(require_admin)):
    """الحصول على جميع المستخدمين (Admin only)"""
    users = await users_collection.find({}, {"_id": 0, "hashed_password": 0}).to_list(1000)
    
    # Convert ISO strings to datetime
    for user in users:
        for field in ['created_at', 'updated_at', 'last_login', 'password_changed_at']:
            if field in user and isinstance(user[field], str):
                user[field] = datetime.fromisoformat(user[field])
    
    return [UserResponse(**user) for user in users]

@router.post("/", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    current_user: User = Depends(require_admin)
):
    """إنشاء مستخدم جديد (Admin only)"""
    # Check if username or email already exists
    existing = await users_collection.find_one({
        "$or": [
            {"username": user_data.username},
            {"email": user_data.email}
        ]
    })
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="اسم المستخدم أو البريد الإلكتروني مستخدم بالفعل"
        )
    
    # Hash password
    hashed_password = get_password_hash(user_data.password)
    
    # Create user
    user_dict = user_data.model_dump(exclude={"password"})
    user = User(**user_dict, hashed_password=hashed_password)
    
    # Convert datetime to ISO string for MongoDB
    user_doc = user.model_dump()
    user_doc['created_at'] = user_doc['created_at'].isoformat()
    user_doc['updated_at'] = user_doc['updated_at'].isoformat()
    if user_doc.get('last_login'):
        user_doc['last_login'] = user_doc['last_login'].isoformat()
    if user_doc.get('password_changed_at'):
        user_doc['password_changed_at'] = user_doc['password_changed_at'].isoformat()
    
    await users_collection.insert_one(user_doc)
    
    # Log the action
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.CREATE,
        resource_type="user",
        resource_id=user.id,
        changes={"created": user_data.username}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return UserResponse(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        department=user.department,
        is_active=user.is_active,
        permissions=user.permissions,
        created_at=user.created_at,
        last_login=user.last_login
    )

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """الحصول على مستخدم محدد"""
    # Users can view their own info, admins can view anyone
    if user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ليس لديك صلاحية لعرض هذا المستخدم"
        )
    
    user_dict = await users_collection.find_one({"id": user_id}, {"_id": 0, "hashed_password": 0})
    if not user_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المستخدم غير موجود"
        )
    
    # Convert ISO strings
    for field in ['created_at', 'updated_at', 'last_login', 'password_changed_at']:
        if field in user_dict and isinstance(user_dict[field], str):
            user_dict[field] = datetime.fromisoformat(user_dict[field])
    
    return UserResponse(**user_dict)

@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_user: User = Depends(require_admin)
):
    """تحديث مستخدم (Admin only)"""
    user_dict = await users_collection.find_one({"id": user_id}, {"_id": 0})
    if not user_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المستخدم غير موجود"
        )
    
    # Prepare update data
    update_data = user_update.model_dump(exclude_unset=True)
    if update_data:
        update_data['updated_at'] = datetime.utcnow().isoformat()
        
        await users_collection.update_one(
            {"id": user_id},
            {"$set": update_data}
        )
        
        # Log the action
        audit_log = AuditLogCreate(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action=AuditAction.UPDATE,
            resource_type="user",
            resource_id=user_id,
            changes=update_data
        )
        await audit_logs_collection.insert_one(audit_log.model_dump())
    
    # Get updated user
    updated_user = await users_collection.find_one({"id": user_id}, {"_id": 0, "hashed_password": 0})
    
    # Convert ISO strings
    for field in ['created_at', 'updated_at', 'last_login', 'password_changed_at']:
        if field in updated_user and isinstance(updated_user[field], str):
            updated_user[field] = datetime.fromisoformat(updated_user[field])
    
    return UserResponse(**updated_user)

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_user: User = Depends(require_admin)
):
    """حذف مستخدم (Admin only)"""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="لا يمكنك حذف حسابك الخاص"
        )
    
    user_dict = await users_collection.find_one({"id": user_id}, {"_id": 0})
    if not user_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المستخدم غير موجود"
        )
    
    await users_collection.delete_one({"id": user_id})
    
    # Log the action
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.DELETE,
        resource_type="user",
        resource_id=user_id,
        changes={"deleted": user_dict.get('username')}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return {"message": "تم حذف المستخدم بنجاح"}

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import timedelta, datetime
from typing import Dict

from models import LoginRequest, Token, UserResponse, PasswordChange, PasswordReset, User, AuditLogCreate, AuditAction
from auth import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
    verify_password,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from database import users_collection, audit_logs_collection

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest):
    """تسجيل الدخول"""
    user = await authenticate_user(login_data.username, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="اسم المستخدم أو كلمة المرور غير صحيحة",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Update last login
    await users_collection.update_one(
        {"id": user.id},
        {"$set": {"last_login": datetime.utcnow().isoformat()}}
    )
    
    # Log the login
    audit_log = AuditLogCreate(
        user_id=user.id,
        user_name=user.full_name,
        action=AuditAction.LOGIN,
        resource_type="auth",
        changes={"action": "user_login"}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    # Create access token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.id}, expires_delta=access_token_expires
    )
    
    user_response = UserResponse(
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
    
    return Token(access_token=access_token, user=user_response)

@router.post("/logout")
async def logout(current_user: User = Depends(get_current_active_user)):
    """تسجيل الخروج"""
    # Log the logout
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.LOGOUT,
        resource_type="auth",
        changes={"action": "user_logout"}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return {"message": "تم تسجيل الخروج بنجاح"}

@router.post("/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user: User = Depends(get_current_active_user)
):
    """تغيير كلمة المرور"""
    # Verify old password
    if not verify_password(password_data.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="كلمة المرور القديمة غير صحيحة"
        )
    
    # Hash new password
    hashed_password = get_password_hash(password_data.new_password)
    
    # Update password
    await users_collection.update_one(
        {"id": current_user.id},
        {
            "$set": {
                "hashed_password": hashed_password,
                "password_changed_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }
        }
    )
    
    # Log the change
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.UPDATE,
        resource_type="user",
        resource_id=current_user.id,
        changes={"action": "password_changed"}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return {"message": "تم تغيير كلمة المرور بنجاح"}

@router.post("/reset-password")
async def reset_password(reset_data: PasswordReset):
    """إعادة تعيين كلمة المرور (يرسل رابط للبريد الإلكتروني)"""
    user_dict = await users_collection.find_one({"email": reset_data.email}, {"_id": 0})
    if not user_dict:
        # Don't reveal if email exists
        return {"message": "إذا كان البريد الإلكتروني مسجلاً، سيتم إرسال رابط إعادة التعيين"}
    
    # In a real app, you would:
    # 1. Generate a reset token
    # 2. Send email with reset link
    # 3. Store token in DB with expiration
    
    # For now, just log it
    user = User(**user_dict)
    audit_log = AuditLogCreate(
        user_id=user.id,
        user_name=user.full_name,
        action=AuditAction.UPDATE,
        resource_type="auth",
        changes={"action": "password_reset_requested"}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return {"message": "إذا كان البريد الإلكتروني مسجلاً، سيتم إرسال رابط إعادة التعيين"}

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_active_user)):
    """الحصول على معلومات المستخدم الحالي"""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        full_name=current_user.full_name,
        role=current_user.role,
        department=current_user.department,
        is_active=current_user.is_active,
        permissions=current_user.permissions,
        created_at=current_user.created_at,
        last_login=current_user.last_login
    )

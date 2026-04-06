from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from datetime import datetime

from models import AuditLog, User
from auth import get_current_active_user, require_admin
from database import audit_logs_collection

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])

@router.get("/", response_model=List[AuditLog])
async def get_audit_logs(
    user_id: Optional[str] = None,
    resource_type: Optional[str] = None,
    action: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(require_admin)
):
    """الحصول على سجل التغييرات (Admin only)"""
    query = {}
    if user_id:
        query["user_id"] = user_id
    if resource_type:
        query["resource_type"] = resource_type
    if action:
        query["action"] = action
    
    logs = await audit_logs_collection.find(
        query, 
        {"_id": 0}
    ).sort("timestamp", -1).skip(skip).limit(limit).to_list(limit)
    
    # Convert ISO strings to datetime
    for log in logs:
        if 'timestamp' in log and isinstance(log['timestamp'], str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return [AuditLog(**log) for log in logs]

@router.get("/resource/{resource_type}/{resource_id}", response_model=List[AuditLog])
async def get_resource_audit_logs(
    resource_type: str,
    resource_id: str,
    current_user: User = Depends(require_admin)
):
    """الحصول على سجل التغييرات لمورد محدد"""
    logs = await audit_logs_collection.find(
        {
            "resource_type": resource_type,
            "resource_id": resource_id
        },
        {"_id": 0}
    ).sort("timestamp", -1).to_list(1000)
    
    # Convert ISO strings
    for log in logs:
        if 'timestamp' in log and isinstance(log['timestamp'], str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return [AuditLog(**log) for log in logs]

@router.get("/user/{user_id}", response_model=List[AuditLog])
async def get_user_audit_logs(
    user_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(require_admin)
):
    """الحصول على سجل نشاط مستخدم محدد"""
    logs = await audit_logs_collection.find(
        {"user_id": user_id},
        {"_id": 0}
    ).sort("timestamp", -1).skip(skip).limit(limit).to_list(limit)
    
    # Convert ISO strings
    for log in logs:
        if 'timestamp' in log and isinstance(log['timestamp'], str):
            log['timestamp'] = datetime.fromisoformat(log['timestamp'])
    
    return [AuditLog(**log) for log in logs]

@router.get("/stats/summary")
async def get_audit_stats(current_user: User = Depends(require_admin)):
    """إحصائيات سجل التغييرات"""
    logs = await audit_logs_collection.find({}, {"_id": 0}).to_list(10000)
    
    total = len(logs)
    by_action = {}
    by_resource = {}
    by_user = {}
    
    for log in logs:
        action = log.get('action', 'unknown')
        resource = log.get('resource_type', 'unknown')
        user = log.get('user_name', 'unknown')
        
        by_action[action] = by_action.get(action, 0) + 1
        by_resource[resource] = by_resource.get(resource, 0) + 1
        by_user[user] = by_user.get(user, 0) + 1
    
    return {
        "total_logs": total,
        "by_action": by_action,
        "by_resource_type": by_resource,
        "by_user": by_user
    }

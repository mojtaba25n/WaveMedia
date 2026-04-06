from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from datetime import datetime

from models import (
    Project, ProjectCreate, ProjectUpdate,
    User, AuditLogCreate, AuditAction, Permission
)
from auth import get_current_active_user, require_permission
from database import projects_collection, audit_logs_collection

router = APIRouter(prefix="/projects", tags=["Projects"])

@router.get("/", response_model=List[Project])
async def get_all_projects(
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    current_user: User = Depends(get_current_active_user)
):
    """الحصول على جميع المشاريع"""
    query = {}
    if status:
        query["status"] = status
    
    projects = await projects_collection.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    
    # Convert ISO strings to datetime
    for project in projects:
        for field in ['created_at', 'updated_at', 'start_date', 'end_date']:
            if field in project and isinstance(project[field], str):
                project[field] = datetime.fromisoformat(project[field])
    
    return [Project(**proj) for proj in projects]

@router.post("/", response_model=Project)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(require_permission(Permission.WRITE))
):
    """إنشاء مشروع جديد"""
    project = Project(
        **project_data.model_dump(),
        created_by=current_user.id
    )
    
    # Convert datetime to ISO string for MongoDB
    project_doc = project.model_dump()
    project_doc['created_at'] = project_doc['created_at'].isoformat()
    project_doc['updated_at'] = project_doc['updated_at'].isoformat()
    if project_doc.get('start_date'):
        project_doc['start_date'] = project_doc['start_date'].isoformat()
    if project_doc.get('end_date'):
        project_doc['end_date'] = project_doc['end_date'].isoformat()
    
    await projects_collection.insert_one(project_doc)
    
    # Log the action
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.CREATE,
        resource_type="project",
        resource_id=project.id,
        changes={"created": project_data.name}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return project

@router.get("/{project_id}", response_model=Project)
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """الحصول على مشروع محدد"""
    project_dict = await projects_collection.find_one({"id": project_id}, {"_id": 0})
    if not project_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المشروع غير موجود"
        )
    
    # Convert ISO strings
    for field in ['created_at', 'updated_at', 'start_date', 'end_date']:
        if field in project_dict and isinstance(project_dict[field], str):
            project_dict[field] = datetime.fromisoformat(project_dict[field])
    
    return Project(**project_dict)

@router.patch("/{project_id}", response_model=Project)
async def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    current_user: User = Depends(require_permission(Permission.WRITE))
):
    """تحديث مشروع"""
    project_dict = await projects_collection.find_one({"id": project_id}, {"_id": 0})
    if not project_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المشروع غير موجود"
        )
    
    # Prepare update data
    update_data = project_update.model_dump(exclude_unset=True)
    if update_data:
        update_data['updated_at'] = datetime.utcnow().isoformat()
        update_data['updated_by'] = current_user.id
        
        # Convert datetime fields
        for field in ['start_date', 'end_date']:
            if field in update_data and update_data[field]:
                if isinstance(update_data[field], datetime):
                    update_data[field] = update_data[field].isoformat()
        
        await projects_collection.update_one(
            {"id": project_id},
            {"$set": update_data}
        )
        
        # Log the action
        audit_log = AuditLogCreate(
            user_id=current_user.id,
            user_name=current_user.full_name,
            action=AuditAction.UPDATE,
            resource_type="project",
            resource_id=project_id,
            changes=update_data
        )
        await audit_logs_collection.insert_one(audit_log.model_dump())
    
    # Get updated project
    updated_project = await projects_collection.find_one({"id": project_id}, {"_id": 0})
    
    # Convert ISO strings
    for field in ['created_at', 'updated_at', 'start_date', 'end_date']:
        if field in updated_project and isinstance(updated_project[field], str):
            updated_project[field] = datetime.fromisoformat(updated_project[field])
    
    return Project(**updated_project)

@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: User = Depends(require_permission(Permission.DELETE))
):
    """حذف مشروع"""
    project_dict = await projects_collection.find_one({"id": project_id}, {"_id": 0})
    if not project_dict:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="المشروع غير موجود"
        )
    
    await projects_collection.delete_one({"id": project_id})
    
    # Log the action
    audit_log = AuditLogCreate(
        user_id=current_user.id,
        user_name=current_user.full_name,
        action=AuditAction.DELETE,
        resource_type="project",
        resource_id=project_id,
        changes={"deleted": project_dict.get('name')}
    )
    await audit_logs_collection.insert_one(audit_log.model_dump())
    
    return {"message": "تم حذف المشروع بنجاح"}

@router.get("/stats/summary")
async def get_projects_stats(current_user: User = Depends(get_current_active_user)):
    """إحصائيات المشاريع"""
    projects = await projects_collection.find({}, {"_id": 0}).to_list(1000)
    
    total = len(projects)
    in_progress = sum(1 for p in projects if p.get('status') == 'قيد التنفيذ')
    delayed = sum(1 for p in projects if p.get('status') == 'متأخر')
    at_risk = sum(1 for p in projects if p.get('status') == 'في خطر')
    completed = sum(1 for p in projects if p.get('status') == 'مكتمل')
    
    total_value = sum(p.get('value', 0) for p in projects)
    total_cost = sum(p.get('actual_cost', 0) for p in projects)
    
    return {
        "total": total,
        "in_progress": in_progress,
        "delayed": delayed,
        "at_risk": at_risk,
        "completed": completed,
        "total_value": total_value,
        "total_cost": total_cost,
        "profit": total_value - total_cost
    }

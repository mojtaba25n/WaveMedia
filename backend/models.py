from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import uuid

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    EXECUTIVE = "executive"
    PROJECTS = "projects"
    LOWVOLTAGE = "lowvoltage"
    MAINTENANCE = "maintenance"
    SALES = "sales"
    SAFETY = "safety"
    FINANCE = "finance"
    HR = "hr"

class Permission(str, Enum):
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"

class ProjectStatus(str, Enum):
    IN_PROGRESS = "قيد التنفيذ"
    DELAYED = "متأخر"
    AT_RISK = "في خطر"
    COMPLETED = "مكتمل"
    UNDER_PROCESS = "تحت الإجراء"

class RiskLevel(str, Enum):
    LOW = "منخفض"
    MEDIUM = "متوسط"
    HIGH = "عالٍ"

# Base Models
class TimestampModel(BaseModel):
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

# User Models
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str
    role: UserRole
    department: Optional[str] = None
    is_active: bool = True
    permissions: List[Permission] = [Permission.READ]

class UserCreate(UserBase):
    password: str

class User(UserBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    hashed_password: str
    last_login: Optional[datetime] = None
    password_changed_at: Optional[datetime] = None

class UserResponse(UserBase):
    id: str
    created_at: datetime
    last_login: Optional[datetime] = None

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None
    permissions: Optional[List[Permission]] = None

# Project Models
class ProjectBase(BaseModel):
    name: str
    client: str
    manager: Optional[str] = None
    value: float
    actual_cost: Optional[float] = 0
    status: ProjectStatus = ProjectStatus.IN_PROGRESS
    risk_level: RiskLevel = RiskLevel.LOW
    progress_actual: float = 0
    progress_planned: float = 0
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    notes: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class Project(ProjectBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    client: Optional[str] = None
    manager: Optional[str] = None
    value: Optional[float] = None
    actual_cost: Optional[float] = None
    status: Optional[ProjectStatus] = None
    risk_level: Optional[RiskLevel] = None
    progress_actual: Optional[float] = None
    progress_planned: Optional[float] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    notes: Optional[str] = None

# Maintenance Models
class MaintenanceBase(BaseModel):
    contract_name: str
    client: str
    contract_value: float
    start_date: datetime
    end_date: datetime
    status: str
    visits_planned: int
    visits_completed: int
    notes: Optional[str] = None

class MaintenanceCreate(MaintenanceBase):
    pass

class Maintenance(MaintenanceBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# Sales Models
class SalesBase(BaseModel):
    opportunity_name: str
    client: str
    estimated_value: float
    status: str  # معتمدة، قيد التفاوض، مُرسَلة، مرفوضة
    probability: float = 0
    expected_close_date: Optional[datetime] = None
    sales_rep: str
    notes: Optional[str] = None

class SalesCreate(SalesBase):
    pass

class Sales(SalesBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# Finance Models
class FinanceBase(BaseModel):
    transaction_type: str  # إيراد، منصرف
    category: str
    amount: float
    description: str
    date: datetime
    project_id: Optional[str] = None
    approved: bool = False
    notes: Optional[str] = None

class FinanceCreate(FinanceBase):
    pass

class Finance(FinanceBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# HR Models
class HREmployeeBase(BaseModel):
    name: str
    department: str
    title: str
    nationality: str
    sponsor: str  # على الكفالة، خارج الكفالة
    job_type: str  # مهندس، فني، إداري، أخرى
    certificates: List[str] = []
    training_hours: int = 0
    rating: str
    attendance_rate: float = 0
    warnings: int = 0
    years_of_service: int = 0
    salary: Optional[float] = None
    hire_date: Optional[datetime] = None
    notes: Optional[str] = None

class HREmployeeCreate(HREmployeeBase):
    pass

class HREmployee(HREmployeeBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# Safety Models
class SafetyBase(BaseModel):
    incident_type: str
    severity: str  # منخفض، متوسط، عالٍ
    date: datetime
    location: str
    description: str
    corrective_action: Optional[str] = None
    status: str  # مفتوح، قيد المعالجة، مغلق
    responsible_person: str
    notes: Optional[str] = None

class SafetyCreate(SafetyBase):
    pass

class Safety(SafetyBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# Low Voltage Models
class LowVoltageBase(BaseModel):
    system_name: str
    client: str
    system_type: str  # CCTV، Access Control، Fire Alarm، etc.
    installation_date: Optional[datetime] = None
    maintenance_schedule: str
    status: str
    last_maintenance: Optional[datetime] = None
    next_maintenance: Optional[datetime] = None
    notes: Optional[str] = None

class LowVoltageCreate(LowVoltageBase):
    pass

class LowVoltage(LowVoltageBase, TimestampModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_by: str
    updated_by: Optional[str] = None

# Audit Log Models
class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"

class AuditLogBase(BaseModel):
    user_id: str
    user_name: str
    action: AuditAction
    resource_type: str  # projects, users, maintenance, etc.
    resource_id: Optional[str] = None
    changes: Optional[Dict[str, Any]] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

class AuditLogCreate(AuditLogBase):
    pass

class AuditLog(AuditLogBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Auth Models
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class TokenData(BaseModel):
    user_id: Optional[str] = None

class LoginRequest(BaseModel):
    username: str
    password: str

class PasswordChange(BaseModel):
    old_password: str
    new_password: str

class PasswordReset(BaseModel):
    email: EmailStr

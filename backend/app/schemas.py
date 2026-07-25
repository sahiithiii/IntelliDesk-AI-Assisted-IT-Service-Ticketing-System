import datetime as dt
from typing import Optional, List
from pydantic import BaseModel, EmailStr, ConfigDict
from app.models import RoleEnum, CategoryEnum, PriorityEnum, StatusEnum


# ---------- Auth ----------
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: RoleEnum = RoleEnum.employee
    queue: Optional[CategoryEnum] = None
    is_senior: bool = False


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role: RoleEnum
    queue: Optional[CategoryEnum] = None
    is_senior: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


# ---------- Tickets ----------
class TicketCreate(BaseModel):
    subject: str
    description: str
    attachment_path: Optional[str] = None


class TicketUpdate(BaseModel):
    status: Optional[StatusEnum] = None
    resolution_notes: Optional[str] = None
    assigned_to: Optional[int] = None
    category: Optional[CategoryEnum] = None
    priority: Optional[PriorityEnum] = None


class TicketHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    field_changed: str
    old_value: Optional[str]
    new_value: Optional[str]
    timestamp: dt.datetime
    changed_by: Optional[int]


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    subject: str
    description: str
    attachment_path: Optional[str]
    category: CategoryEnum
    priority: PriorityEnum
    status: StatusEnum
    predicted_category: Optional[CategoryEnum]
    predicted_priority: Optional[PriorityEnum]
    classification_confidence: Optional[float]
    category_overridden: bool
    resolution_notes: Optional[str]
    submitted_by: int
    assigned_to: Optional[int]
    sla_target_hours: Optional[float]
    sla_breached: bool
    escalated: bool
    created_at: dt.datetime
    updated_at: dt.datetime
    resolved_at: Optional[dt.datetime]


class TicketDetailOut(TicketOut):
    history: List[TicketHistoryOut] = []
    similar_tickets: List["SimilarTicket"] = []
    kb_suggestion: Optional[str] = None


class SimilarTicket(BaseModel):
    id: int
    subject: str
    similarity: float
    resolution_notes: Optional[str] = None


# ---------- Analytics ----------
class CategoryCount(BaseModel):
    category: str
    count: int


class AgentWorkload(BaseModel):
    agent_id: int
    agent_name: str
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int


class AnalyticsOut(BaseModel):
    total_tickets: int
    by_category: List[CategoryCount]
    by_priority: List[CategoryCount]
    by_status: List[CategoryCount]
    avg_resolution_hours: Optional[float]
    sla_compliance_pct: Optional[float]
    breached_count: int
    agent_workload: List[AgentWorkload]


TicketDetailOut.model_rebuild()

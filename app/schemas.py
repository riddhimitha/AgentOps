from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class TicketCategory(str, Enum):
    NETWORK = "Network"
    VPN = "VPN"
    HARDWARE = "Hardware"
    SOFTWARE = "Software"
    ACCESS = "Access"
    OTHER = "Other"


class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(str, Enum):
    OPEN = "open"
    CLASSIFIED = "classified"
    INVESTIGATING = "investigating"
    RESOLUTION_PROPOSED = "resolution_proposed"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    RESOLVED = "resolved"
    CLOSED = "closed"


class ApprovalAction(str, Enum):
    APPROVE = "approve"
    REJECT = "reject"


class TicketCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    employee_email: Optional[str] = None


class TicketResponse(BaseModel):
    id: int
    ticket_id: str
    title: str
    description: str
    employee_email: Optional[str]
    category: Optional[TicketCategory]
    priority: Optional[TicketPriority]
    status: TicketStatus
    classification_reasoning: Optional[str]
    investigation_findings: Optional[str]
    resolution_steps: Optional[str]
    resolution_summary: Optional[str]
    requires_approval: bool
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime]

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    id: int
    step: str
    actor: str
    action: str
    details: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ApprovalCreate(BaseModel):
    action: ApprovalAction
    approver: str
    reason: Optional[str] = None


class ApprovalResponse(BaseModel):
    id: int
    action: ApprovalAction
    approver: str
    reason: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkflowState(BaseModel):
    ticket_id: str
    title: str
    description: str
    employee_email: Optional[str] = None
    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None
    status: TicketStatus = TicketStatus.OPEN
    classification_reasoning: Optional[str] = None
    retrieved_docs: List[str] = []
    investigation_findings: Optional[str] = None
    resolution_steps: Optional[str] = None
    resolution_summary: Optional[str] = None
    requires_approval: bool = False
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    resolution_status: Optional[str] = None
    error: Optional[str] = None
    current_step: str = "intake"
    audit_trail: List[dict] = []

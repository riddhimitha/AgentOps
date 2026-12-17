"""FastAPI application for AgentOps."""

import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import Approval, ApprovalAction, AuditLog, Ticket, TicketCategory, TicketPriority, TicketStatus
from app.schemas import (
    ApprovalCreate,
    ApprovalResponse,
    AuditLogResponse,
    TicketCreate,
    TicketResponse,
)
from app.agents.workflow import AgentState, workflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agentops")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    yield


app = FastAPI(
    title="AgentOps",
    description="AI-Powered IT Support and Incident Resolution Agent",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ApproveRequest(BaseModel):
    action: ApprovalAction
    approver: str
    reason: Optional[str] = None


class IngestRequest(BaseModel):
    source: str
    content: str


def _build_agent_state(ticket: Ticket) -> AgentState:
    return AgentState(
        ticket_id=ticket.ticket_id,
        title=ticket.title,
        description=ticket.description,
        employee_email=ticket.employee_email,
        category=ticket.category.value if ticket.category else None,
        priority=ticket.priority.value if ticket.priority else None,
        status=ticket.status.value,
        classification_reasoning=ticket.classification_reasoning,
        retrieved_docs=[],
        investigation_findings=ticket.investigation_findings,
        resolution_steps=ticket.resolution_steps,
        resolution_summary=ticket.resolution_summary,
        requires_approval=ticket.requires_approval,
        approved_by=ticket.approved_by,
        approved_at=ticket.approved_at.isoformat() if ticket.approved_at else None,
        resolution_status=ticket.resolution_status,
        error=None,
        current_step="intake",
        audit_trail=[],
    )


def _persist_agent_state(db: Session, ticket: Ticket, state: AgentState) -> None:
    ticket.status = TicketStatus(state.get("status", ticket.status.value))
    if state.get("category"):
        ticket.category = TicketCategory(state["category"])
    if state.get("priority"):
        ticket.priority = TicketPriority(state["priority"])
    ticket.classification_reasoning = state.get("classification_reasoning")
    ticket.investigation_findings = state.get("investigation_findings")
    ticket.resolution_steps = state.get("resolution_steps")
    ticket.resolution_summary = state.get("resolution_summary")
    ticket.requires_approval = state.get("requires_approval", False)
    ticket.approved_by = state.get("approved_by")
    if state.get("approved_at"):
        try:
            ticket.approved_at = datetime.fromisoformat(state["approved_at"])
        except Exception:
            pass
    ticket.resolution_status = state.get("resolution_status")
    ticket.updated_at = datetime.utcnow()
    if state.get("status") in {TicketStatus.RESOLVED.value, TicketStatus.REJECTED.value}:
        ticket.resolved_at = datetime.utcnow()

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Persist audit trail (replace existing to avoid duplicates on re-run)
    db.query(AuditLog).filter(AuditLog.ticket_id == ticket.id).delete()
    for entry in state.get("audit_trail", []):
        log = AuditLog(
            ticket_id=ticket.id,
            step=entry.get("step", ""),
            actor=entry.get("actor", ""),
            action=entry.get("action", ""),
            details=entry.get("details"),
        )
        db.add(log)
    db.commit()


def _run_workflow(ticket: Ticket, db: Session, initial_state: Optional[AgentState] = None) -> AgentState:
    state = initial_state or _build_agent_state(ticket)
    config = {"configurable": {"thread_id": ticket.ticket_id}}

    logger.info("Running workflow for ticket %s", ticket.ticket_id)
    try:
        result = workflow.invoke(state, config=config)
        # After invoke, check if graph is paused at interrupt
        snapshot = workflow.get_state(config)
        if snapshot.next:
            logger.info("Workflow paused for ticket %s at: %s", ticket.ticket_id, snapshot.next)
        final_state = result if isinstance(result, dict) else snapshot.values
        return final_state  # type: ignore[return-value]
    except Exception as exc:  # noqa: BLE001
        logger.exception("Workflow failed for ticket %s", ticket.ticket_id)
        state["error"] = str(exc)
        state["status"] = "open"
        return state


@app.post("/tickets", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"
    ticket = Ticket(
        ticket_id=ticket_id,
        title=payload.title,
        description=payload.description,
        employee_email=payload.employee_email,
        status=TicketStatus.OPEN,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    state = _run_workflow(ticket, db)
    _persist_agent_state(db, ticket, state)

    return ticket


@app.get("/tickets", response_model=List[TicketResponse])
def list_tickets(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).offset(skip).limit(limit).all()
    return tickets


@app.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


@app.get("/tickets/{ticket_id}/audit-logs", response_model=List[AuditLogResponse])
def get_audit_logs(ticket_id: str, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    logs = db.query(AuditLog).filter(AuditLog.ticket_id == ticket.id).order_by(AuditLog.created_at).all()
    return logs


@app.post("/tickets/{ticket_id}/approve", response_model=TicketResponse)
def approve_ticket(ticket_id: str, payload: ApproveRequest, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    if ticket.status != TicketStatus.PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="Ticket is not pending approval")

    # Record approval
    approval = Approval(
        ticket_id=ticket.id,
        action=payload.action,
        approver=payload.approver,
        reason=payload.reason,
    )
    db.add(approval)

    if payload.action == ApprovalAction.APPROVE:
        ticket.approved_by = payload.approver
        ticket.approved_at = datetime.utcnow()
        ticket.status = TicketStatus.APPROVED
    else:
        ticket.status = TicketStatus.REJECTED
        ticket.resolution_status = "rejected"

    db.commit()
    db.refresh(ticket)

    # Resume workflow from checkpoint
    config = {"configurable": {"thread_id": ticket.ticket_id}}
    snapshot = workflow.get_state(config)
    # Update the checkpoint state with approval decision
    if snapshot.values:
        updated_state = snapshot.values
        updated_state["approved_by"] = payload.approver
        updated_state["approved_at"] = datetime.utcnow().isoformat()
        updated_state["approved"] = payload.action == ApprovalAction.APPROVE
        workflow.update_state(config, updated_state)

    # Resume execution
    try:
        result = workflow.invoke(None, config=config)
        final_state = result if isinstance(result, dict) else workflow.get_state(config).values
        _persist_agent_state(db, ticket, final_state)
        db.refresh(ticket)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Workflow resume failed for ticket %s", ticket_id)
        raise HTTPException(status_code=500, detail="Workflow resume failed")

    return ticket


@app.post("/ingest")
def ingest_knowledge(payload: IngestRequest, db: Session = Depends(get_db)):
    from app.rag.ingest import ingest_text

    chunks = ingest_text(payload.content, payload.source)
    return {"chunks_ingested": chunks, "source": payload.source}


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "0.1.0"}

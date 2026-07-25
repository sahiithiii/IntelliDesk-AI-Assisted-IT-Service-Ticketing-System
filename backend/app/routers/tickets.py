import os
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.deps import get_current_user, require_roles
from app.services import ticket_service
from app.services.sla_engine import is_approaching_sla

router = APIRouter(prefix="/api/tickets", tags=["tickets"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _ticket_out_with_flags(ticket: models.Ticket) -> dict:
    data = schemas.TicketOut.model_validate(ticket).model_dump()
    data["sla_approaching"] = is_approaching_sla(ticket)
    return data


@router.post("", response_model=schemas.TicketOut, status_code=status.HTTP_201_CREATED)
def submit_ticket(
    subject: str = Form(...),
    description: str = Form(...),
    attachment: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    attachment_path = None
    if attachment is not None and attachment.filename:
        ext = os.path.splitext(attachment.filename)[1]
        filename = f"{uuid.uuid4().hex}{ext}"
        dest = os.path.join(UPLOAD_DIR, filename)
        with open(dest, "wb") as f:
            f.write(attachment.file.read())
        attachment_path = f"/uploads/{filename}"

    ticket = ticket_service.create_ticket(
        db, subject=subject, description=description,
        submitted_by=current_user.id, attachment_path=attachment_path,
    )
    return ticket


@router.get("", response_model=List[schemas.TicketOut])
def list_tickets(
    status_filter: Optional[str] = None,
    category_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    query = db.query(models.Ticket)

    if current_user.role == models.RoleEnum.employee:
        query = query.filter(models.Ticket.submitted_by == current_user.id)
    elif current_user.role == models.RoleEnum.agent:
        query = query.filter(models.Ticket.assigned_to == current_user.id)
    # admin sees all

    if status_filter:
        query = query.filter(models.Ticket.status == status_filter)
    if category_filter:
        query = query.filter(models.Ticket.category == category_filter)

    tickets = query.order_by(models.Ticket.created_at.desc()).all()
    return tickets


def _get_ticket_or_404(db: Session, ticket_id: int) -> models.Ticket:
    ticket = db.query(models.Ticket).filter(models.Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket


def _authorize_ticket_view(ticket: models.Ticket, user: models.User):
    if user.role == models.RoleEnum.admin:
        return
    if user.role == models.RoleEnum.employee and ticket.submitted_by == user.id:
        return
    if user.role == models.RoleEnum.agent and ticket.assigned_to == user.id:
        return
    raise HTTPException(status_code=403, detail="Not authorized to view this ticket")


@router.get("/{ticket_id}", response_model=schemas.TicketDetailOut)
def get_ticket(ticket_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    ticket = _get_ticket_or_404(db, ticket_id)
    _authorize_ticket_view(ticket, current_user)

    similar, kb = ticket_service.get_similar_and_kb(db, ticket)
    detail = schemas.TicketOut.model_validate(ticket).model_dump()
    detail["history"] = [schemas.TicketHistoryOut.model_validate(h) for h in ticket.history]
    detail["similar_tickets"] = similar
    detail["kb_suggestion"] = kb["summary"] if kb else None
    return detail


@router.patch("/{ticket_id}", response_model=schemas.TicketOut)
def update_ticket(
    ticket_id: int,
    payload: schemas.TicketUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("agent", "admin")),
):
    ticket = _get_ticket_or_404(db, ticket_id)

    if current_user.role == models.RoleEnum.agent and ticket.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update tickets assigned to you")

    if payload.status:
        ticket = ticket_service.update_ticket_status(db, ticket, payload.status.value, current_user.id)
    if payload.resolution_notes is not None:
        ticket.resolution_notes = payload.resolution_notes
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
    if payload.assigned_to is not None and current_user.role == models.RoleEnum.admin:
        ticket = ticket_service.reassign_ticket(db, ticket, payload.assigned_to, current_user.id)
    if payload.category is not None and current_user.role == models.RoleEnum.admin:
        ticket = ticket_service.override_category(db, ticket, payload.category.value, current_user.id)
    if payload.priority is not None and current_user.role == models.RoleEnum.admin:
        old_priority = ticket.priority
        ticket.priority = payload.priority
        ticket.sla_target_hours = ticket_service.get_sla_hours(db, payload.priority.value)
        ticket_service.log_history(db, ticket.id, current_user.id, "priority",
                                    old_priority.value if hasattr(old_priority, "value") else old_priority,
                                    payload.priority.value)
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

    return ticket

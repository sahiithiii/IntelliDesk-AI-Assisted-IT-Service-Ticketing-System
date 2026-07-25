import datetime as dt
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models
from app.ml.classifier import classify_ticket
from app.ml.similarity import find_similar_tickets, get_kb_suggestion


def get_sla_hours(db: Session, priority: str) -> float:
    rule = db.query(models.SLARule).filter(models.SLARule.priority == priority).first()
    return rule.target_resolution_hours if rule else 48.0


def route_to_agent(db: Session, category: str) -> Optional[int]:
    """
    Auto-routing: assign to the agent whose queue matches the ticket category
    with the fewest currently-open (Open/In Progress) tickets. Senior agents
    are treated the same as any other agent for normal routing (they're only
    prioritized during SLA-breach escalation).
    """
    agents = (
        db.query(models.User)
        .filter(models.User.role == models.RoleEnum.agent, models.User.queue == category)
        .all()
    )
    if not agents:
        return None

    best_agent = None
    best_load = None
    for agent in agents:
        load = (
            db.query(models.Ticket)
            .filter(
                models.Ticket.assigned_to == agent.id,
                models.Ticket.status.in_([models.StatusEnum.open, models.StatusEnum.in_progress]),
            )
            .count()
        )
        if best_load is None or load < best_load:
            best_agent, best_load = agent, load

    return best_agent.id if best_agent else None


def log_history(db: Session, ticket_id: int, changed_by: Optional[int], field: str, old_value, new_value):
    entry = models.TicketHistory(
        ticket_id=ticket_id,
        changed_by=changed_by,
        field_changed=field,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
    )
    db.add(entry)


def create_ticket(db: Session, subject: str, description: str, submitted_by: int, attachment_path: Optional[str] = None) -> models.Ticket:
    prediction = classify_ticket(subject, description)
    category = prediction["category"]
    priority = prediction["priority"]

    sla_hours = get_sla_hours(db, priority)
    assigned_agent_id = route_to_agent(db, category)

    ticket = models.Ticket(
        subject=subject,
        description=description,
        attachment_path=attachment_path,
        category=category,
        priority=priority,
        status=models.StatusEnum.open,
        predicted_category=category,
        predicted_priority=priority,
        classification_confidence=prediction["confidence"],
        category_overridden=False,
        submitted_by=submitted_by,
        assigned_to=assigned_agent_id,
        sla_target_hours=sla_hours,
    )
    db.add(ticket)
    db.flush()  # get ticket.id

    log_history(db, ticket.id, submitted_by, "status", None, models.StatusEnum.open.value)
    if assigned_agent_id:
        log_history(db, ticket.id, submitted_by, "assigned_to", None, str(assigned_agent_id))

    db.commit()
    db.refresh(ticket)
    return ticket


def update_ticket_status(db: Session, ticket: models.Ticket, new_status: str, actor_id: int) -> models.Ticket:
    old_status = ticket.status
    if old_status == new_status:
        return ticket

    log_history(db, ticket.id, actor_id, "status", old_status.value if hasattr(old_status, "value") else old_status, new_status)
    ticket.status = new_status
    if new_status == models.StatusEnum.resolved.value or new_status == models.StatusEnum.resolved:
        ticket.resolved_at = dt.datetime.utcnow()
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def reassign_ticket(db: Session, ticket: models.Ticket, new_agent_id: int, actor_id: int) -> models.Ticket:
    old_agent = ticket.assigned_to
    log_history(db, ticket.id, actor_id, "assigned_to", old_agent, new_agent_id)
    ticket.assigned_to = new_agent_id
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def override_category(db: Session, ticket: models.Ticket, new_category: str, actor_id: int) -> models.Ticket:
    old_category = ticket.category
    log_history(db, ticket.id, actor_id, "category", old_category.value if hasattr(old_category, "value") else old_category, new_category)
    ticket.category = new_category
    ticket.category_overridden = True
    # re-route since category changed
    new_agent = route_to_agent(db, new_category)
    if new_agent:
        reassign_ticket(db, ticket, new_agent, actor_id)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


def get_similar_and_kb(db: Session, ticket: models.Ticket):
    resolved = (
        db.query(models.Ticket)
        .filter(
            models.Ticket.status.in_([models.StatusEnum.resolved, models.StatusEnum.closed]),
            models.Ticket.id != ticket.id,
        )
        .all()
    )
    candidates = [
        {
            "id": t.id,
            "subject": t.subject,
            "description": t.description,
            "resolution_notes": t.resolution_notes,
        }
        for t in resolved
    ]
    similar = find_similar_tickets(f"{ticket.subject} {ticket.description}", candidates)
    kb = get_kb_suggestion(ticket.category.value if hasattr(ticket.category, "value") else ticket.category)
    return similar, kb

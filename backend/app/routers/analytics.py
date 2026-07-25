import datetime as dt
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app import models, schemas
from app.deps import require_roles

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=schemas.AnalyticsOut)
def get_analytics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_roles("admin", "agent")),
):
    total_tickets = db.query(models.Ticket).count()

    by_category_rows = (
        db.query(models.Ticket.category, func.count(models.Ticket.id))
        .group_by(models.Ticket.category)
        .all()
    )
    by_priority_rows = (
        db.query(models.Ticket.priority, func.count(models.Ticket.id))
        .group_by(models.Ticket.priority)
        .all()
    )
    by_status_rows = (
        db.query(models.Ticket.status, func.count(models.Ticket.id))
        .group_by(models.Ticket.status)
        .all()
    )

    resolved_tickets = (
        db.query(models.Ticket)
        .filter(models.Ticket.resolved_at.isnot(None))
        .all()
    )
    if resolved_tickets:
        total_hours = sum(
            (t.resolved_at - t.created_at).total_seconds() / 3600.0 for t in resolved_tickets
        )
        avg_resolution_hours = round(total_hours / len(resolved_tickets), 2)
    else:
        avg_resolution_hours = None

    breached_count = db.query(models.Ticket).filter(models.Ticket.sla_breached == True).count()  # noqa: E712
    closed_or_resolved_count = (
        db.query(models.Ticket)
        .filter(models.Ticket.status.in_([models.StatusEnum.resolved, models.StatusEnum.closed]))
        .count()
    )
    if closed_or_resolved_count:
        breached_among_finished = (
            db.query(models.Ticket)
            .filter(
                models.Ticket.status.in_([models.StatusEnum.resolved, models.StatusEnum.closed]),
                models.Ticket.sla_breached == True,  # noqa: E712
            )
            .count()
        )
        sla_compliance_pct = round(
            (1 - breached_among_finished / closed_or_resolved_count) * 100, 1
        )
    else:
        sla_compliance_pct = None

    agents = db.query(models.User).filter(models.User.role == models.RoleEnum.agent).all()
    agent_workload = []
    for agent in agents:
        open_count = db.query(models.Ticket).filter(
            models.Ticket.assigned_to == agent.id, models.Ticket.status == models.StatusEnum.open
        ).count()
        in_progress_count = db.query(models.Ticket).filter(
            models.Ticket.assigned_to == agent.id, models.Ticket.status == models.StatusEnum.in_progress
        ).count()
        resolved_count = db.query(models.Ticket).filter(
            models.Ticket.assigned_to == agent.id,
            models.Ticket.status.in_([models.StatusEnum.resolved, models.StatusEnum.closed]),
        ).count()
        agent_workload.append(schemas.AgentWorkload(
            agent_id=agent.id, agent_name=agent.name,
            open_tickets=open_count, in_progress_tickets=in_progress_count, resolved_tickets=resolved_count,
        ))

    return schemas.AnalyticsOut(
        total_tickets=total_tickets,
        by_category=[schemas.CategoryCount(category=str(c.value if hasattr(c, "value") else c), count=n) for c, n in by_category_rows],
        by_priority=[schemas.CategoryCount(category=str(p.value if hasattr(p, "value") else p), count=n) for p, n in by_priority_rows],
        by_status=[schemas.CategoryCount(category=str(s.value if hasattr(s, "value") else s), count=n) for s, n in by_status_rows],
        avg_resolution_hours=avg_resolution_hours,
        sla_compliance_pct=sla_compliance_pct,
        breached_count=breached_count,
        agent_workload=agent_workload,
    )

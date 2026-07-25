import datetime as dt
import logging
from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app import models
from app.services.ticket_service import log_history

logger = logging.getLogger("sla_engine")

WARN_THRESHOLD_PCT = 0.8  # flag "approaching SLA" once 80% of the target time has elapsed


def check_sla_breaches():
    """
    Scans all open/in-progress tickets:
      - marks sla_breached=True if elapsed time > sla_target_hours
      - auto-escalates breached, not-yet-escalated tickets to a senior agent
        in the same category (stretch feature: auto-escalation)
    """
    db = SessionLocal()
    try:
        active_tickets = (
            db.query(models.Ticket)
            .filter(models.Ticket.status.in_([models.StatusEnum.open, models.StatusEnum.in_progress]))
            .all()
        )
        now = dt.datetime.utcnow()
        for ticket in active_tickets:
            if not ticket.sla_target_hours:
                continue
            elapsed_hours = (now - ticket.created_at).total_seconds() / 3600.0
            breached = elapsed_hours > ticket.sla_target_hours

            if breached and not ticket.sla_breached:
                ticket.sla_breached = True
                log_history(db, ticket.id, None, "sla_breached", "False", "True")

                if not ticket.escalated:
                    senior = (
                        db.query(models.User)
                        .filter(
                            models.User.role == models.RoleEnum.agent,
                            models.User.queue == ticket.category,
                            models.User.is_senior == True,  # noqa: E712
                        )
                        .first()
                    )
                    if senior:
                        old_agent = ticket.assigned_to
                        ticket.assigned_to = senior.id
                        ticket.escalated = True
                        log_history(db, ticket.id, None, "assigned_to", old_agent, senior.id)
                        log_history(db, ticket.id, None, "escalated", "False", "True")
                        logger.info(f"Ticket {ticket.id} auto-escalated to senior agent {senior.id}")

            db.add(ticket)
        db.commit()
    except Exception:
        logger.exception("Error while checking SLA breaches")
        db.rollback()
    finally:
        db.close()


def is_approaching_sla(ticket) -> bool:
    if not ticket.sla_target_hours or ticket.sla_breached:
        return False
    elapsed_hours = (dt.datetime.utcnow() - ticket.created_at).total_seconds() / 3600.0
    return elapsed_hours >= (ticket.sla_target_hours * WARN_THRESHOLD_PCT)


scheduler = BackgroundScheduler()


def start_scheduler(interval_minutes: int = 5):
    if not scheduler.running:
        scheduler.add_job(check_sla_breaches, "interval", minutes=interval_minutes, id="sla_check", replace_existing=True)
        scheduler.start()
        logger.info(f"SLA scheduler started, checking every {interval_minutes} minute(s)")


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)

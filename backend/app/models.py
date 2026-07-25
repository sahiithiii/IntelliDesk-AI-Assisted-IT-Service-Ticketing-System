import enum
import datetime as dt
from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Enum, Text, Float, Boolean
)
from sqlalchemy.orm import relationship
from app.database import Base


class RoleEnum(str, enum.Enum):
    employee = "employee"
    agent = "agent"
    admin = "admin"


class CategoryEnum(str, enum.Enum):
    password_reset = "Password Reset"
    vpn = "VPN"
    hardware = "Hardware"
    software = "Software"
    access_request = "Access Request"
    network = "Network"


class PriorityEnum(str, enum.Enum):
    low = "Low"
    medium = "Medium"
    high = "High"
    critical = "Critical"


class StatusEnum(str, enum.Enum):
    open = "Open"
    in_progress = "In Progress"
    resolved = "Resolved"
    closed = "Closed"


def utcnow():
    return dt.datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.employee)
    # Which category queue this agent handles (only relevant for agents)
    queue = Column(Enum(CategoryEnum), nullable=True)
    is_senior = Column(Boolean, default=False)  # senior agents receive escalations
    created_at = Column(DateTime, default=utcnow)

    tickets_submitted = relationship(
        "Ticket", back_populates="submitter", foreign_keys="Ticket.submitted_by"
    )
    tickets_assigned = relationship(
        "Ticket", back_populates="assignee", foreign_keys="Ticket.assigned_to"
    )


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    subject = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    attachment_path = Column(String(500), nullable=True)

    category = Column(Enum(CategoryEnum), nullable=False)
    priority = Column(Enum(PriorityEnum), nullable=False)
    status = Column(Enum(StatusEnum), nullable=False, default=StatusEnum.open)

    # ML metadata
    predicted_category = Column(Enum(CategoryEnum), nullable=True)
    predicted_priority = Column(Enum(PriorityEnum), nullable=True)
    classification_confidence = Column(Float, nullable=True)
    category_overridden = Column(Boolean, default=False)

    resolution_notes = Column(Text, nullable=True)

    submitted_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)

    sla_target_hours = Column(Float, nullable=True)
    sla_breached = Column(Boolean, default=False)
    escalated = Column(Boolean, default=False)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    resolved_at = Column(DateTime, nullable=True)

    submitter = relationship("User", back_populates="tickets_submitted", foreign_keys=[submitted_by])
    assignee = relationship("User", back_populates="tickets_assigned", foreign_keys=[assigned_to])
    history = relationship("TicketHistory", back_populates="ticket", cascade="all, delete-orphan")


class SLARule(Base):
    __tablename__ = "sla_rules"

    id = Column(Integer, primary_key=True, index=True)
    priority = Column(Enum(PriorityEnum), unique=True, nullable=False)
    target_resolution_hours = Column(Float, nullable=False)


class TicketHistory(Base):
    __tablename__ = "ticket_history"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"), nullable=False)
    changed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    field_changed = Column(String(50), nullable=False)  # e.g. "status", "assigned_to"
    old_value = Column(String(255), nullable=True)
    new_value = Column(String(255), nullable=True)
    timestamp = Column(DateTime, default=utcnow)

    ticket = relationship("Ticket", back_populates="history")
    actor = relationship("User")

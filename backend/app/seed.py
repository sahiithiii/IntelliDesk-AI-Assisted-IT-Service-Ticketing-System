"""
Seeds the database with default SLA rules and demo accounts for every role
(employee, agent per queue, admin) so the app is immediately usable/testable.

Run: python -m app.seed
"""
from app.database import SessionLocal, engine, Base
from app import models
from app.auth import hash_password

DEMO_PASSWORD = "Password123!"


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # ---- SLA rules ----
        sla_defaults = [
            (models.PriorityEnum.critical, 4),
            (models.PriorityEnum.high, 24),
            (models.PriorityEnum.medium, 48),
            (models.PriorityEnum.low, 72),
        ]
        for priority, hours in sla_defaults:
            existing = db.query(models.SLARule).filter(models.SLARule.priority == priority).first()
            if not existing:
                db.add(models.SLARule(priority=priority, target_resolution_hours=hours))
        db.commit()

        # ---- Demo users ----
        def ensure_user(name, email, role, queue=None, is_senior=False):
            existing = db.query(models.User).filter(models.User.email == email).first()
            if existing:
                return existing
            user = models.User(
                name=name, email=email, hashed_password=hash_password(DEMO_PASSWORD),
                role=role, queue=queue, is_senior=is_senior,
            )
            db.add(user)
            db.commit()
            db.refresh(user)
            return user

        ensure_user("Alice Admin", "admin@intellidesk.com", models.RoleEnum.admin)
        ensure_user("Emma Employee", "employee@intellidesk.com", models.RoleEnum.employee)

        queues = [
            models.CategoryEnum.password_reset,
            models.CategoryEnum.vpn,
            models.CategoryEnum.hardware,
            models.CategoryEnum.software,
            models.CategoryEnum.access_request,
            models.CategoryEnum.network,
        ]
        for cat in queues:
            slug = cat.value.lower().replace(" ", "")
            ensure_user(
                f"{cat.value} Agent", f"agent.{slug}@intellidesk.com",
                models.RoleEnum.agent, queue=cat, is_senior=False,
            )
            ensure_user(
                f"Senior {cat.value} Agent", f"senior.{slug}@intellidesk.com",
                models.RoleEnum.agent, queue=cat, is_senior=True,
            )

        print("Seed complete.")
        print(f"Demo password for all accounts: {DEMO_PASSWORD}")
        print("Login examples:")
        print("  admin@intellidesk.com (admin)")
        print("  employee@intellidesk.com (employee)")
        print("  agent.passwordreset@intellidesk.com (agent)")
        print("  senior.vpn@intellidesk.com (senior agent)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

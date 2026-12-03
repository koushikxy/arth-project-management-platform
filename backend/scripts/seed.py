from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Project, ProjectMember, Task, User

PASSWORD = "demo-password-123"
PEOPLE = [("Asha Rao", "asha@example.com"), ("Ravi Kumar", "ravi@example.com")]


def run() -> None:
    with SessionLocal() as db:
        if db.scalar(select(User.id).where(User.email == PEOPLE[0][1])):
            print("Demo data already present")
            return
        asha, ravi = (
            User(name=name, email=email, password_hash=hash_password(PASSWORD))
            for name, email in PEOPLE
        )
        db.add_all([asha, ravi])
        db.flush()

        project = Project(
            name="Website relaunch",
            description="New marketing site and pricing page for the spring launch.",
            owner_id=asha.id,
        )
        project.members = [ProjectMember(user_id=asha.id), ProjectMember(user_id=ravi.id)]
        db.add(project)
        db.flush()

        today = datetime.now(UTC).date()
        tasks = [
            (
                "Write landing page copy",
                "Hero, pricing and FAQ sections.",
                "high",
                "in_progress",
                ravi,
                3,
            ),
            (
                "Design pricing table",
                "Three plans with a yearly toggle.",
                "medium",
                "todo",
                asha,
                5,
            ),
            ("Set up analytics", "Page views and the sign-up funnel.", "low", "todo", None, 9),
            (
                "Pick a domain name",
                "Shortlist three and check availability.",
                "high",
                "completed",
                asha,
                1,
            ),
        ]
        for title, description, priority, status, assignee, days in tasks:
            db.add(
                Task(
                    project_id=project.id,
                    title=title,
                    description=description,
                    priority=priority,
                    status=status,
                    due_date=today + timedelta(days=days),
                    created_by=asha.id,
                    assignee_id=assignee.id if assignee else None,
                    completed_at=datetime.now(UTC) if status == "completed" else None,
                )
            )
        db.commit()
        print("Demo data created: asha@example.com and ravi@example.com")


if __name__ == "__main__":
    run()

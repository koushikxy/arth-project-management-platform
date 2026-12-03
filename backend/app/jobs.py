import logging
from datetime import UTC, datetime, timedelta

from redis.exceptions import RedisError
from rq import Queue, Retry
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.mailer import send_email
from app.core.redis import get_queue_connection
from app.db.session import SessionLocal
from app.models import Project, Task, TaskStatus, User

logger = logging.getLogger("app.jobs")
REMINDER_LOCK = "jobs:reminders-scheduled"


def enqueue(func, *args) -> None:
    connection = get_queue_connection()
    if connection is None:
        try:
            func(*args)
        except Exception:
            logger.exception("Job %s failed", func.__name__)
        return
    try:
        Queue(connection=connection).enqueue(
            func, *args, job_timeout=60, retry=Retry(max=3, interval=[10, 60, 300])
        )
    except RedisError:
        logger.exception("Could not queue %s", func.__name__)


def notify_member_added(project_id: int, user_id: int, added_by_id: int) -> None:
    with SessionLocal() as db:
        project, user, actor = (
            db.get(Project, project_id),
            db.get(User, user_id),
            db.get(User, added_by_id),
        )
        if not (project and user and actor):
            return
        link = f"{get_settings().app_url}/projects/{project.id}"
        send_email(
            user.email,
            f"You were added to {project.name}",
            f"Hi {user.name},\n\n{actor.name} added you to the project "
            f"“{project.name}” on Taskboard.\n\nOpen it here: {link}\n",
        )


def notify_task_assigned(task_id: int, assigned_by_id: int) -> None:
    with SessionLocal() as db:
        task = db.scalar(
            select(Task)
            .where(Task.id == task_id)
            .options(selectinload(Task.assignee), selectinload(Task.project))
        )
        actor = db.get(User, assigned_by_id)
        if not task or not task.assignee or not actor or task.assignee_id == actor.id:
            return
        due = f"\nDue: {task.due_date.isoformat()}" if task.due_date else ""
        link = f"{get_settings().app_url}/tasks/{task.id}"
        send_email(
            task.assignee.email,
            f"New task: {task.title}",
            f"Hi {task.assignee.name},\n\n{actor.name} assigned you “{task.title}” "
            f"in {task.project.name}.{due}\n\nOpen it here: {link}\n",
        )


def send_due_reminders() -> int:
    tomorrow = datetime.now(UTC).date() + timedelta(days=1)
    with SessionLocal() as db:
        tasks = db.scalars(
            select(Task)
            .where(
                Task.status != TaskStatus.COMPLETED,
                Task.assignee_id.is_not(None),
                Task.due_date.is_not(None),
                Task.due_date <= tomorrow,
                Task.reminder_sent_at.is_(None),
            )
            .options(selectinload(Task.assignee), selectinload(Task.project))
        ).all()
        for task in tasks:
            link = f"{get_settings().app_url}/tasks/{task.id}"
            try:
                send_email(
                    task.assignee.email,
                    f"Due soon: {task.title}",
                    f"Hi {task.assignee.name},\n\n“{task.title}” in {task.project.name} "
                    f"is due on {task.due_date.isoformat()} and is not completed yet.\n\n"
                    f"Open it here: {link}\n",
                )
            except Exception:
                logger.exception("Reminder for task %s failed", task.id)
                continue
            task.reminder_sent_at = datetime.now(UTC)
            db.commit()
        return len(tasks)


def run_reminders() -> int:
    sent = send_due_reminders()
    connection = get_queue_connection()
    if connection is not None:
        connection.set(REMINDER_LOCK, "1", ex=3700)
        Queue(connection=connection).enqueue_in(timedelta(hours=1), run_reminders)
    logger.info("Due date reminders sent: %s", sent)
    return sent

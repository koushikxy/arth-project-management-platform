from rq import Queue, Worker

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.redis import get_queue_connection
from app.jobs import REMINDER_LOCK, run_reminders


def main() -> None:
    configure_logging(get_settings().log_level)
    connection = get_queue_connection()
    if connection is None:
        raise SystemExit("REDIS_URL must be set to run the worker")
    queue = Queue(connection=connection)
    if connection.set(REMINDER_LOCK, "1", nx=True, ex=3700):
        queue.enqueue(run_reminders)
    Worker([queue], connection=connection).work(with_scheduler=True)


if __name__ == "__main__":
    main()

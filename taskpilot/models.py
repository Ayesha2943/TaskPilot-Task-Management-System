"""Business logic: validation, ranking and database queries."""
import sqlite3
from dataclasses import asdict, dataclass
from datetime import date

from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

PRIORITY_WEIGHT = {"High": 30, "Medium": 20, "Low": 10}


class ValidationError(ValueError):
    pass


@dataclass
class Task:
    id: int
    title: str
    priority: str
    deadline: str | None
    done: bool

    def is_overdue(self, today=None):
        today = today or date.today()
        return bool(not self.done and self.deadline
                    and date.fromisoformat(self.deadline) < today)

    def urgency(self, today=None):
        """Higher score means do it sooner. Priority plus deadline closeness."""
        if self.done:
            return 0
        score = PRIORITY_WEIGHT[self.priority]
        if self.deadline:
            days_left = (date.fromisoformat(self.deadline) - (today or date.today())).days
            if days_left < 0:
                score += 50
            else:
                score += max(0, 40 - 5 * days_left)
        return score

    def to_dict(self):
        return {**asdict(self), "urgency": self.urgency(), "overdue": self.is_overdue()}


def clean_task(title, priority, deadline, today=None):
    """Validate user input and return it in a clean form."""
    if not isinstance(title, str) or not title.strip():
        raise ValidationError("Title is required.")
    if len(title.strip()) > 120:
        raise ValidationError("Title must be 120 characters or fewer.")
    if not isinstance(priority, str) or priority not in PRIORITY_WEIGHT:
        raise ValidationError("Priority must be High, Medium or Low.")
    if deadline in (None, ""):
        return title.strip(), priority, None
    try:
        parsed = date.fromisoformat(deadline)
    except (TypeError, ValueError):
        raise ValidationError("Deadline must be a date like 2026-12-31.") from None
    if today and parsed < today:
        raise ValidationError("Deadline cannot be in the past.")
    return title.strip(), priority, parsed.isoformat()


def create_user(username, password):
    if not isinstance(username, str) or not isinstance(password, str):
        raise ValidationError("Username and password are required.")
    username = username.strip().lower()
    if len(username) < 3:
        raise ValidationError("Username needs at least 3 characters.")
    if len(password) < 8:
        raise ValidationError("Password needs at least 8 characters.")
    db = get_db()
    try:
        with db:
            cursor = db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
    except sqlite3.IntegrityError:
        raise ValidationError("That username is taken.") from None
    return cursor.lastrowid


def authenticate(username, password):
    """Return the user id if the password matches, otherwise None."""
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    row = get_db().execute(
        "SELECT id, password_hash FROM users WHERE username = ?",
        (username.strip().lower(),),
    ).fetchone()
    if row and check_password_hash(row["password_hash"], password):
        return row["id"]
    return None


def _to_task(row):
    return Task(row["id"], row["title"], row["priority"], row["deadline"], bool(row["done"]))


def list_tasks(user_id, search="", priority="", status=""):
    """Return this user's tasks, most urgent first."""
    rows = get_db().execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,))
    tasks = [_to_task(row) for row in rows]
    if search:
        tasks = [t for t in tasks if search.lower() in t.title.lower()]
    if priority:
        tasks = [t for t in tasks if t.priority == priority]
    if status in ("open", "done"):
        tasks = [t for t in tasks if t.done == (status == "done")]
    return sorted(tasks, key=lambda t: (t.done, -t.urgency(), t.id))


def get_task(user_id, task_id):
    row = get_db().execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
    ).fetchone()
    return _to_task(row) if row else None


def add_task(user_id, title, priority="Medium", deadline=None):
    values = clean_task(title, priority, deadline, today=date.today())
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO tasks (user_id, title, priority, deadline) VALUES (?, ?, ?, ?)",
            (user_id, *values),
        )
    return get_task(user_id, cursor.lastrowid)


def update_task(user_id, task_id, **changes):
    task = get_task(user_id, task_id)
    if task is None:
        return None
    deadline = changes.get("deadline", task.deadline)
    # An old deadline may stay as it is, but a new one cannot be in the past.
    today = date.today() if deadline != task.deadline else None
    title, priority, deadline = clean_task(
        changes.get("title", task.title),
        changes.get("priority", task.priority),
        deadline,
        today=today,
    )
    done = changes.get("done", task.done)
    if not isinstance(done, bool):
        raise ValidationError("Done must be true or false.")
    db = get_db()
    with db:
        db.execute(
            "UPDATE tasks SET title = ?, priority = ?, deadline = ?, done = ? "
            "WHERE id = ? AND user_id = ?",
            (title, priority, deadline, int(done), task_id, user_id),
        )
    return get_task(user_id, task_id)


def delete_task(user_id, task_id):
    db = get_db()
    with db:
        cursor = db.execute(
            "DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        )
    return cursor.rowcount == 1


def stats(user_id):
    tasks = list_tasks(user_id)
    done = sum(t.done for t in tasks)
    return {
        "total": len(tasks),
        "done": done,
        "open": len(tasks) - done,
        "overdue": sum(t.is_overdue() for t in tasks),
        "completion": round(100 * done / len(tasks)) if tasks else 0,
    }

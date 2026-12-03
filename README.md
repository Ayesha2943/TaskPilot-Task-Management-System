# TaskPilot

A task manager built with Python, Flask and SQLite that ranks your tasks by urgency.

## Features
- Register and log in (passwords are hashed)
- Create, edit, complete and delete tasks
- High, Medium and Low priority, with validated deadlines
- Search and filters
- Dashboard with totals, overdue count and completion rate
- REST API
- Pytest tests and GitHub Actions CI

## Run it
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py                    # open http://127.0.0.1:5000/register
pytest                           # run the tests
```
Set a `SECRET_KEY` environment variable to stay logged in across restarts.

## How urgency works
| Part | Points |
|---|---|
| High / Medium / Low priority | 30 / 20 / 10 |
| Overdue | +50 |
| Due in N days | +(40 - 5N), never below 0 |

Completed tasks score 0.

## API
The API uses the session cookie set by register or login. POST and PATCH take JSON.

| Method | Path | Purpose |
|---|---|---|
| POST | /api/register, /api/login | Account |
| GET | /api/tasks?search=&priority=&status= | List |
| POST | /api/tasks | Create |
| PATCH | /api/tasks/<id> | Update |
| DELETE | /api/tasks/<id> | Delete |
| GET | /api/stats | Analytics |

## Code map
| File | Job |
|---|---|
| `taskpilot/__init__.py` | Creates the app, checks form tokens (CSRF) |
| `taskpilot/db.py` | Database tables and connection |
| `taskpilot/models.py` | `Task` class, validation, urgency, queries |
| `taskpilot/web.py` | HTML pages |
| `taskpilot/api.py` | JSON API |
| `tests/` | Logic, API and page tests |

## Limitations
Runs on Flask's development server; there is no login rate limiting or password reset.
Search and sorting happen in Python, which suits small task lists.

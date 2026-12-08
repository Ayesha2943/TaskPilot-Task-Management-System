from datetime import date

import pytest

from taskpilot.models import Task, ValidationError, clean_task

TODAY = date(2026, 1, 10)


def make(priority="Low", deadline=None, done=False):
    return Task(1, "x", priority, deadline, done)


def test_higher_priority_scores_higher():
    assert make("High").urgency(TODAY) > make("Low").urgency(TODAY)


def test_closer_deadline_scores_higher():
    assert make(deadline="2026-01-11").urgency(TODAY) > make(deadline="2026-01-15").urgency(TODAY)


def test_overdue_low_beats_undated_high():
    assert make("Low", "2026-01-09").urgency(TODAY) > make("High").urgency(TODAY)


def test_done_task_has_no_urgency():
    task = make("High", "2026-01-01", done=True)
    assert task.urgency(TODAY) == 0
    assert not task.is_overdue(TODAY)


@pytest.mark.parametrize("title,priority,deadline", [
    ("  ", "High", None),
    ("x" * 121, "High", None),
    ("ok", "Urgent", None),
    ("ok", "Low", "31-12-2026"),
    ("ok", "Low", "2026-01-09"),
])
def test_bad_input_is_rejected(title, priority, deadline):
    with pytest.raises(ValidationError):
        clean_task(title, priority, deadline, today=TODAY)

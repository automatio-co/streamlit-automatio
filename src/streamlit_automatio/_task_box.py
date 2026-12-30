"""A box that takes a task, waits for it without blocking the app, and returns it."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import streamlit as st
from automatio import AutomatioError, Task

from streamlit_automatio._connection import AutomatioConnection

POLL_SECONDS = 4.0


@dataclass
class _Run:
    goal: str
    #: Kept before the task starts: when Streamlit stops the script in between, the next run gets the same task.
    idempotency_key: str
    task: Task | None = None
    error: str | None = None


def _look(connection: AutomatioConnection, run: _Run) -> None:
    """Start the task if it has not been started, then read its state."""
    try:
        task_id = run.task.id if run.task else connection.start_task(run.goal, idempotency_key=run.idempotency_key)
        run.task = run.task or Task(task_id, "running")
        run.task = connection.get_task(task_id)
        run.error = None
    except AutomatioError as error:
        run.error = str(error)


def _is_open(run: _Run) -> bool:
    return run.error is None and (run.task is None or run.task.status == "running")


def task_box(
    connection: AutomatioConnection,
    *,
    label: str = "Task",
    placeholder: str = "Which three heat pump makers led the German market in 2025? Name your sources.",
    button: str = "Start",
    working: str = "The agent is working. This can take several minutes.",
    key: str = "automatio_task",
) -> Task | None:
    """Show a text field with a button, run what is typed as a task, and return the task.

    Returns None before the first task and while one runs; afterwards the ended task, until the next one is
    started. Look at its ``status``: completed, failed, cancelled or awaiting_input. Two boxes in one app need
    two different ``key`` values.
    """
    state_key = f"{key}_run"

    with st.form(f"{key}_form"):
        goal = st.text_area(label, placeholder=placeholder, key=f"{key}_goal")
        pressed = st.form_submit_button(button)

    run: _Run | None = st.session_state.get(state_key)
    if pressed and goal.strip():
        if run is not None and _is_open(run):
            st.warning("A task is still running. Wait for it before you start the next one.")
        else:
            run = st.session_state[state_key] = _Run(goal.strip(), f"streamlit-{uuid4()}")

    if run is None:
        return None

    if _is_open(run):

        @st.fragment(run_every=POLL_SECONDS)
        def _wait() -> None:
            _look(connection, run)
            if not _is_open(run):
                st.rerun()
            st.info(working)

        _wait()
        return None

    if run.error is not None:
        st.error(run.error)
        if st.button("Try again", key=f"{key}_again"):
            run.error = None
            st.rerun()
        return None

    return run.task

"""Automatio in a Streamlit app: a connection for the calls and a box that runs a task."""

from __future__ import annotations

from automatio import AutomatioError, Page, Screenshot, SearchResult, Task

from streamlit_automatio._connection import AutomatioConnection
from streamlit_automatio._task_box import task_box

__all__ = [
    "AutomatioConnection",
    "AutomatioError",
    "Page",
    "Screenshot",
    "SearchResult",
    "Task",
    "task_box",
]

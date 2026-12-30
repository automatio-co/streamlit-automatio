"""``st.connection("automatio", type=AutomatioConnection)``."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import streamlit as st
from automatio import Automatio, Page, Screenshot, SearchResult, Task
from streamlit.connections import BaseConnection


class AutomatioConnection(BaseConnection[Automatio]):
    """The Automatio calls for a Streamlit app.

    The key comes from ``api_key`` in ``[connections.<name>]`` of ``.streamlit/secrets.toml``, from the
    ``api_key`` argument of ``st.connection``, or from the environment variable ``AUTOMATIO_API_KEY``.

    Streamlit runs a script again after every click, and every call spends credits. So a search and a page
    are kept for ``ttl`` seconds, and the same question again within that time costs nothing.
    """

    def _connect(self, **kwargs: Any) -> Automatio:
        return Automatio(kwargs.get("api_key") or self._secrets.get("api_key"))

    def search(
        self,
        query: str,
        *,
        country: str | None = None,
        language: str | None = None,
        ttl: float | timedelta | str | None = 3600,
    ) -> list[SearchResult]:
        """Search the web. ``country`` and ``language`` are two-letter codes, for example "de"."""

        @st.cache_data(ttl=ttl, show_spinner="Searching the web")
        def _search(connection: str, query: str, country: str | None, language: str | None) -> list[SearchResult]:
            return self._instance.search(query, country=country, language=language)

        return _search(self._connection_name, query, country, language)

    def read_page(self, url: str, *, ttl: float | timedelta | str | None = 3600) -> Page:
        """Read one page as Markdown."""

        @st.cache_data(ttl=ttl, show_spinner="Reading the page")
        def _read_page(connection: str, url: str) -> Page:
            return self._instance.read_page(url)

        return _read_page(self._connection_name, url)

    def screenshot(
        self,
        url: str,
        *,
        device: str | None = None,
        full_page: bool | None = None,
        ttl: float | timedelta | str | None = 3600,
    ) -> Screenshot:
        """Take a picture of a page. ``device`` is "desktop", "tablet" or "mobile"."""

        @st.cache_data(ttl=ttl, show_spinner="Taking the screenshot")
        def _screenshot(connection: str, url: str, device: str | None, full_page: bool | None) -> Screenshot:
            return self._instance.screenshot(url, device=device, full_page=full_page)

        return _screenshot(self._connection_name, url, device, full_page)

    def start_task(self, goal: str, *, conversation_id: str | None = None, idempotency_key: str | None = None) -> str:
        """Start a task and return its id. The same ``idempotency_key`` again returns the same task."""
        return self._instance.start_task(goal, conversation_id=conversation_id, idempotency_key=idempotency_key)

    def get_task(self, task_id: str) -> Task:
        """The status of a task and, once it has ended, its result."""
        return self._instance.get_task(task_id)

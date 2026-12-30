"""Runs small apps in Streamlit's own test runner. Only the HTTP answers are made up."""

from __future__ import annotations

import json

import httpx
import pytest
import streamlit as st
from automatio import Automatio
from streamlit.connections import base_connection
from streamlit.testing.v1 import AppTest

import streamlit_automatio._connection as connection_module


class Api:
    """Answers like the Automatio API and keeps what it was sent."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict]] = []
        self.keys: list[str] = []
        self.states = [{"status": "running"}, {"status": "completed", "result": "**42**", "creditsSpent": 7}]
        self.refuse: httpx.Response | None = None

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/api/v1")
        body = json.loads(request.content or b"{}")
        self.calls.append((request.method, path, body))
        self.keys.append(request.headers["authorization"])
        if self.refuse is not None:
            return self.refuse
        if path == "/agent":
            return httpx.Response(202, json={"jobId": "job-1"})
        if path == "/agent/job-1":
            return httpx.Response(200, json=self.states.pop(0) if len(self.states) > 1 else self.states[0])
        data = {
            "/tools/web_search": {"results": [{"title": "Old Town", "url": "https://example.com/"}]},
            "/tools/web_read_url": {"url": "https://example.com/", "title": "Example", "content": "# Hello"},
            "/tools/web_screenshot": {"screenshotUrl": "https://example.com/shot.png"},
        }[path]
        return httpx.Response(200, json={"success": True, "data": data})

    def paths(self) -> list[str]:
        return [path for _, path, _ in self.calls]


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Api:
    api = Api()
    monkeypatch.setenv("AUTOMATIO_API_KEY", "FAKE-from-environment")
    monkeypatch.setattr(
        connection_module, "Automatio", lambda key: Automatio(key, transport=httpx.MockTransport(api))
    )
    st.cache_data.clear()
    st.cache_resource.clear()
    return api


def task_app() -> None:
    import streamlit as st

    from streamlit_automatio import AutomatioConnection, task_box

    task = task_box(st.connection("automatio", type=AutomatioConnection))
    if task:
        st.markdown(f"{task.status}: {task.result}")
    st.button("Something else")


def calls_app() -> None:
    import streamlit as st

    from streamlit_automatio import AutomatioConnection

    automatio = st.connection("automatio", type=AutomatioConnection)
    st.write(automatio.search("Tallinn", country="ee")[0].title)
    st.write(automatio.read_page("https://example.com").content)
    st.write(automatio.screenshot("https://example.com", device="mobile", full_page=True).screenshot_url)
    st.button("Something else")


def start(app: AppTest, goal: str) -> AppTest:
    app.text_area[0].input(goal)
    return app.button[0].click().run()


def test_a_task_runs_to_its_result_and_starts_once(api: Api) -> None:
    app = AppTest.from_function(task_app).run()
    assert api.calls == []

    start(app, "  What is 6 times 7?  ")
    assert "working" in app.info[0].value
    assert api.calls[0][2]["goal"] == "What is 6 times 7?"

    app.run()
    assert app.markdown[0].value == "completed: **42**"
    assert not app.info

    app.button[1].click().run()
    assert app.markdown[0].value == "completed: **42**"
    assert api.paths() == ["/agent", "/agent/job-1", "/agent/job-1"]
    assert not app.exception


def test_a_second_task_waits_for_the_first(api: Api) -> None:
    api.states = [{"status": "running"}]
    app = start(AppTest.from_function(task_app).run(), "One")
    start(app, "Two")
    assert "still running" in app.warning[0].value
    assert api.paths().count("/agent") == 1


def test_an_empty_task_is_not_sent(api: Api) -> None:
    start(AppTest.from_function(task_app).run(), "   ")
    assert api.calls == []


def test_a_refusal_is_shown_and_can_be_tried_again_as_the_same_task(api: Api) -> None:
    api.refuse = httpx.Response(402, json={"error": "No credits left.", "remedy": {"action": "Add credits."}})
    app = start(AppTest.from_function(task_app).run(), "One")
    assert "No credits left. Add credits." in app.error[0].value

    api.refuse = None
    api.states = [{"status": "completed", "result": "done"}]
    next(button for button in app.button if button.label == "Try again").click().run()
    assert app.markdown[0].value == "completed: done"
    started = [body for _, path, body in api.calls if path == "/agent"]
    assert len({body["idempotencyKey"] for body in started}) == 1


def test_calls_are_kept_between_reruns(api: Api) -> None:
    app = AppTest.from_function(calls_app).run()
    assert [text.value for text in app.markdown] == ["Old Town", "# Hello", "https://example.com/shot.png"]
    app.button[0].click().run()
    assert api.paths() == ["/tools/web_search", "/tools/web_read_url", "/tools/web_screenshot"]
    assert api.calls[2][2] == {"url": "https://example.com", "device": "mobile", "fullPage": True}


def test_the_key_in_the_secrets_comes_before_the_environment(api: Api, monkeypatch: pytest.MonkeyPatch) -> None:
    # AppTest hands its own secrets to the script, while a connection reads Streamlit's shared ones.
    shared = {"connections": {"automatio": {"api_key": "FAKE-from-secrets"}}}
    monkeypatch.setattr(base_connection.secrets_singleton, "_secrets", shared)
    AppTest.from_function(calls_app).run()
    assert set(api.keys) == {"Bearer FAKE-from-secrets"}

# streamlit-automatio

[Automatio](https://automatio.ai) in a [Streamlit](https://streamlit.io) app: a box that gives a task to an AI agent and waits for its answer, and a connection that searches the web, reads a page and takes a screenshot.

![A Streamlit app with a task and the agent's answer](https://raw.githubusercontent.com/automatio-co/streamlit-automatio/main/docs/task-box.png)

```bash
pip install streamlit-automatio
```

Create an API key at [automatio.ai/integrations](https://automatio.ai/integrations?tab=api-keys) and put it in `.streamlit/secrets.toml`, or set it as `AUTOMATIO_API_KEY`. For tasks, switch on agent runs for the key.

```toml
[connections.automatio]
api_key = "your key"
```

## A task for the agent

```python
import streamlit as st
from streamlit_automatio import AutomatioConnection, task_box

automatio = st.connection("automatio", type=AutomatioConnection)
task = task_box(automatio, label="What should the agent find out?")

if task and task.status == "completed":
    st.markdown(task.result)
elif task:
    st.warning(f"The task ended as {task.status}. {task.result or ''}")
```

A task can take several minutes. The rest of the app stays usable meanwhile, and a rerun of the script does not start the task again. `task_box` returns `None` until the task has ended. Look at `task.status`: it can also be `failed`, `cancelled` or `awaiting_input` (the agent asked a question). `label`, `placeholder`, `button`, `working` and `key` change its texts and allow a second box.

A visitor who closes the page loses the box, but the task goes on and costs its credits.

## The other calls

| Call | What it does |
|---|---|
| `automatio.search("heat pump makers", country="de")` | Searches the web. A list with `title`, `url`, `description` and `date` |
| `automatio.read_page(url)` | Reads one page: `title`, and `content` as Markdown |
| `automatio.screenshot(url, device="mobile", full_page=True)` | Takes a picture. `screenshot_url` goes straight into `st.image` |
| `automatio.start_task(goal)`, `automatio.get_task(id)` | A task in steps, for your own interface |

Streamlit runs the script again after every click. So the first three keep an answer for an hour, and the same question again costs nothing in that time. `ttl` changes that, for example `ttl="10m"`.

A refused call raises an `AutomatioError` whose message says what fixes it.

## Before you put an app online

Everybody who can open the app spends the credits of the key's owner. Put a login in front of it, or use a key with a spending limit. An account is free to start, with 1,000 credits; see the [prices](https://automatio.ai/pricing). What a visitor types is sent to automatio.ai; see the [privacy policy](https://automatio.ai/privacy).

MIT licence. Not made by Streamlit. Questions: support@automatio.ai

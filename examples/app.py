import streamlit as st

from streamlit_automatio import AutomatioConnection, task_box

st.title("Research desk")

automatio = st.connection("automatio", type=AutomatioConnection)
task = task_box(automatio, label="What should the agent find out?")

if task and task.status == "completed":
    st.markdown(task.result)
    st.caption(f"{task.credits_spent:g} credits")
elif task:
    st.warning(f"The task ended as {task.status}. {task.result or ''}")

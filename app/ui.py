"""Chat page. Run from the project folder: streamlit run app/ui.py"""
import asyncio
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# "streamlit run" puts app/ on the import path, not the project folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.agent import ask  # noqa: E402

load_dotenv()

USERS = {"E101": "Asha (Engineering)", "E102": "Ravi (Sales)", "E103": "Meera (HR)"}


def clear_chat():
    st.session_state.messages = []
    st.session_state.pending = None


def submit():
    st.session_state.pending = st.session_state.question
    st.session_state.messages.append({"role": "user", "text": st.session_state.question})


def show(message):
    with st.chat_message(message["role"]):
        st.text(message["text"])
        for source in message.get("sources", []):
            st.caption(f"Source: {source}")


st.set_page_config(page_title="HR & IT Helpdesk")
st.title("HR & IT Helpdesk")

# Demo login. In production this would be the company's single sign-on.
login_id = st.sidebar.selectbox(
    "Logged in as", list(USERS), format_func=lambda id: f"{id} - {USERS[id]}", on_change=clear_chat
)
st.sidebar.caption("Demo login. Switching user clears the chat.")

if "messages" not in st.session_state:
    clear_chat()
for message in st.session_state.messages:
    show(message)

# The box is locked while a question is being answered, because sending another
# one would make Streamlit restart the page and lose the first answer.
st.chat_input(
    "Ask about leave, remote work, passwords, laptops...",
    key="question",
    on_submit=submit,
    disabled=st.session_state.pending is not None,
)
if st.session_state.pending:
    with st.spinner("Checking..."):
        reply = asyncio.run(ask(login_id, st.session_state.pending))
    st.session_state.messages.append(
        {"role": "assistant", "text": reply["answer"], "sources": reply["sources"]}
    )
    st.session_state.pending = None
    st.rerun()

"""Chat page. Run from the project folder: streamlit run app/ui.py"""
import asyncio
import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# "streamlit run" puts app/ on the import path, not the project folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.agent import ask, create_ticket  # noqa: E402
from app.voice import ask_by_voice, speech_html  # noqa: E402

load_dotenv()

USERS = {"E101": "Asha (Engineering)", "E102": "Ravi (Sales)", "E103": "Meera (HR)"}


def clear_chat():
    st.session_state.messages = []
    st.session_state.pending = None
    st.session_state.speak = None
    st.session_state.ticket = None  # a draft waiting for Confirm or Cancel


def add_message(role, text, sources=()):
    st.session_state.messages.append({"role": role, "text": text, "sources": sources})


def submit():
    """Keep the typed text or the recording until the page has been redrawn."""
    question = st.session_state.question
    st.session_state.ticket = None  # asking something else drops the draft
    if question.audio:
        st.session_state.pending = question.audio.getvalue()
    else:
        st.session_state.pending = question.text
        add_message("user", question.text)


def confirm_ticket():
    if st.session_state.ticket:  # a double-click must not count twice
        st.session_state.pending = st.session_state.ticket
        st.session_state.ticket = None


def cancel_ticket():
    st.session_state.ticket = None
    add_message("assistant", "Cancelled. No ticket was created.")


def show(message):
    with st.chat_message(message["role"]):
        st.text(message["text"])
        for source in message["sources"]:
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

if st.session_state.ticket:
    confirm, cancel, _ = st.columns([1, 1, 4])
    confirm.button("Confirm", type="primary", on_click=confirm_ticket)
    cancel.button("Cancel", on_click=cancel_ticket)

if st.session_state.speak:
    st.iframe(speech_html(st.session_state.speak), height=1)
    st.session_state.speak = None

# The box is locked while a question is being answered, because sending another
# one would make Streamlit restart the page and lose the first answer.
st.chat_input(
    "Type a question, or click the microphone to speak",
    key="question",
    accept_audio=True,
    on_submit=submit,
    disabled=st.session_state.pending is not None,
)
pending = st.session_state.pending
if pending is not None:
    with st.spinner("Checking..."):
        if isinstance(pending, bytes):  # a recording
            heard, reply = asyncio.run(ask_by_voice(login_id, pending))
            if heard:
                add_message("user", heard)
            st.session_state.speak = reply["answer"]
        elif isinstance(pending, dict):  # a confirmed ticket
            reply = asyncio.run(create_ticket(login_id, pending))
        else:
            reply = asyncio.run(ask(login_id, pending))
    add_message("assistant", reply["answer"], reply["sources"])
    st.session_state.ticket = reply.get("ticket")
    st.session_state.pending = None
    st.rerun()

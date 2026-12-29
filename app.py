from ui import (
    apply_styles,
    render_hero,
    render_metrics,
    render_progress_chart,
    render_milestones,
    render_next_step
)
from web_agent import process_message
from database import reopen_milestone

import os
import json
import sqlite3

import aisuite as ai
import streamlit as st

from dotenv import load_dotenv

from database import (
    initialize_database,
    get_projects,
    get_project_milestones,
    get_project_progress,
    create_milestone,
    complete_milestone
)

from planner import (
    generate_plan,
    validate_plan,
    save_plan
)


# Application configuration

st.set_page_config(
    page_title="TaskPilot AI",
    page_icon="🚀",
    layout="wide"
)
apply_styles()
load_dotenv(override=True)

initialize_database()

MODEL = "groq:openai/gpt-oss-20b"


def get_ai_client():
    """Initialize the AI client."""

    key = os.getenv("GROQ_API_KEY", "").strip()

    if not key or any(char.isspace() for char in key):
        st.error("Check your Groq API key.")
        st.stop()

    os.environ["GROQ_API_KEY"] = key

    return ai.Client()


# Session memory

if "chats" not in st.session_state:
    st.session_state.chats = {}

if "draft_plan" not in st.session_state:
    st.session_state.draft_plan = None


# Sidebar

st.sidebar.title("🚀 TaskPilot AI")
st.sidebar.caption("Your AI project management assistant")

projects = get_projects()

project_options = {
    project["id"]: project["name"]
    for project in projects
}

project_id = None

if projects:

    project_id = st.sidebar.selectbox(
        "Select Project",
        options=list(project_options.keys()),
        format_func=lambda pid: project_options[pid]
    )

else:
    st.sidebar.info("Create your first project.")

st.sidebar.divider()

st.sidebar.metric(
    "Total Projects",
    len(projects)
)

st.sidebar.caption("Powered by Groq, aisuite and SQLite")


# Main dashboard

st.title("TaskPilot AI")

st.caption(
    "Plan projects, manage milestones and track progress."
)

if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))

overview, management, planner, assistant = st.tabs([
    "📊 Dashboard",
    "📋 Milestones",
    "🧠 AI Planner",
    "💬 AI Assistant"
])


# TAB 1: Dashboard

# TAB 1: Dashboard

with overview:

    if project_id is None:

        st.info(
            "Use the AI Planner to create your first project."
        )

    else:

        progress = get_project_progress(project_id)

        milestones = get_project_milestones(project_id)

        # Project banner
        render_hero(project_options[project_id])

        # Statistics cards
        render_metrics(progress)

        # Overall progress bar
        st.progress(
            progress["progress_percentage"] / 100
        )

        st.write("")

        # Analytics layout
        left, right = st.columns(
            [1, 1.5],
            gap="large"
        )

        with left:

            with st.container(border=True):

                st.subheader("Progress Overview")

                render_progress_chart(progress)

                st.caption(
                    f"{progress['completed']} of "
                    f"{progress['total_milestones']} "
                    "milestones completed."
                )

        with right:

            with st.container(border=True):

                st.subheader("Milestone Tracker")

                render_milestones(milestones)

        # Suggested next milestone
        render_next_step(milestones)

# TAB 2: Milestone management

with management:

    if project_id is None:

        st.info("Create a project first.")

    else:

        st.subheader("Add a milestone")

        with st.form(
            f"add_milestone_{project_id}",
            clear_on_submit=True
        ):

            name = st.text_input("Milestone name")

            submitted = st.form_submit_button(
                "Add milestone"
            )

            if submitted:

                result = create_milestone(
                    project_id,
                    name
                )

                if result["success"]:

                    st.session_state.notice = result["message"]
                    st.rerun()

                else:

                    st.error(result["message"])

        st.divider()

        st.subheader("Complete a milestone")

        milestones = get_project_milestones(project_id)

        pending = {
            m["id"]: m["name"]
            for m in milestones
            if m["status"] != "Completed"
        }

        if pending:

            selected_id = st.selectbox(
                "Select milestone",
                options=list(pending.keys()),
                format_func=lambda mid: pending[mid],
                key=f"select_{project_id}"
            )

            approved = st.checkbox(
                "I confirm this milestone is completed",
                key=f"approve_{project_id}_{selected_id}"
            )

            if st.button(
                "Mark as completed",
                disabled=not approved
            ):

                result = complete_milestone(
                    project_id,
                    selected_id
                )

                if result["success"]:

                    st.session_state.notice = result["message"]
                    st.rerun()

                else:

                    st.error(result["message"])

        else:

            st.info("No unfinished milestones.")
with management:

    if project_id is not None:

        st.divider()

        st.subheader("Reopen a completed milestone")

        completed_milestones = {
            m["id"]: m["name"]
            for m in get_project_milestones(project_id)
            if m["status"] == "Completed"
        }

        if completed_milestones:

            reopen_id = st.selectbox(
                "Select completed milestone",
                options=list(completed_milestones.keys()),
                format_func=lambda mid: completed_milestones[mid],
                key=f"reopen_select_{project_id}"
            )

            confirm_reopen = st.checkbox(
                "I confirm this milestone should return to Pending",
                key=f"reopen_confirm_{project_id}_{reopen_id}"
            )

            if st.button(
                "↩ Reopen milestone",
                disabled=not confirm_reopen
            ):

                result = reopen_milestone(
                    project_id,
                    reopen_id
                )

                if result["success"]:

                    st.session_state.notice = result["message"]

                    st.rerun()

                else:

                    st.error(result["message"])

        else:

            st.info("No completed milestones to reopen.")

# TAB 3: AI project planner

with planner:

    st.subheader("Generate a project plan")

    description = st.text_area(
        "Describe the project you want to build"
    )

    if st.button("Generate AI plan"):

        st.session_state.draft_plan = None

        if not description.strip():

            st.warning("Enter a project description.")

        else:

            try:

                client = get_ai_client()

                with st.spinner("Generating project plan..."):

                    plan = generate_plan(
                        client,
                        description
                    )

                    plan = validate_plan(plan)

                    st.session_state.draft_plan = {
                        "plan": plan,
                        "description": description
                    }

            except Exception as error:

                st.error(
                    f"Planning failed: {type(error).__name__}"
                )

    draft = st.session_state.draft_plan

    if draft:

        plan = draft["plan"]

        st.subheader(plan["project_name"])

        for index, milestone in enumerate(
            plan["milestones"],
            start=1
        ):

            st.write(f"{index}. {milestone}")

        approve_col, cancel_col = st.columns(2)

        if approve_col.button("Approve and save"):

            try:

                save_plan(
                    plan,
                    draft["description"]
                )

                st.session_state.draft_plan = None

                st.session_state.notice = (
                    "Project created successfully."
                )

                st.rerun()

            except sqlite3.IntegrityError:

                st.error("A project with this name may already exist.")

        if cancel_col.button("Discard plan"):

            st.session_state.draft_plan = None
            st.rerun()


# TAB 4: AI Assistant

with assistant:

    if project_id is None:

        st.info("Create a project to start chatting.")

    else:

        history = st.session_state.chats.setdefault(
            project_id, []
        )

        action_key = f"pending_action_{project_id}"

        if action_key not in st.session_state:
            st.session_state[action_key] = None

        pending_action = st.session_state[action_key]

        # Assistant header

        header_col, clear_col = st.columns([4, 1])

        with header_col:

            st.subheader("🤖 TaskPilot Assistant")

            st.caption(
                f"Current workspace · {project_options[project_id]}"
            )

        with clear_col:

            if st.button(
                "Clear chat",
                key=f"clear_{project_id}",
                width="stretch"
            ):

                history.clear()
                st.session_state[action_key] = None
                st.rerun()

        st.divider()

        # Suggested prompts

        suggested_question = None

        if not history and not pending_action:

            st.markdown(
                "### How can I help you today?"
            )

            st.caption(
                "Ask me about your progress, milestones "
                "or project strategy."
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "📊 Show project progress",
                    width="stretch"
                ):
                    suggested_question = (
                        "Show me my current project progress."
                    )

                if st.button(
                    "📋 View all milestones",
                    width="stretch"
                ):
                    suggested_question = (
                        "Show me all my milestones."
                    )

            with col2:

                if st.button(
                    "🎯 Recommend my next task",
                    width="stretch"
                ):
                    suggested_question = (
                        "Which milestone should I prioritize next "
                        "and why?"
                    )

                if st.button(
                    "🔍 Identify project risks",
                    width="stretch"
                ):
                    suggested_question = (
                        "Identify potential risks in my project "
                        "and recommend solutions."
                    )

        # Conversation area

        if history:

            with st.container(height=420):

                for message in history:

                    avatar = (
                        "🧑‍💻"
                        if message["role"] == "user"
                        else "🤖"
                    )

                    with st.chat_message(
                        message["role"],
                        avatar=avatar
                    ):

                        st.markdown(message["content"])

        # Human approval card

        if pending_action:

            with st.container(border=True):

                st.markdown("### 🔐 Approval required")

                st.caption(
                    "Review the proposed change before proceeding."
                )

                action_labels = {
                    "add_milestone": "Create milestone",
                    "complete_milestone": "Complete milestone",
                    "reopen_milestone": "Reopen milestone"
                }

                action_type = pending_action["action"]

                st.write(
                    "**Project:**",
                    project_options[project_id]
                )

                st.write(
                    "**Action:**",
                    action_labels.get(
                        action_type,
                        "Unknown action"
                    )
                )

                st.write(
                    "**Milestone:**",
                    pending_action["name"]
                )

                if "current_status" in pending_action:

                    new_status = (
                        "Completed"
                        if action_type == "complete_milestone"
                        else "Pending"
                    )

                    st.write(
                        "**Status change:**",
                        f"{pending_action['current_status']} "
                        f"→ {new_status}"
                    )

                approve_col, reject_col = st.columns(2)

                # Approve proposed action

                if approve_col.button(
                    "✅ Approve action",
                    key=f"approve_action_{project_id}",
                    type="primary",
                    width="stretch"
                ):

                    if pending_action["project_id"] != project_id:

                        st.error("Project mismatch.")
                        st.stop()

                    if action_type == "add_milestone":

                        result = create_milestone(
                            project_id,
                            pending_action["name"]
                        )

                    elif action_type == "complete_milestone":

                        result = complete_milestone(
                            project_id,
                            pending_action["milestone_id"]
                        )

                    elif action_type == "reopen_milestone":

                        result = reopen_milestone(
                            project_id,
                            pending_action["milestone_id"]
                        )

                    else:

                        st.error("Unsupported action.")
                        st.stop()

                    message = result["message"]

                    if result["success"]:

                        progress = get_project_progress(
                            project_id
                        )

                        percentage = progress[
                            "progress_percentage"
                        ]

                        message = (
                            f"✅ {message}\n\n"
                            f"**Milestone:** "
                            f"{pending_action['name']}\n\n"
                            f"📊 **Updated progress:** "
                            f"{percentage}%"
                        )

                    else:

                        message = f"⚠️ {message}"

                    history.append({
                        "role": "assistant",
                        "content": message
                    })

                    st.session_state[action_key] = None

                    st.rerun()

                # Reject proposed action

                if reject_col.button(
                    "❌ Reject action",
                    key=f"reject_action_{project_id}",
                    width="stretch"
                ):

                    history.append({
                        "role": "assistant",
                        "content": (
                            "Action cancelled. "
                            "No changes were made."
                        )
                    })

                    st.session_state[action_key] = None

                    st.rerun()

        # Chat input

        typed_question = st.chat_input(
            "Ask TaskPilot anything about your project...",
            disabled=pending_action is not None,
            key=f"chat_input_{project_id}"
        )

        question = suggested_question or typed_question

        if question and pending_action is None:

            try:

                client = get_ai_client()

                with st.spinner(
                    "TaskPilot is analysing your request..."
                ):

                    response = process_message(
                        client,
                        project_id,
                        question,
                        history
                    )

                history.append({
                    "role": "user",
                    "content": question
                })

                if response["action"] == "answer":

                    history.append({
                        "role": "assistant",
                        "content": response["message"]
                    })

                else:

                    st.session_state[action_key] = response

                    history.append({
                        "role": "assistant",
                        "content": (
                            "I've prepared a proposed change. "
                            "Please review it below."
                        )
                    })

                del history[:-12]

                st.rerun()

            except json.JSONDecodeError:

                st.error(
                    "I couldn't interpret the AI response. "
                    "Please try again."
                )

            except Exception as error:

                st.error(
                    f"Request failed: {type(error).__name__}"
                )
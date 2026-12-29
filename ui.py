import streamlit as st
import plotly.graph_objects as go
from html import escape


def apply_styles():

    st.html("""
    <style>

    .block-container {
        padding-top: 3rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }

    .hero {
        background: linear-gradient(
            120deg, #0F172A, #134E4A
        );
        padding: 32px;
        border-radius: 20px;
        margin-bottom: 24px;
    }

    .hero-label {
        color: #5EEAD4;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 2px;
    }

    .hero-title {
        color: white;
        font-size: 32px;
        font-weight: 750;
        margin: 10px 0;
    }

    .hero-description {
        color: #CCFBF1;
        font-size: 15px;
    }

    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 22px;
        margin-bottom: 16px;
        box-shadow: 0 4px 12px rgba(15,23,42,0.04);
    }

    .kpi-label {
        font-size: 14px;
        color: #64748B;
        font-weight: 500;
    }

    .kpi-value {
        font-size: 34px;
        font-weight: 750;
        padding-top: 10px;
    }

    .milestone-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 15px;
        padding: 16px;
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        margin-bottom: 10px;
    }

    .milestone-name {
        font-size: 15px;
        color: #1E293B;
        font-weight: 500;
        overflow-wrap: anywhere;
    }

    .badge {
        padding: 5px 12px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
    }

    .completed {
        color: #166534;
        background: #DCFCE7;
    }

    .pending {
        color: #92400E;
        background: #FEF3C7;
    }

    .in-progress {
        color: #1D4ED8;
        background: #DBEAFE;
    }

    .recommendation {
        background: #ECFDF5;
        border-left: 5px solid #0D9488;
        border-radius: 12px;
        padding: 20px;
        margin-top: 20px;
        color: #065F46;
    }

    @media (max-width: 640px) {
        .milestone-card {
            flex-wrap: wrap;
        }

        .hero-title {
            font-size: 24px;
        }
    }

    </style>
    """)


def render_hero(project_name):

    st.html(f"""
    <div class="hero">
        <div class="hero-label">
            PROJECT WORKSPACE
        </div>

        <div class="hero-title">
            {escape(project_name)}
        </div>

        <div class="hero-description">
            Plan smarter. Track milestones. Achieve more.
        </div>
    </div>
    """)


def metric_card(label, value, color):

    st.html(f"""
    <div class="kpi-card">
        <div class="kpi-label">
            {escape(label)}
        </div>

        <div class="kpi-value" style="color:{color}">
            {escape(str(value))}
        </div>
    </div>
    """)


def render_metrics(progress):

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        metric_card(
            "Total Milestones",
            progress["total_milestones"],
            "#0F172A"
        )

    with col2:
        metric_card(
            "Completed",
            progress["completed"],
            "#16A34A"
        )

    with col3:
        metric_card(
            "Pending",
            progress["pending"],
            "#B45309"
        )

    with col4:
        metric_card(
            "Overall Progress",
            f"{progress['progress_percentage']}%",
            "#0D9488"
        )


def render_progress_chart(progress):

    labels = [
        "Completed",
        "Pending",
        "In Progress"
    ]

    values = [
        progress["completed"],
        progress["pending"],
        progress["in_progress"]
    ]

    colors = [
        "#0D9488",
        "#F59E0B",
        "#3B82F6"
    ]

    if sum(values) == 0:
        st.info("No milestones available.")
        return

    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.72,
                sort=False,
                marker=dict(colors=colors),
                textinfo="none",
                hovertemplate=(
                    "%{label}: %{value}<extra></extra>"
                )
            )
        ]
    )

    fig.update_layout(
        height=330,
        margin=dict(t=20, b=30, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=True,

        legend=dict(
            orientation="h",
            y=-0.1,
            x=0.5,
            xanchor="center"
        ),

        annotations=[
            dict(
                text=(
                    f"<b>{progress['progress_percentage']}%</b>"
                    "<br>Complete"
                ),
                x=0.5,
                y=0.5,
                font_size=20,
                showarrow=False
            )
        ]
    )

    st.plotly_chart(
        fig,
        width="stretch",
        config={"displayModeBar": False}
    )


def render_milestones(milestones):

    status_classes = {
        "Completed": "completed",
        "Pending": "pending",
        "In Progress": "in-progress"
    }

    if not milestones:
        st.info("No milestones available.")
        return

    for index, milestone in enumerate(
        milestones, start=1
    ):

        status = milestone["status"]

        badge = status_classes.get(
            status,
            "pending"
        )

        name = escape(milestone["name"])

        st.html(f"""
        <div class="milestone-card">

            <div class="milestone-name">
                <strong>{index}.</strong> {name}
            </div>

            <span class="badge {badge}">
                {escape(status)}
            </span>

        </div>
        """)


def render_next_step(milestones):

    next_milestone = next(
        (
            m for m in milestones
            if m["status"] != "Completed"
        ),
        None
    )

    if next_milestone:

        name = escape(next_milestone["name"])

        st.html(f"""
        <div class="recommendation">
            <strong>🎯 Next suggested milestone</strong>
            <br><br>
            {name}
        </div>
        """)

    elif milestones:

        st.success("All project milestones completed!")
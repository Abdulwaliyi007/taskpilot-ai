import os
import json
import sqlite3
import aisuite as ai

from dotenv import load_dotenv
from contextlib import closing
from database import get_connection, initialize_database


MODEL = "groq:openai/gpt-oss-20b"


def generate_plan(client, description):
    """Generate a structured project plan using AI."""

    system_prompt = """
    You are an experienced AI project planner.

    Break the user's project into 5 to 8 clear,
    practical and actionable milestones.

    Rules:
    - Generate a short project name.
    - Arrange milestones in logical execution order.
    - Avoid duplicate milestones.
    - Do not generate dates, deadlines or durations.
    - Return valid JSON only.
    - Do not include Markdown formatting.

    Use exactly this JSON structure:

    {
        "project_name": "Example Project",
        "milestones": [
            "Define requirements",
            "Design architecture",
            "Implement functionality",
            "Test application",
            "Deploy application"
        ]
    }
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": description
            }
        ],
        include_reasoning=False
    )

    content = response.choices[0].message.content

    return json.loads(content)


def validate_plan(plan):
    """Validate AI-generated project information."""

    if not isinstance(plan, dict):
        raise ValueError("Invalid project structure.")

    name = plan.get("project_name")
    milestones = plan.get("milestones")

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Invalid project name.")

    if not isinstance(milestones, list):
        raise ValueError("Milestones must be a list.")

    if not 5 <= len(milestones) <= 8:
        raise ValueError("Expected 5 to 8 milestones.")

    cleaned_milestones = []

    for milestone in milestones:

        if not isinstance(milestone, str):
            raise ValueError("Invalid milestone format.")

        milestone = milestone.strip()

        if not milestone or not milestone.isprintable():
            raise ValueError("Invalid milestone name.")

        cleaned_milestones.append(milestone)

    normalized = [
        name.casefold() for name in cleaned_milestones
    ]

    if len(normalized) != len(set(normalized)):
        raise ValueError("Duplicate milestones detected.")

    if not name.strip().isprintable():
        raise ValueError("Invalid project name.")

    return {
        "project_name": name.strip(),
        "milestones": cleaned_milestones
    }


def display_plan(plan):
    """Display the proposed project plan."""

    print("\n--- AI GENERATED PROJECT PLAN ---")
    print(f"Project: {plan['project_name']}\n")

    for number, milestone in enumerate(
        plan["milestones"], start=1
    ):
        print(f"{number}. {milestone}")


def save_plan(plan, description):
    """Save the complete project in one transaction."""

    with closing(get_connection()) as conn:

        with conn:

            cursor = conn.execute("""
                INSERT INTO projects (name, description)
                VALUES (?, ?)
            """, (plan["project_name"], description))

            project_id = cursor.lastrowid

            milestone_records = [
                (project_id, milestone)
                for milestone in plan["milestones"]
            ]

            conn.executemany("""
                INSERT INTO milestones (project_id, name)
                VALUES (?, ?)
            """, milestone_records)

    return project_id


def main():

    load_dotenv(override=True)

    key = os.getenv("GROQ_API_KEY", "").strip()

    if not key or any(char.isspace() for char in key):
        print("Check your Groq API key.")
        return

    os.environ["GROQ_API_KEY"] = key

    initialize_database()

    client = ai.Client()

    print("\n--- TASKPILOT AI PLANNER ---")

    description = input(
        "\nDescribe the project you want to build: "
    ).strip()

    if not description:
        print("Project description is required.")
        return

    try:

        print("\nGenerating your project plan...")

        plan = generate_plan(client, description)

        plan = validate_plan(plan)

        display_plan(plan)

        approval = input(
            "\nDo you approve this plan? (yes/no): "
        ).strip().lower()

        if approval != "yes":
            print("Plan cancelled. Nothing saved.")
            return

        project_id = save_plan(plan, description)

        print("\nProject saved successfully!")
        print(f"Project ID: {project_id}")
        print(f"Milestones created: {len(plan['milestones'])}")

    except json.JSONDecodeError:
        print("The AI returned invalid JSON. Please retry.")

    except ValueError as error:
        print("Validation error:", error)

    except sqlite3.IntegrityError:
        print("Database constraint failed. Check for duplicates.")

    except Exception as error:
        print("Error type:", type(error).__name__)


if __name__ == "__main__":
    main()
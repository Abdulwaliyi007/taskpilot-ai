import sqlite3
from contextlib import closing
from pathlib import Path


# Define the database location
DB_PATH = Path(__file__).with_name("taskpilot.db")


# Establish a database connection
def get_connection():
    """Create and return a connection to the SQLite database."""

    conn = sqlite3.connect(DB_PATH)

    # Enable foreign key constraints
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# Create database tables
def initialize_database():
    """Initialize the projects and milestones tables."""

    with closing(get_connection()) as conn:

        conn.executescript("""
            BEGIN;

            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL UNIQUE
                    CHECK (trim(name) <> ''),
                description TEXT,
                status TEXT NOT NULL DEFAULT 'Active'
                    CHECK (status IN ('Active', 'Completed', 'On Hold')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                deadline TEXT
            );

            CREATE TABLE IF NOT EXISTS milestones (
                id INTEGER PRIMARY KEY,
                project_id INTEGER NOT NULL REFERENCES projects(id),
                name TEXT NOT NULL COLLATE NOCASE
                    CHECK (trim(name) <> ''),
                description TEXT,
                status TEXT NOT NULL DEFAULT 'Pending'
                    CHECK (status IN ('Pending', 'In Progress', 'Completed')),
                priority TEXT NOT NULL DEFAULT 'Medium'
                    CHECK (priority IN ('Low', 'Medium', 'High')),
                deadline TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT,
                UNIQUE (project_id, name)
            );

            COMMIT;
        """)

def create_project(name, description=None):
    """Create a new project in the database."""

    name = name.strip()

    if not name:
        raise ValueError("Project name cannot be empty.")

    with closing(get_connection()) as conn:

        cursor = conn.execute("""
            INSERT INTO projects (name, description)
            VALUES (?, ?)
            ON CONFLICT(name) DO NOTHING
        """, (name, description))

        conn.commit()

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "Project already exists."
            }

        return {
            "success": True,
            "message": "Project created successfully.",
            "project_id": cursor.lastrowid
        }
def get_projects():
    """Retrieve all projects from the database."""

    with closing(get_connection()) as conn:

        conn.row_factory = sqlite3.Row

        cursor = conn.execute("""
            SELECT id, name, description, status
            FROM projects
            ORDER BY id
        """)

        return [dict(project) for project in cursor.fetchall()]

def create_milestone(project_id, name):
    """Create a milestone associated with a project."""

    name = name.strip()

    if not name:
        return {
            "success": False,
            "message": "Milestone name cannot be empty."
        }

    with closing(get_connection()) as conn:

        # Check whether the project exists
        project = conn.execute("""
            SELECT id FROM projects
            WHERE id = ?
        """, (project_id,)).fetchone()

        if project is None:
            return {
                "success": False,
                "message": "Project does not exist."
            }

        # Insert the new milestone
        cursor = conn.execute("""
            INSERT INTO milestones (project_id, name)
            VALUES (?, ?)
            ON CONFLICT(project_id, name) DO NOTHING
        """, (project_id, name))

        conn.commit()

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "Milestone already exists."
            }

        return {
            "success": True,
            "message": "Milestone created successfully.",
            "milestone_id": cursor.lastrowid
        }

def get_project_milestones(project_id):
    """Retrieve all milestones belonging to a project."""

    with closing(get_connection()) as conn:

        conn.row_factory = sqlite3.Row

        cursor = conn.execute("""
            SELECT id, project_id, name, status
            FROM milestones
            WHERE project_id = ?
            ORDER BY id
        """, (project_id,))

        return [dict(row) for row in cursor.fetchall()]

def complete_milestone(project_id, milestone_id):
    """Mark a milestone as completed within a specific project."""

    with closing(get_connection()) as conn:

        # Check whether the milestone exists
        milestone = conn.execute("""
            SELECT id, name, status
            FROM milestones
            WHERE id = ? AND project_id = ?
        """, (milestone_id, project_id)).fetchone()

        # Handle nonexistent milestones
        if milestone is None:
            return {
                "success": False,
                "message": "Milestone not found."
            }

        # Prevent repeated completion
        if milestone[2] == "Completed":
            return {
                "success": False,
                "message": "Milestone is already completed."
            }

        # Update the milestone status
        conn.execute("""
            UPDATE milestones
            SET status = 'Completed'
            WHERE id = ? AND project_id = ?
        """, (milestone_id, project_id))

        # Save changes permanently
        conn.commit()

        return {
            "success": True,
            "message": "Milestone completed successfully.",
            "milestone_id": milestone[0],
            "name": milestone[1],
            "status": "Completed"
        }

def get_project_progress(project_id):
    """Calculate project progress from stored milestones."""

    with closing(get_connection()) as conn:

        conn.row_factory = sqlite3.Row

        result = conn.execute("""
            SELECT
                p.name AS project_name,

                COUNT(m.id) AS total_milestones,

                COUNT(CASE
                    WHEN m.status = 'Completed' THEN 1
                END) AS completed,

                COUNT(CASE
                    WHEN m.status = 'Pending' THEN 1
                END) AS pending,

                COUNT(CASE
                    WHEN m.status = 'In Progress' THEN 1
                END) AS in_progress

            FROM projects AS p

            LEFT JOIN milestones AS m
                ON p.id = m.project_id

            WHERE p.id = ?

            GROUP BY p.id, p.name

        """, (project_id,)).fetchone()

        if result is None:
            return {
                "success": False,
                "message": "Project not found."
            }

        total = result["total_milestones"]
        completed = result["completed"]

        percentage = (
            (completed / total) * 100 if total > 0 else 0
        )

        return {
            "success": True,
            "project_name": result["project_name"],
            "total_milestones": total,
            "completed": completed,
            "pending": result["pending"],
            "in_progress": result["in_progress"],
            "progress_percentage": round(percentage, 2)
        }

def reopen_milestone(project_id, milestone_id):
    """Change a completed milestone back to Pending."""

    with closing(get_connection()) as conn:

        conn.row_factory = sqlite3.Row

        milestone = conn.execute("""
            SELECT id, name, status
            FROM milestones
            WHERE id = ? AND project_id = ?
        """, (milestone_id, project_id)).fetchone()

        if milestone is None:
            return {
                "success": False,
                "message": "Milestone not found."
            }

        if milestone["status"] != "Completed":
            return {
                "success": False,
                "message": "Milestone is not completed."
            }

        cursor = conn.execute("""
            UPDATE milestones
            SET status = 'Pending',
                completed_at = NULL
            WHERE id = ?
            AND project_id = ?
            AND status = 'Completed'
        """, (milestone_id, project_id))

        conn.commit()

        if cursor.rowcount == 0:
            return {
                "success": False,
                "message": "Milestone status has changed."
            }

        return {
            "success": True,
            "message": "Milestone reopened successfully.",
            "milestone_id": milestone_id,
            "name": milestone["name"],
            "status": "Pending"
        }
    
# Run database initialization
if __name__ == "__main__":

    initialize_database()

    print("\n--- PROJECT PROGRESS ---")

    progress = get_project_progress(1)

    for key, value in progress.items():
        print(f"{key}: {value}")

    print("\n--- INVALID PROJECT TEST ---")

    print(get_project_progress(999))
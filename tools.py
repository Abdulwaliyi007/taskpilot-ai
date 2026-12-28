from database import (
    get_projects,
    get_project_milestones,
    get_project_progress,
    create_milestone,
    complete_milestone as db_complete_milestone
)


# Current active project
PROJECT_ID = 1


def get_milestones():
    """Retrieve all milestones for the current project."""

    return get_project_milestones(PROJECT_ID)


def calculate_progress():
    """Calculate project progress using stored milestones."""

    return get_project_progress(PROJECT_ID)


def add_milestone(name: str):
    """Create a new milestone for the current project."""

    return create_milestone(PROJECT_ID, name)

def complete_milestone(milestone_id: int):
    """Mark a specific project milestone as completed."""

    # Validate the milestone ID
    if type(milestone_id) is not int or milestone_id <= 0:
        return {
            "success": False,
            "message": "Milestone ID must be a positive integer."
        }

    # Update the database
    result = db_complete_milestone(
        PROJECT_ID,
        milestone_id
    )

    # Include updated progress if successful
    if result["success"]:
        result["project_progress"] = calculate_progress()

    return result
def list_projects():
    """Retrieve all available projects."""

    return get_projects()


def switch_project(project_id):
    """Change the active project."""

    global PROJECT_ID

    projects = get_projects()

    project = next(
        (
            p for p in projects
            if p["id"] == project_id
        ),
        None
    )

    if project is None:
        return {
            "success": False,
            "message": "Project not found."
        }

    PROJECT_ID = project_id

    return {
        "success": True,
        "message": "Project switched successfully.",
        "project_id": PROJECT_ID,
        "project_name": project["name"]
    }


def get_current_project():
    """Retrieve the currently selected project."""

    projects = get_projects()

    return next(
        (
            p for p in projects
            if p["id"] == PROJECT_ID
        ),
        None
    )

# Test database integration
if __name__ == "__main__":

    print("\n--- CURRENT PROJECT PROGRESS ---")
    print(calculate_progress())

    print("\n--- TESTING INVALID ID ---")
    print(complete_milestone(-1))

    print("\n--- TESTING NONEXISTENT MILESTONE ---")
    print(complete_milestone(999))

    print("\n--- TESTING ALREADY COMPLETED MILESTONE ---")
    print(complete_milestone(1))
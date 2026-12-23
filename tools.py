from database import (
    get_project_milestones,
    get_project_progress,
    create_milestone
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


# Test database integration
if __name__ == "__main__":

    print("\n--- MILESTONES FROM DATABASE ---")

    milestones = get_milestones()

    for milestone in milestones:
        print(milestone)

    print("\n--- PROJECT PROGRESS FROM DATABASE ---")

    progress = calculate_progress()

    for key, value in progress.items():
        print(f"{key}: {value}")
import database
import pytest


def test_create_project(test_db):
    """Verify that a project can be created and retrieved."""

    result = database.create_project(
        name="Test Project",
        description="Testing project creation"
    )

    assert result["success"] is True

    projects = database.get_projects()

    assert len(projects) == 1
    assert projects[0]["name"] == "Test Project"
    assert projects[0]["description"] == "Testing project creation"
    assert projects[0]["status"] == "Active"

def test_duplicate_project(test_db):
    """Verify that duplicate projects are rejected."""

    # Arrange
    database.create_project(
        name="TaskPilot AI"
    )

    # Act
    result = database.create_project(
        name="TaskPilot AI"
    )

    # Assert
    assert result["success"] is False
    assert result["message"] == "Project already exists."

    projects = database.get_projects()

    assert len(projects) == 1

def test_create_milestone(test_db):
    """Verify that a milestone can be created for a project."""

    # Arrange
    project = database.create_project(
        name="TaskPilot AI"
    )

    project_id = project["project_id"]

    # Act
    result = database.create_milestone(
        project_id,
        "API Testing"
    )

    # Assert
    assert result["success"] is True

    milestones = database.get_project_milestones(project_id)

    assert len(milestones) == 1
    assert milestones[0]["name"] == "API Testing"
    assert milestones[0]["status"] == "Pending"
    assert milestones[0]["project_id"] == project_id

def test_duplicate_milestone(test_db):
    """Verify that duplicate milestones are rejected."""

    # Arrange
    project = database.create_project("TaskPilot AI")

    project_id = project["project_id"]

    database.create_milestone(
        project_id,
        "API Testing"
    )

    # Act
    result = database.create_milestone(
        project_id,
        "API Testing"
    )

    # Assert
    assert result["success"] is False
    assert result["message"] == "Milestone already exists."

    milestones = database.get_project_milestones(project_id)

    assert len(milestones) == 1

@pytest.mark.parametrize(
    "invalid_name",
    ["", " ", "     ", "\t", "\n"]
)
def test_invalid_milestone_name(test_db, invalid_name):
    """Verify that empty milestone names are rejected."""

    # Arrange
    project = database.create_project("TaskPilot AI")

    project_id = project["project_id"]

    # Act
    result = database.create_milestone(
        project_id,
        invalid_name
    )

    # Assert
    assert result["success"] is False
    assert result["message"] == "Milestone name cannot be empty."

    milestones = database.get_project_milestones(project_id)

    assert len(milestones) == 0

def test_complete_milestone(test_db):
    """Verify that a milestone can be completed."""

    # Arrange
    project = database.create_project("TaskPilot AI")
    project_id = project["project_id"]

    milestone = database.create_milestone(
        project_id,
        "API Testing"
    )

    milestone_id = milestone["milestone_id"]

    # Act
    result = database.complete_milestone(
        project_id,
        milestone_id
    )

    # Assert
    assert result["success"] is True
    assert result["status"] == "Completed"

    # Verify the stored database record
    milestones = database.get_project_milestones(project_id)

    assert milestones[0]["status"] == "Completed"

def test_already_completed_milestone(test_db):
    """Verify that a completed milestone cannot be completed twice."""

    # Arrange
    project = database.create_project("TaskPilot AI")
    project_id = project["project_id"]

    milestone = database.create_milestone(
        project_id,
        "API Testing"
    )

    milestone_id = milestone["milestone_id"]

    database.complete_milestone(project_id, milestone_id)

    # Act
    result = database.complete_milestone(
        project_id,
        milestone_id
    )

    # Assert
    assert result["success"] is False
    assert result["message"] == "Milestone is already completed."

def test_nonexistent_milestone(test_db):
    """Verify that nonexistent milestones cannot be completed."""

    # Arrange
    project = database.create_project("TaskPilot AI")

    # Act
    result = database.complete_milestone(
        project["project_id"],
        999
    )

    # Assert
    assert result["success"] is False
    assert result["message"] == "Milestone not found."

@pytest.mark.parametrize(
    "total, completed, expected_percentage",
    [
        (0, 0, 0),
        (5, 0, 0),
        (5, 1, 20),
        (4, 2, 50),
        (3, 1, 33.33),
        (6, 1, 16.67),
        (5, 5, 100)
    ]
)
def test_project_progress(
    test_db,
    total,
    completed,
    expected_percentage
):
    """Verify project progress across different scenarios."""

    # Arrange
    project = database.create_project("TaskPilot AI")
    project_id = project["project_id"]

    # Create milestones
    for i in range(total):

        milestone = database.create_milestone(
            project_id,
            f"Milestone {i + 1}"
        )

        # Complete the required number of milestones
        if i < completed:
            database.complete_milestone(
                project_id,
                milestone["milestone_id"]
            )

    # Act
    progress = database.get_project_progress(project_id)

    # Assert
    assert progress["success"] is True
    assert progress["total_milestones"] == total
    assert progress["completed"] == completed
    assert progress["pending"] == total - completed
    assert progress["in_progress"] == 0
    assert progress["progress_percentage"] == expected_percentage

def test_reopen_milestone(test_db):

    project = database.create_project("Test Project")

    project_id = project["project_id"]

    milestone = database.create_milestone(
        project_id,
        "API Testing"
    )

    milestone_id = milestone["milestone_id"]

    database.complete_milestone(
        project_id,
        milestone_id
    )

    result = database.reopen_milestone(
        project_id,
        milestone_id
    )

    assert result["success"] is True
    assert result["status"] == "Pending"

    milestones = database.get_project_milestones(
        project_id
    )

    assert milestones[0]["status"] == "Pending"

    progress = database.get_project_progress(
        project_id
    )

    assert progress["progress_percentage"] == 0
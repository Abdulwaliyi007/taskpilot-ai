import pytest
from unittest.mock import patch
import agent


def test_reject_add_milestone():
    """Verify that rejecting approval prevents milestone creation."""

    arguments = {
        "name": "API Testing"
    }

    # Simulate the user rejecting the action
    with patch("builtins.input", return_value="no"):

        # Replace the real milestone creation function
        with patch("agent.add_milestone") as mock_add:

            result = agent.request_add(arguments)

            # Verify that the operation was cancelled
            assert result["success"] is False

            assert result["message"] == "Operation cancelled by user."

            # Verify that no database write was attempted
            mock_add.assert_not_called()

def test_approve_add_milestone():
    """Verify that approval permits milestone creation."""

    arguments = {
        "name": "API Testing"
    }

    fake_result = {
        "success": True,
        "message": "Milestone created successfully.",
        "milestone_id": 1
    }

    # Simulate user approval
    with patch("builtins.input", return_value="yes"):

        # Simulate successful milestone creation
        with patch(
            "agent.add_milestone",
            return_value=fake_result
        ) as mock_add:

            result = agent.request_add(arguments)

            # Verify the returned result
            assert result["success"] is True
            assert result["milestone_id"] == 1

            # Verify the function was called exactly once
            mock_add.assert_called_once_with("API Testing")

@pytest.mark.parametrize(
    "approval, expected_success",
    [
        ("yes", True),
        ("no", False)
    ]
)
def test_milestone_completion_approval(
    approval,
    expected_success
):
    """Verify that milestone completion requires approval."""

    # Arrange
    fake_milestones = [
        {
            "id": 1,
            "name": "API Testing",
            "status": "Pending"
        }
    ]

    arguments = {"milestone_id": 1}

    fake_result = {
        "success": True,
        "message": "Milestone completed successfully."
    }

    # Mock all external dependencies
    with (
        patch(
            "agent.get_milestones",
            return_value=fake_milestones
        ) as mock_get,

        patch(
            "builtins.input",
            return_value=approval
        ) as mock_input,

        patch(
            "agent.complete_milestone",
            return_value=fake_result
        ) as mock_complete
    ):

        # Act
        result = agent.request_completion(arguments)

        # Assert
        assert result["success"] is expected_success

        mock_get.assert_called_once()
        mock_input.assert_called_once()

        if expected_success:
            mock_complete.assert_called_once_with(1)
        else:
            mock_complete.assert_not_called()
import json
import pytest

from unittest.mock import Mock, patch

import web_agent


@pytest.fixture
def sample_milestones():

    return [
        {
            "id": 7,
            "name": "System requirements",
            "status": "Pending"
        },
        {
            "id": 8,
            "name": "Database design",
            "status": "Completed"
        }
    ]


@pytest.fixture
def sample_progress():

    return {
        "success": True,
        "project_name": "Test Project",
        "total_milestones": 2,
        "completed": 1,
        "pending": 1,
        "in_progress": 0,
        "progress_percentage": 50
    }


def fake_client(response):

    client = Mock()

    message = Mock(
        content=json.dumps(response)
    )

    client.chat.completions.create.return_value = Mock(
        choices=[Mock(message=message)]
    )

    return client


def test_milestone_formatting(sample_milestones):

    result = web_agent.format_milestones(
        sample_milestones
    )

    assert "System requirements" in result
    assert "Database design" in result
    assert "✅" in result
    assert "⏳" in result
    assert "| 1 |" in result
    assert "| 2 |" in result


def test_progress_formatting(sample_progress):

    result = web_agent.format_progress(sample_progress)

    assert "50%" in result
    assert "Test Project" in result


@pytest.mark.parametrize(
    "ai_response, expected_action",
    [
        ({"action": "out_of_scope"}, "answer"),
        ({"action": "greeting"}, "answer"),
        ({"action": "list_milestones"}, "answer"),
        ({"action": "show_progress"}, "answer"),
        ({"action": "delete_database"}, "answer")
    ]
)
def test_action_handling(
    ai_response,
    expected_action,
    sample_milestones,
    sample_progress
):

    client = fake_client(ai_response)

    with (
        patch(
            "web_agent.get_project_milestones",
            return_value=sample_milestones
        ),
        patch(
            "web_agent.get_project_progress",
            return_value=sample_progress
        )
    ):

        result = web_agent.process_message(
            client, 2, "Test request", []
        )

    assert result["action"] == expected_action
    assert result["message"]

    if ai_response["action"] == "out_of_scope":
        assert result == web_agent.out_of_scope_response()

    if ai_response["action"] == "delete_database":
        assert "not supported" in result["message"]


def test_project_milestone_numbering(
    sample_milestones,
    sample_progress
):

    client = fake_client({
        "action": "complete_milestone",
        "number": 1
    })

    with (
        patch(
            "web_agent.get_project_milestones",
            return_value=sample_milestones
        ),
        patch(
            "web_agent.get_project_progress",
            return_value=sample_progress
        )
    ):

        result = web_agent.process_message(
            client, 2, "Complete milestone 1", []
        )

    assert result["milestone_id"] == 7
    assert result["project_id"] == 2
    assert result["action"] == "complete_milestone"


def test_reopen_action(
    sample_milestones,
    sample_progress
):

    client = fake_client({
        "action": "reopen_milestone",
        "number": 2
    })

    with (
        patch(
            "web_agent.get_project_milestones",
            return_value=sample_milestones
        ),
        patch(
            "web_agent.get_project_progress",
            return_value=sample_progress
        )
    ):

        result = web_agent.process_message(
            client, 2, "Reopen milestone 2", []
        )

    assert result["milestone_id"] == 8
    assert result["action"] == "reopen_milestone"
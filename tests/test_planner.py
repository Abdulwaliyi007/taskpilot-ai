import pytest
from planner import validate_plan


def test_valid_project_plan():

    plan = {
        "project_name": "AI Learning Platform",
        "milestones": [
            "Requirements",
            "Architecture",
            "Development",
            "Testing",
            "Deployment"
        ]
    }

    result = validate_plan(plan)

    assert result["project_name"] == "AI Learning Platform"
    assert len(result["milestones"]) == 5


@pytest.mark.parametrize(
    "invalid_plan",
    [
        {},
        {
            "project_name": "",
            "milestones": []
        },
        {
            "project_name": "Test",
            "milestones": ["A", "B"]
        },
        {
            "project_name": "Test",
            "milestones": ["A", "B", "C", "D", "A"]
        },
        {
            "project_name": "Test",
            "milestones": ["A", "B", "C", "D", ""]
        },
        {
            "project_name": "Test",
            "milestones": ["A", "B", "C", "D", 123]
        }
    ]
)
def test_invalid_project_plan(invalid_plan):

    with pytest.raises(ValueError):
        validate_plan(invalid_plan)
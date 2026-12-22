# Sample project milestones

milestones = [
    {
        "id": 1,
        "name": "Environment setup",
        "status": "Completed"
    },
    {
        "id": 2,
        "name": "Groq and aisuite integration",
        "status": "Completed"
    },
    {
        "id": 3,
        "name": "Tool calling",
        "status": "Pending"
    },
    {
        "id": 4,
        "name": "Database integration",
        "status": "Pending"
    },
    {
        "id": 5,
        "name": "User interface development",
        "status": "Pending"
    }
]


def get_milestones():
    """Retrieve all project milestones and their current statuses."""
    return milestones

def calculate_progress():
    """Calculate the percentage of completed project milestones."""

    total = len(milestones)

    completed = sum(
        1 for milestone in milestones
        if milestone["status"] == "Completed"
    )

    pending = total - completed

    percentage = (completed / total) * 100 if total > 0 else 0

    return {
        "total_milestones": total,
        "completed": completed,
        "pending": pending,
        "progress_percentage": round(percentage, 2)
    }

def add_milestone(name: str):
    """Create a new project milestone with a pending status."""

    # Remove unnecessary spaces
    name = name.strip()

    # Prevent empty milestone names
    if not name:
        return {
            "success": False,
            "message": "Milestone name cannot be empty."
        }

    # Prevent duplicate milestones
    for milestone in milestones:
        if milestone["name"].casefold() == name.casefold():
            return {
                "success": False,
                "message": "Milestone already exists."
            }

    # Generate a unique milestone ID
    new_id = max(
        (milestone["id"] for milestone in milestones),
        default=0
    ) + 1

    # Create the new milestone
    new_milestone = {
        "id": new_id,
        "name": name,
        "status": "Pending"
    }

    # Add milestone to the existing list
    milestones.append(new_milestone)

    return {
        "success": True,
        "message": "Milestone created successfully.",
        "milestone": new_milestone
    }

if __name__ == "__main__":

    print("--- BEFORE ADDING ---")
    print(calculate_progress())

    print("\n--- ADDING MILESTONE ---")
    print(add_milestone("API Testing"))

    print("\n--- AFTER ADDING ---")
    print(calculate_progress())

    print("\n--- DUPLICATE TEST ---")
    print(add_milestone("API Testing"))
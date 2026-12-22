import os
import json
import aisuite as ai
from dotenv import load_dotenv
from tools import get_milestones, calculate_progress, add_milestone

# Load environment variables
load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY", "").strip()

if not api_key:
    raise ValueError("Groq API key is missing")

os.environ["GROQ_API_KEY"] = api_key

# Initialize AI client
client = ai.Client()

MODEL = "groq:openai/gpt-oss-20b"

#register available functions
available_tools = {
    "get_milestones": get_milestones,
    "calculate_progress": calculate_progress,
    "add_milestone": add_milestone
}
# Define available tools
# Define tools available to the AI
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_milestones",
            "description": (
                "Retrieve all project milestones, "
                "their names, IDs and current statuses."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_progress",
            "description": (
                "Calculate project completion percentage, "
                "total milestones, completed milestones "
                "and pending milestones."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]

# Register the add_milestone tool
tools.append({
    "type": "function",
    "function": {
        "name": "add_milestone",
        "description": (
            "Create a new project milestone when the user "
            "explicitly requests one."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "The name of the new milestone."
                }
            },
            "required": ["name"],
            "additionalProperties": False
        }
    }
})

# Define conversation
# Get the user's question
user_question = input("You: ")

# Define conversation
messages = [
    {
        "role": "system",
        "content": """
        You are TaskPilot, an intelligent AI project manager.

        You have access to three tools:

        1. get_milestones:
           Retrieve existing milestones and their statuses.

        2. calculate_progress:
           Calculate project completion percentage.

        3. add_milestone:
           Create a new project milestone.

        Rules:
        - Select the appropriate tool for each request.
        - Never invent project information.
        - Only request a new milestone when explicitly asked.
        - Ask for clarification if the milestone name is missing.
        - The application handles user approval.
        - Never claim an action succeeded unless the tool confirms it.
        - Respect cancelled operations.
        """
    },
    {
        "role": "user",
        "content": user_question
    }
]
try:
    # Step 1: Ask the AI which tool to use
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        include_reasoning=False
    )

    message = response.choices[0].message

    # Step 2: Check whether the AI requested a tool
    if message.tool_calls:

        # Rebuild the message using supported fields only
        messages.append({
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments
                    }
                }
                for call in message.tool_calls
            ]
        })

        # Step 3: Execute the requested tool
                
        for call in message.tool_calls:
            tool_name = call.function.name.strip()

            # convert JSON arguments into a Python dictionary
            arguments = json.loads(call.function.arguments or "{}")

            print(f"\nAI requested tool: {tool_name}")
            print(f"Arguments: {arguments}")

            # Validate the requested tool
            if tool_name not in available_tools:
                raise ValueError(f"Unknown tool: {tool_name}")

            if not isinstance(arguments, dict):
                raise ValueError("Invalid tool arguments")

            # Human approval for actions that modify data
            if tool_name == "add_milestone":

                name = arguments.get("name")

                if (
                    set(arguments) != {"name"}
                    or not isinstance(name, str)
                    or not name.strip()
                    or not name.isprintable()
                ):
                    result = {
                        "success": False,
                        "message": "Invalid milestone name."
                    }

                else:
                    print("\n--- APPROVAL REQUIRED ---")
                    print(f"New milestone: {name.strip()}")

                    approval = input(
                        "Do you approve this action? (yes/no): "
                    ).strip().lower()

                    if approval == "yes":
                        result = available_tools[tool_name](**arguments)
                    else:
                        result = {
                            "success": False,
                            "message": "Operation cancelled by user."
                        }

            else:
                # Execute read-only tools
                result = available_tools[tool_name]()

            print("Tool result:", result)

            # Step 4: Return results to the AI
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result)
            })

        # Step 5: Generate the final answer
        final_response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            include_reasoning=False
        )

        print("\n--- TaskPilot AI ---\n")
        print(final_response.choices[0].message.content)

    else:
        print("No tool was called.")
        print(message.content)

except ValueError as error:
    print("ValueError detected")
    print("Details:", str(error).replace(api_key, "[REDACTED]"))

except NameError as error:
    print("Missing name:", error.name)
    print("Details:", str(error))

except Exception as error:
    cause = error.__cause__ or error.__context__
    print("Error type:", type(error).__name__)

    if cause:
        print("Status code:", getattr(cause, "status_code", None))

        body = getattr(cause, "body", None)

        if isinstance(body, dict):
            details = body.get("error", body)

            if isinstance(details, dict):
                message = details.get("message", "Unknown error")
                print("Details:", str(message).replace(api_key, "[REDACTED]"))
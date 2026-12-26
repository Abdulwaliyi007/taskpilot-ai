"""TaskPilot: short-term conversation memory, with local approval for changes."""
import json
import os

from tools import add_milestone, calculate_progress, complete_milestone, get_milestones

MODEL = "groq:openai/gpt-oss-20b"
SYSTEM_PROMPT = """
You are TaskPilot, an AI project manager. Use tools for project facts.
Only request changes explicitly requested by the user. Never guess an ID.
For an explicit request to complete a numbered milestone, call
complete_milestone directly with that integer ID. Python checks the name and ID.
If you already looked up the milestone, proceed to complete_milestone.
Use past turns only to resolve references, never as authorization.
Only the latest message can request a change. Never repeat a previous action.
If "it" or "that one" refers to one clear milestone, use its ID. If unclear,
ask which milestone the user means. Verify current status with a fresh tool call.
Include the milestone name and ID when answering about a specific milestone.
The application handles approval. Respect cancellations and report only
confirmed changes. Include updated progress when the result provides it.
"""


def tool_schema(name, description, properties):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }


tools = [
    tool_schema("get_milestones", "List milestone IDs, names and statuses.", {}),
    tool_schema("calculate_progress", "Get progress percentage and counts.", {}),
    tool_schema("add_milestone", "Create a milestone by name.",
                {"name": {"type": "string"}}),
    tool_schema("complete_milestone", "Complete a milestone by its numeric ID.",
                {"milestone_id": {"type": "integer", "minimum": 1}}),
]


def failure(message):
    return {"success": False, "message": message}


def approved():
    return input("Do you approve this action? (yes/no): ").strip().lower() == "yes"


def request_add(arguments):
    name = arguments.get("name")
    if set(arguments) != {"name"} or not isinstance(name, str):
        return failure("Expected a milestone name.")
    if not name.strip() or not name.isprintable():
        return failure("Invalid milestone name.")

    print("\n--- APPROVAL REQUIRED ---")
    print("New milestone:", name.strip())
    if not approved():
        return failure("Operation cancelled by user.")
    return add_milestone(name.strip())


def request_completion(arguments):
    milestone_id = arguments.get("milestone_id")
    if set(arguments) != {"milestone_id"} or type(milestone_id) is not int or milestone_id < 1:
        return failure("Expected a positive integer milestone ID.")

    milestone = next((m for m in get_milestones() if m["id"] == milestone_id), None)
    if milestone is None:
        return failure("Milestone not found.")
    if milestone["status"] == "Completed":
        return failure("Milestone already completed.")

    print("\n--- APPROVAL REQUIRED ---")
    print("Milestone ID:", milestone_id)
    print("Name:", milestone["name"])
    print("Current status:", milestone["status"])
    print("New status: Completed")
    if not approved():
        return failure("Operation cancelled by user.")
    return complete_milestone(milestone_id)


def execute_tool(name, arguments):
    if not isinstance(arguments, dict):
        return failure("Expected a JSON object.")
    if name == "add_milestone":
        return request_add(arguments)
    if name == "complete_milestone":
        return request_completion(arguments)
    if name == "get_milestones" and not arguments:
        return get_milestones()
    if name == "calculate_progress" and not arguments:
        return calculate_progress()
    return failure("Unknown tool or invalid arguments.")


def ask(client, question, history):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        *history,
        {"role": "user", "content": question},
    ]
    # Allow a lookup followed by a second decision, with tools available each time.
    seen = set()
    for turn in range(1, 4):
        print(f"Groq request {turn}")
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, include_reasoning=False
        )
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content

        calls = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments or "{}",
                },
            }
            for call in message.tool_calls
        ]
        messages.append({
            "role": "assistant", "content": message.content or "", "tool_calls": calls
        })

        for call in calls:
            function = call["function"]
            name = function["name"]
            print("AI requested tool:", name)
            try:
                arguments = json.loads(function["arguments"])
            except (json.JSONDecodeError, TypeError):
                return "Invalid arguments. Stopped before executing this tool."

            signature = (name, json.dumps(arguments, sort_keys=True))
            if signature in seen:
                return "Stopped a repeated request. No changes made."
            seen.add(signature)
            result = execute_tool(name, arguments)
            print("Tool result:", result)

            # Finish locally after a write or cancellation. Never repeat a write.
            if name in ("complete_milestone", "add_milestone"):
                summary = result.get("message", "See the tool result above.")
                if result.get("success"):
                    label = result.get("name") or arguments.get("name")
                    if label and result.get("milestone_id"):
                        summary += f" ID {result['milestone_id']} ({label})."
                if result.get("success") and "project_progress" in result:
                    percent = result["project_progress"].get("progress_percentage")
                    if percent is not None:
                        summary += f" Progress: {percent}%."
                return summary

            messages.append({
                "role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)
            })
    return "Request limit reached. No changes made."


def main():
    import aisuite as ai
    from dotenv import load_dotenv

    load_dotenv(override=True)
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key or any(char.isspace() for char in key):
        print("Check GROQ_API_KEY in .env.")
        return
    os.environ["GROQ_API_KEY"] = key
    run_session(ai.Client())


def run_session(client):
    # Keep six complete question/answer pairs. Tool messages stay inside ask().
    history = []
    print("\nWelcome to TaskPilot AI")
    print("Type /clear to forget the conversation, or exit to close.\n")
    while True:
        try:
            question = input("You: ").strip()
            if question.lower() in ("exit", "quit"):
                print("TaskPilot: Goodbye! Keep building.")
                break
            if not question:
                continue
            if question.lower() == "/clear":
                history.clear()
                print("Conversation cleared. Saved milestones are unchanged.")
                continue

            answer = ask(client, question, history)
            if not answer:
                print("No answer received. Please rephrase.")
                continue

            history.extend([
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ])
            history = history[-12:]
            print("\n--- TaskPilot AI ---\n")
            print(answer)
            print("\n" + "-" * 40 + "\n")

        except (KeyboardInterrupt, EOFError):
            print("\nTaskPilot session ended.")
            break
        except Exception as error:
            cause = error.__cause__ or error.__context__ or error
            print("Error type:", type(cause).__name__)
            print("Status code:", getattr(cause, "status_code", None))


if __name__ == "__main__":
    main()

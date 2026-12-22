# TaskPilot AI

A command-line project assistant that uses Groq and aisuite to choose Python tools. Ask what’s pending, check completion, or propose a new milestone. Python calculates progress and asks for approval before adding a milestone.

**Prototype status** · One request per run. Each run starts with five sample milestones. Changes stay in memory until the program exits.

## Try the approval flow

> **You** — Add a new milestone called API Testing.

TaskPilot selects `add_milestone` and displays the proposed name. Enter `yes` to create milestone 6 with the status **Pending**. Enter `no` to cancel. The approval check runs in Python, so a model request alone cannot create a milestone.

## Run locally

Tested with Python 3.12 on Windows. You’ll need Git and a [Groq API key](https://console.groq.com/keys) for the AI features. Groq account limits apply.

In PowerShell, clone the project and install the dependencies.

```powershell
git clone https://github.com/Abdulwaliyi007/taskpilot-ai.git
cd taskpilot-ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a file named `.env` beside `agent.py`. Replace the placeholder with your key and keep this file out of Git.

```dotenv
GROQ_API_KEY=replace_with_your_key
```

Start the agent and type a question at the prompt. Rerun the command for each new question.

```powershell
.\.venv\Scripts\python.exe agent.py
```

The agent sends your prompt and tool results to Groq. Use sample data for the demo.

## How it works

```mermaid
flowchart TD
    A[User request] --> B[Groq via aisuite]
    B --> C{Registered tool?}
    C -->|Unknown| D[Reject request]
    C -->|Read| E[List milestones or calculate progress]
    C -->|Add| F{User approves?}
    F -->|Yes| G[Check name and add milestone]
    F -->|No| H[Cancel]
    E --> I[Return tool result to model]
    G --> I
    H --> I
    I --> J[Show final answer]
```

The model selects a tool and supplies arguments. The application checks the tool name against a registry and sends the result back to the model for a summary. The manual tool loop keeps the outgoing message fields explicit after Groq rejected an unsupported field in an earlier implementation.

## Manual checks

| Request | Expected tool | Observed result |
|---|---|---|
| Show me all my milestones and their statuses | `get_milestones` | Five milestones, two completed |
| What percentage is complete? | `calculate_progress` | 40% |
| Add API Testing, then approve | `add_milestone` | ID 6 created as pending |
| Add Cloud Deployment, then decline | `add_milestone` | Cancelled without adding a milestone |

To exercise the underlying Python functions without an API call, run the local demo.

```powershell
.\.venv\Scripts\python.exe tools.py
```

The demo adds one pending milestone and tries to add it again. Each milestone has equal weight, so progress changes from 2/5 (40%) to 2/6 (33.33%). The duplicate is rejected.

## Next milestone

Add SQLite storage. The acceptance test is to approve a milestone, restart TaskPilot, and retrieve it by name. A cancelled milestone must remain absent after restart.

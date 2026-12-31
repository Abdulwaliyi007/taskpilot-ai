# TaskPilot AI

Turn a project idea into milestones, ask what to prioritize next, and approve changes before the assistant saves them. TaskPilot runs in a Streamlit dashboard or a Python terminal and stores project data locally in SQLite.

![TaskPilot dashboard showing three of six milestones complete and the next suggested milestone](docs/screenshots/dashboard.webp)

## How TaskPilot AI Works

### 1. Create a project

Open **AI Planner**, describe what you want to build, and select **Generate AI plan**. For example, try this prompt.

> I want to build an AI-powered learning management system for African university students using Python and React.

TaskPilot suggests a project name and breaks the work into milestones. Review the plan and approve it to save the project.

### 2. Switch between projects

Use **Select Project** in the sidebar to choose a workspace. The dashboard and assistant use the selected project's milestones and progress.

### 3. Ask the assistant for help

Open **AI Assistant** to ask a question or request a change.

- “Show me all my milestones.”
- “What percentage of my project is complete?”
- “Which milestone should I prioritize next?”
- “Mark milestone 3 as completed.”
- “Reopen milestone 2.”

The assistant can look up project data and use recent messages to understand follow-up questions such as “What is its current status?”

### 4. Review proposed changes

When the assistant proposes a change, check the project name, action and milestone. Choose **Approve action** to save the change or **Reject action** to leave the project unchanged. If you marked a milestone complete by mistake, you can also reopen it from the **Milestones** tab.

### 5. Track progress

Open **Dashboard** to see the total, completed and pending milestone counts, the completion percentage and a suggested next milestone. The chart shows how the work is distributed across statuses.

### 6. Resume where you left off

SQLite keeps saved projects and milestone statuses across restarts. **Clear chat** resets the assistant's conversation while preserving your saved progress.

## A conversation that changes project state

In a terminal session, the project had six milestones and two were complete.

| User input | What TaskPilot did |
| --- | --- |
| What is milestone 3? | Looked up **Tool calling** and reported it was pending. |
| What is its current status? | Resolved “its” from the conversation and checked the stored status again. |
| Mark it as completed. | Looked up the milestone, then showed its ID, name and proposed status for approval. |
| yes | Saved the change and reported **3 of 6 complete (50%)**. |

Each milestone has equal weight. Python calculates progress as completed milestones divided by total milestones. An empty project reports 0%.

## How the agent works

TaskPilot uses a custom Python loop for tool calling. **aisuite** connects the application to **Groq** for model inference. Python controls which tools run, checks their arguments and asks the user to approve proposed changes.

```mermaid
flowchart TD
    A["Question and active project"] --> B["Python agent and recent conversation"]
    B --> C["Groq via aisuite"]
    C --> D{"Model response"}
    D -->|Answer| E["Show answer"]
    D -->|Tool request| F{"Validate tool and arguments"}
    F -->|Invalid| G["Stop and report the problem"]
    F -->|Read| H["Look up milestones or calculate progress"]
    H --> I[("SQLite")]
    I -->|Tool result| B
    F -->|Change| J{"User approves?"}
    J -->|No| K["Cancel without saving"]
    J -->|Yes| L["Apply change and report the result"]
    L -->|Write| I
```

- **Multi-step execution** lets the agent look up a milestone before proposing an update in the same turn.
- **Session memory** keeps a limited conversation history for follow-up questions. Clearing the conversation leaves saved milestones intact.
- **Persistent memory** stores projects, milestones and statuses across restarts. Selecting another project changes which records the assistant works with.
- **Guardrails** guide the assistant to decline unrelated requests and clarify ambiguous ones. Model instructions alone cannot guarantee compliance. Python also validates tool requests and handles approval.

## Explore the web app

### Generate a plan

Describe a project and review the proposed milestones before saving. This example turns a recruitment platform idea into a plan for TalentMatch AI.

![AI Planner proposing milestones for TalentMatch AI](docs/screenshots/ai-planner.webp)

### Ask what to prioritize

The assistant uses the selected project's progress and milestone list to recommend next steps.

![Assistant analyzing the African AI LMS project and recommending priorities](docs/screenshots/ai-assistant.webp)

### Review an action

Check the project, action and milestone name before approving. Rejecting the proposal leaves the project unchanged.

![Approval panel for adding Production Deployment and Monitoring with approve and reject buttons](docs/screenshots/human-approval.webp)

### Manage milestones

Add a milestone, confirm completion or reopen a completed milestone to return it to Pending.

![Milestones tab with controls for adding, completing and reopening milestones](docs/screenshots/milestones.webp)

## Run locally

The commands below use Windows PowerShell, Git and Python 3.12. AI features require a [Groq API key](https://console.groq.com/keys). Provider usage limits apply.

### 1. Set up the environment

```powershell
git clone https://github.com/Abdulwaliyi007/taskpilot-ai.git
Set-Location taskpilot-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Configure the API key

Create a file named `.env` beside `agent.py` and replace the placeholder with your own key.

```dotenv
GROQ_API_KEY=your_key_here
```

Keep the key on one line and leave `.env` out of Git. AI requests can send prompts, conversation context and project details to Groq. Use sample data for a public demo.

### 3. Create a first project

```powershell
python planner.py
```

Try “Build a study planner for university students.” Review the generated plan and type `yes` to save it. The screenshots show example projects from a local database.

### 4. Choose an interface

For the terminal, run the following command.

```powershell
python agent.py
```

| Command | Action |
| --- | --- |
| `/projects` | List projects and their IDs |
| `/use 2` | Switch to project 2 if it exists |
| `/current` | Show the active project |
| `/plan` | Generate a new plan |
| `/clear` | Clear conversation history |
| `/help` | Show available commands |
| `exit` | End the session |

For the dashboard, use PowerShell to locate the Python file that configures the Streamlit page and launch it.

```powershell
$page = git grep -l 'set_page_config' -- '*.py' | Select-Object -First 1
if (-not $page) { $page = git grep -l 'import streamlit' -- '*.py' | Select-Object -First 1 }
if (-not $page) { throw 'Could not locate the Streamlit app.' }
python -m streamlit run $page
```

## Code guide

| Path | Responsibility |
| --- | --- |
| `agent.py` | Terminal conversation, tool selection and approval flow |
| `planner.py` | Project plan generation and review |
| `tools.py` | Python operations available to the agent |
| `database.py` | SQLite storage and progress calculations |
| `tests/` | Automated database, agent, session, planner and web tests |
| `pytest.ini` | Test discovery settings |
| `.github/workflows/tests.yml` | GitHub Actions test workflow |
| `docs/screenshots/` | Screenshots used in this guide |

### Local storage

SQLite stores the working data in `taskpilot.db`. A project can have many milestones. Each milestone has a database ID and a project ID, so the first milestone displayed in a project can have a database ID greater than one.

SQLite may also create companion files depending on its journaling mode.

| File suffix | Purpose |
| --- | --- |
| `.db-journal` | Holds original pages so an interrupted transaction can be rolled back |
| `.db-wal` | Holds changes before SQLite copies them into the main database |
| `.db-shm` | Helps connections coordinate access to the write-ahead log |

Keep the database and its companion files out of Git. Let SQLite manage them. Deleting a companion file can interfere with recovery or discard changes.

## Testing

```powershell
python -m pytest -q
```

The development run at commit `849d9e0` passed **43 tests**. Coverage includes duplicate records, invalid milestone names, progress rounding, approval and cancellation, malformed tool arguments, conversation memory, planning, web guardrails and reopening milestones.

Mocked model responses let tests reproduce specific tool requests without spending API quota. GitHub Actions runs the automated suite on pushes. A live session is still useful for checking the model's actual responses and the dashboard layout.

## Limitations and next steps

- The local SQLite setup is intended for a personal workspace. A shared deployment would need user authentication and project access controls.
- Progress measures milestone count. A small task contributes as much as a large one.
- Model recommendations can vary. Review the selected project and proposed change before approving.

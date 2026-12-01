# MCP Personal Assistant

**Talk to your to-do list in plain English. An LLM decides what to do; an MCP server does it safely against PostgreSQL; a scheduler taps you on the shoulder when a task is due.**

A small, end-to-end proof of concept for the [Model Context Protocol](https://modelcontextprotocol.io): an LLM (Groq) that calls real tools exposed by an MCP server, with persistent storage and background reminders.

## Demo

```text
You: Add a task: pay electricity bill on Friday at 5 pm
  [tool] add_task({'title': 'pay electricity bill', 'due_at': '2026-12-04T17:00'})
Assistant: Task added: pay electricity bill, due 2026-12-04 17:00.

You: Delete my note about the first MCP note
  [tool] list_notes({})
  [tool] delete_note({'note_id': 1})
Assistant: Deleted note #1.

You: Mark the electricity bill task as done. What tasks do I have?
  [tool] complete_task({'task_id': 1})
  [tool] list_tasks({})
Assistant: You now have one pending task: water the plants.
```

When a task comes due, a desktop notification appears:

![Desktop reminder](docs/popup.png)

Notice what the model does without being told: it converts "Friday at 5 pm" into a real timestamp, looks up an id with `list_notes` before calling `delete_note`, and chains two tools in one turn.

## Architecture

```mermaid
flowchart LR
    U[You] -->|message| C[chat.py<br/>MCP client]
    C -->|messages + tool list| G[Groq LLM]
    G -->|"call add_task(...)"| C
    C -->|MCP over stdio| S[assistant_server.py<br/>MCP server]
    S -->|SQL| P[(PostgreSQL<br/>notes, tasks)]
    R[reminder.py<br/>APScheduler] -->|every 30 s| P
    R -->|due task| N[Windows notification]
```

**The key idea: the LLM never touches the database.** It only emits a request like "call `add_task` with these arguments". The client executes that request on the MCP server, and the server runs ordinary, tested-by-hand Python functions. The model decides *what* to do; deterministic code decides *how*.

## Tools exposed by the server

| Tool | Purpose |
|---|---|
| `add_note(text)` | Save a note |
| `list_notes()` | List notes, newest first |
| `delete_note(note_id)` | Delete a note |
| `add_task(title, due_at)` | Add a task with an optional due time |
| `list_tasks(include_done)` | List tasks, earliest due first |
| `complete_task(task_id)` | Mark a task done |
| `delete_task(task_id)` | Delete a task |

## Design decisions

- **MCP as the boundary between model and data.** Tools are plain Python functions registered with `@mcp.tool()`. Adding a capability means writing one function; the client discovers it automatically through `list_tools`, with no client changes.
- **Docstrings are the interface.** The model chooses tools from their name, docstring and type-hinted parameters. For example, "use `list_notes` first to find the id" is what makes it look up an id before deleting.
- **Parameterised SQL everywhere.** Values are passed with `%s` placeholders, never string formatting, which rules out SQL injection from model-generated arguments.
- **Models make mistakes, so tools validate.** `add_task` returns a clear error message for a malformed date instead of crashing, so the model can correct itself and retry.
- **Reminders fire exactly once.** The checker uses a single atomic `UPDATE ... WHERE due_at <= now() ... RETURNING`, which flags and fetches due tasks in one statement. A task cannot be reminded twice, even if checks overlap.
- **Timezone-aware timestamps.** Due times are stored as `TIMESTAMPTZ` and shown in local time.
- **Separation of processes.** The chat and the reminder checker are independent programs that share only the database, so either can be restarted without affecting the other.
- **Secrets stay out of the code.** API key and database credentials live in `.env` (git-ignored); `.env.example` documents what is needed.
- **Pinned dependencies.** The SDK is pinned (`mcp[cli]<2`) because the next major version renames `FastMCP`.

## Tech stack

Python 3.11 · MCP Python SDK · Groq API (`openai/gpt-oss-120b`) · PostgreSQL (`psycopg`) · APScheduler · winotify

## Project structure

```text
assistant_server.py   MCP server and all tools
chat.py               Terminal chat: MCP client + Groq tool-calling loop
reminder.py           Background checker that shows due-task notifications
db.py                 Connection helper and table creation
examples/             Small learning steps: hello MCP server/client, scheduler, notifications
.env.example          Template for required settings
requirements.txt      Dependencies
```

## Getting started (Windows, PowerShell)

```powershell
# 1. Create a PostgreSQL database (e.g. in pgAdmin), then:
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Configure secrets: copy the template and fill in your values
Copy-Item .env.example .env
notepad .env

# 3. Create the tables
.\.venv\Scripts\python.exe db.py
```

Run it with two terminals in the project folder:

```powershell
# Terminal 1: reminders (leave running)
.\.venv\Scripts\python.exe reminder.py

# Terminal 2: chat (type 'quit' to exit)
.\.venv\Scripts\python.exe chat.py
```

`chat.py` launches the MCP server itself; you never start `assistant_server.py` by hand.

## Known limitations

- Single user, runs locally, no authentication.
- Reminders only fire while `reminder.py` is running.
- Desktop notifications use `winotify`, so they are Windows-only.
- The LLM occasionally produces a garbled sentence; the tool call is still correct, because tool arguments and the final text are generated separately.
- No automated tests yet; behaviour was verified manually.

## Roadmap

- Expense tracking with spending summaries
- MCP **resources** and **prompts** (this POC uses tools only)
- Google Calendar and email integration
- Automated tests for the tools
- Packaging the reminder checker as a background service

## What I learned

- How the MCP client/server split works, and why a model should request actions rather than perform them.
- The full tool-calling loop: tool discovery, argument generation, execution, and feeding results back to the model.
- Making background jobs idempotent with a single atomic SQL statement.
- Building incrementally, one small verified step at a time, after a first over-complicated attempt.

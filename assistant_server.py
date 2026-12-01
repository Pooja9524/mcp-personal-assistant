from datetime import datetime

from mcp.server.fastmcp import FastMCP

from db import get_conn

# Create the MCP server. "assistant" is just its display name.
mcp = FastMCP("assistant")


# ---------------------------------------------------------------------------
# NOTES (unchanged)
# ---------------------------------------------------------------------------

# @mcp.tool() registers this function as a tool. Groq sees the function name,
# the parameters, and the docstring below, and uses them to decide when to call it.
@mcp.tool()
def add_note(text: str) -> str:
    """Save a new note."""
    with get_conn() as conn:
        # %s is a placeholder: the value is passed separately, which is safe
        # against SQL injection. Never build SQL by gluing strings together.
        row = conn.execute(
            "INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,)
        ).fetchone()
    return f"Saved note #{row[0]}"


@mcp.tool()
def list_notes() -> str:
    """List all saved notes, newest first."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, text, created_at FROM notes ORDER BY id DESC"
        ).fetchall()
    if not rows:
        return "No notes yet."
    # One line per note, for example: #3 (01-12-2026 10:15): buy milk
    return "\n".join(f"#{r[0]} ({r[2]:%d-%m-%Y %H:%M}): {r[1]}" for r in rows)


@mcp.tool()
def delete_note(note_id: int) -> str:
    """Delete a note by its id number. Use list_notes first to find the id."""
    with get_conn() as conn:
        # RETURNING gives back the deleted row, so we can tell if the id existed
        row = conn.execute(
            "DELETE FROM notes WHERE id = %s RETURNING text", (note_id,)
        ).fetchone()
    if row is None:
        return f"No note with id {note_id}."
    return f"Deleted note #{note_id}: {row[0]}"


# ---------------------------------------------------------------------------
# TASKS (new)
# ---------------------------------------------------------------------------

@mcp.tool()
def add_task(title: str, due_at: str = "") -> str:
    """Add a task to the to-do list.

    title: what needs to be done.
    due_at: optional due date and time in the format YYYY-MM-DDTHH:MM,
    for example 2026-12-07T09:30. Leave empty if there is no due date.
    """
    due = None
    if due_at:
        try:
            due = datetime.fromisoformat(due_at)
        except ValueError:
            # Return a clear message so the model can fix its input and retry
            return f"Could not read due_at '{due_at}'. Use the format YYYY-MM-DDTHH:MM."
        # A time without a timezone is treated as this computer's local time
        if due.tzinfo is None:
            due = due.astimezone()

    with get_conn() as conn:
        row = conn.execute(
            "INSERT INTO tasks (title, due_at) VALUES (%s, %s) RETURNING id",
            (title, due),  # due can be None, which is stored as an empty value
        ).fetchone()
    return f"Added task #{row[0]}"


@mcp.tool()
def list_tasks(include_done: bool = False) -> str:
    """List tasks, earliest due date first. Only pending tasks unless include_done is true."""
    # Without a filter we show everything; otherwise only tasks not yet done
    where = "" if include_done else "WHERE done = FALSE"
    with get_conn() as conn:
        rows = conn.execute(
            f"""
            SELECT id, title, due_at, done FROM tasks
            {where}
            ORDER BY due_at ASC NULLS LAST, id ASC  -- tasks with no due date go last
            """
        ).fetchall()
    if not rows:
        return "No tasks."

    lines = []
    for task_id, title, due_at, done in rows:
        # Convert the stored time to local time before showing it
        due_text = due_at.astimezone().strftime("%d-%m-%Y %H:%M") if due_at else "no due date"
        status = "done" if done else "pending"
        lines.append(f"#{task_id} [{status}] {title} (due: {due_text})")
    return "\n".join(lines)


@mcp.tool()
def complete_task(task_id: int) -> str:
    """Mark a task as done by its id number. Use list_tasks first to find the id."""
    with get_conn() as conn:
        row = conn.execute(
            "UPDATE tasks SET done = TRUE WHERE id = %s RETURNING title", (task_id,)
        ).fetchone()
    if row is None:
        return f"No task with id {task_id}."
    return f"Marked task #{task_id} as done: {row[0]}"

@mcp.tool()
def delete_task(task_id: int) -> str:
    """Permanently delete a task by its id number. Use list_tasks (with include_done true to see completed ones) first to find the id."""
    with get_conn() as conn:
        # RETURNING gives back the deleted row, so we can tell if the id existed
        row = conn.execute(
            "DELETE FROM tasks WHERE id = %s RETURNING title", (task_id,)
        ).fetchone()
    if row is None:
        return f"No task with id {task_id}."
    return f"Deleted task #{task_id}: {row[0]}"


# New tools must go ABOVE this block, because mcp.run() never returns.
if __name__ == "__main__":
    mcp.run()  # start the server and wait for a client (stdio)
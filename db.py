import os

import psycopg
from dotenv import load_dotenv

# Read the settings in the .env file (DB_HOST, DB_PASSWORD, ...) into environment variables
load_dotenv()


def get_conn():
    """Open and return a new connection to the PostgreSQL database."""
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def init_db():
    """Create the tables if they don't exist yet. Safe to run many times."""
    # "with" commits the changes and closes the connection automatically
    with get_conn() as conn:
        # Table 1: notes
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notes (
                id SERIAL PRIMARY KEY,                        -- auto-numbered id: 1, 2, 3...
                text TEXT NOT NULL,                           -- the note itself
                created_at TIMESTAMPTZ NOT NULL DEFAULT now() -- filled in automatically
            )
            """
        )
        # Table 2: tasks
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id SERIAL PRIMARY KEY,                        -- auto-numbered id
                title TEXT NOT NULL,                          -- what needs to be done
                due_at TIMESTAMPTZ,                           -- when it is due (can be empty)
                done BOOLEAN NOT NULL DEFAULT FALSE,          -- becomes TRUE when completed
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        # New column: has a reminder already been shown for this task?
        # IF NOT EXISTS makes this safe to run again; old rows get FALSE.
        conn.execute(
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS reminded BOOLEAN NOT NULL DEFAULT FALSE"
        )
    print("notes and tasks tables are ready")


# Runs only when you type "python db.py", not when another file imports it
if __name__ == "__main__":
    init_db()
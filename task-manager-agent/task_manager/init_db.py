"""
AlloyDB database initialization script.
Creates 3 tables with pgvector + AlloyDB AI embedding support.
Inserts sample data for demo purposes.

Run once before starting the agent (handled automatically in Dockerfile CMD).
"""

import os
import psycopg2
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

DB_HOST     = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT     = os.getenv("DB_PORT", "5432")
DB_USER     = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "TaskManager2025!")
DB_NAME     = os.getenv("DB_NAME", "taskmanager")


def get_conn(dbname="postgres"):
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=dbname,
    )


def create_database():
    """Creates the taskmanager database if it doesn't exist."""
    conn = get_conn(dbname="postgres")
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    if not cur.fetchone():
        cur.execute(f'CREATE DATABASE "{DB_NAME}"')
        print(f"✅ Database '{DB_NAME}' created.")
    else:
        print(f"ℹ️  Database '{DB_NAME}' already exists.")
    cur.close()
    conn.close()


def init():
    create_database()

    conn = get_conn(dbname=DB_NAME)
    conn.autocommit = True
    cur = conn.cursor()

    # ── Enable pgvector + AlloyDB AI extensions ───────────────────────────────
    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
    cur.execute("CREATE EXTENSION IF NOT EXISTS google_ml_integration CASCADE;")
    try:
        cur.execute("GRANT EXECUTE ON FUNCTION embedding TO postgres;")
    except Exception:
        pass  # Already granted or not needed

    # ── Tasks table ────────────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id          SERIAL PRIMARY KEY,
            title       TEXT    NOT NULL,
            description TEXT,
            status      TEXT    NOT NULL DEFAULT 'pending',
            priority    TEXT    NOT NULL DEFAULT 'medium',
            due_date    DATE,
            created_at  TIMESTAMP NOT NULL DEFAULT NOW()
        )
    """)

    # ── Events table ───────────────────────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id          SERIAL PRIMARY KEY,
            title       TEXT    NOT NULL,
            date        DATE    NOT NULL,
            time        TIME,
            duration    INTEGER NOT NULL DEFAULT 60,
            location    TEXT,
            description TEXT,
            created_at  TIMESTAMP NOT NULL DEFAULT NOW()
        )
    """)

    # ── Notes table with pgvector embedding column (AlloyDB AI) ───────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id          SERIAL PRIMARY KEY,
            title       TEXT    NOT NULL,
            content     TEXT    NOT NULL,
            tags        TEXT,
            created_at  TIMESTAMP NOT NULL DEFAULT NOW(),
            updated_at  TIMESTAMP NOT NULL DEFAULT NOW(),
            embedding   vector(768)
        )
    """)

    # ── Index for efficient vector search ─────────────────────────────────────
    cur.execute("""
        CREATE INDEX IF NOT EXISTS notes_embedding_idx
        ON notes USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100)
    """)

    conn.commit()

    # ── Sample data (only if tables are empty) ────────────────────────────────
    today = datetime.now()

    cur.execute("SELECT COUNT(*) FROM tasks")
    if cur.fetchone()[0] == 0:
        tasks = [
            ("Prepare Track 1 presentation", "Slides for the hackathon demo", "in_progress", "high",
             (today + timedelta(days=2)).strftime("%Y-%m-%d")),
            ("Review ADK documentation", "Read multi-agent and MCP docs", "pending", "medium",
             (today + timedelta(days=1)).strftime("%Y-%m-%d")),
            ("Set up production environment", "Docker + Cloud Run setup", "pending", "high",
             (today + timedelta(days=3)).strftime("%Y-%m-%d")),
            ("Write integration tests", "Cover the 3 main agents", "pending", "low",
             (today + timedelta(days=5)).strftime("%Y-%m-%d")),
            ("Team demo", "Show the agent live to the team", "pending", "high",
             (today + timedelta(days=4)).strftime("%Y-%m-%d")),
        ]
        cur.executemany(
            "INSERT INTO tasks (title, description, status, priority, due_date) VALUES (%s,%s,%s,%s,%s)",
            tasks
        )
        print(f"   · {len(tasks)} tasks inserted")

    cur.execute("SELECT COUNT(*) FROM events")
    if cur.fetchone()[0] == 0:
        events = [
            ("Daily standup", today.strftime("%Y-%m-%d"), "09:00", 30, "Google Meet", "Team sync"),
            ("Architecture review", (today + timedelta(days=1)).strftime("%Y-%m-%d"), "14:00", 60,
             "Conference room", "Review agent design"),
            ("Hackathon final demo", (today + timedelta(days=4)).strftime("%Y-%m-%d"), "10:00", 120,
             "Google Office APAC", "Gen AI Academy final presentation"),
            ("1:1 with mentor", (today + timedelta(days=2)).strftime("%Y-%m-%d"), "16:00", 45,
             "Zoom", "Project feedback"),
        ]
        cur.executemany(
            "INSERT INTO events (title, date, time, duration, location, description) VALUES (%s,%s,%s,%s,%s,%s)",
            events
        )
        print(f"   · {len(events)} events inserted")

    cur.execute("SELECT COUNT(*) FROM notes")
    if cur.fetchone()[0] == 0:
        notes = [
            ("Track 1 Ideas",
             "Multi-agent system with coordinator + 3 sub-agents. Use PostgreSQL MCP for persistence. "
             "Fetch MCP for notes from URLs. Deploy with adk api_server + Docker on Cloud Run.",
             "ideas,hackathon,adk"),
            ("Google ADK Setup",
             "pip install google-adk. Needs GOOGLE_CLOUD_PROJECT. Run 'adk web' from parent folder. "
             "root_agent defined in agent.py. __init__.py with 'from . import agent'.",
             "setup,adk,tips"),
            ("AlloyDB AI Features",
             "pgvector extension for vector similarity search. embedding() function generates embeddings in SQL. "
             "Use <=> operator for cosine distance. ivfflat index for fast approximate nearest neighbor search.",
             "alloydb,pgvector,reference"),
        ]
        cur.executemany(
            "INSERT INTO notes (title, content, tags) VALUES (%s,%s,%s)",
            notes
        )
        print(f"   · {len(notes)} notes inserted")

        # Generate embeddings for sample notes using AlloyDB AI
        try:
            cur.execute("""
                UPDATE notes
                SET embedding = embedding('text-embedding-005', title || ' ' || content)::vector
                WHERE embedding IS NULL
            """)
            print("   · Embeddings generated for sample notes via AlloyDB AI")
        except Exception as e:
            print(f"   ⚠️  Could not generate embeddings (AlloyDB AI may not be configured): {e}")

    conn.commit()
    cur.close()
    conn.close()
    print("✅ AlloyDB database initialized successfully.")


if __name__ == "__main__":
    init()

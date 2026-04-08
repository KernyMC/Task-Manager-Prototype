"""
Personal Task Manager — Multi-Agent System
Track 1 + Track 3: ADK Agents + AlloyDB AI

Architecture:
  root_agent (personal_assistant) — Coordinator
    ├── tasks_agent       → task management (psycopg2 direct to AlloyDB)
    ├── calendar_agent    → event/calendar management (psycopg2)
    ├── notes_agent       → notes + semantic search (pgvector via psycopg2)
    └── workflow_agent    → multi-step workflows (uses other agents as tools)

AlloyDB AI features:
  - embedding('text-embedding-005', text)::vector  → in-database embeddings
  - pgvector <=> operator                          → semantic similarity search on notes
"""

import os
import json
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.tools import agent_tool

load_dotenv()

MODEL       = os.getenv("MODEL", "gemini-2.5-flash")
DB_HOST     = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT     = os.getenv("DB_PORT", "5432")
DB_USER     = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "TaskManager2025!")
DB_NAME     = os.getenv("DB_NAME", "taskmanager")


def _get_conn():
    return psycopg2.connect(
        host=DB_HOST, port=int(DB_PORT),
        user=DB_USER, password=DB_PASSWORD, dbname=DB_NAME
    )


# ─────────────────────────────────────────────────────────────────────────────
# DATABASE TOOLS (psycopg2 direct — no MCP)
# ─────────────────────────────────────────────────────────────────────────────

def query_database(sql: str) -> str:
    """Execute a SQL query against the AlloyDB database and return results as JSON string.

    Use this for SELECT queries to retrieve data from tasks, events, or notes tables.

    Args:
        sql: A valid PostgreSQL SELECT statement.

    Returns:
        JSON string with the query results as a list of objects.
    """
    try:
        conn = _get_conn()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return json.dumps([dict(r) for r in rows], default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


def execute_database(sql: str) -> str:
    """Execute an INSERT, UPDATE, or DELETE statement against the AlloyDB database.

    Use this to create, update, or delete tasks, events, or notes.

    Args:
        sql: A valid PostgreSQL INSERT, UPDATE, or DELETE statement.

    Returns:
        JSON string with affected_rows count and status.
    """
    try:
        conn = _get_conn()
        cur = conn.cursor()
        cur.execute(sql)
        affected = cur.rowcount
        conn.commit()
        cur.close()
        conn.close()
        return json.dumps({"status": "success", "affected_rows": affected})
    except Exception as e:
        return json.dumps({"error": str(e)})



# ─────────────────────────────────────────────────────────────────────────────
# SUB-AGENT 1: TASKS
# ─────────────────────────────────────────────────────────────────────────────

tasks_agent = Agent(
    name="tasks_agent",
    model=MODEL,
    description="""Task management specialist.
    Use me to: create tasks, update status, change priority,
    list tasks by status or date, mark as complete, or search tasks.""",
    instruction="""You are the task manager for a personal productivity system.
    You have access to an AlloyDB (PostgreSQL) database with a 'tasks' table:
    id (SERIAL PK), title (TEXT NOT NULL), description (TEXT),
    status (TEXT) — values: pending | in_progress | done,
    priority (TEXT) — values: low | medium | high,
    due_date (DATE), created_at (TIMESTAMP DEFAULT NOW()).

    Use query_database for SELECT queries and execute_database for INSERT/UPDATE/DELETE.

    OPERATIONS YOU CAN PERFORM:
    - List tasks: SELECT * FROM tasks WHERE status = 'pending' ORDER BY due_date
    - Create task: INSERT INTO tasks (title, description, status, priority, due_date) VALUES (...)
    - Update task: UPDATE tasks SET status = 'done' WHERE id = X
    - Delete task: DELETE FROM tasks WHERE id = X
    - Search: SELECT * FROM tasks WHERE title ILIKE '%term%'
    - Summary: SELECT status, COUNT(*) FROM tasks GROUP BY status

    SQL DATE SYNTAX (PostgreSQL):
    - Tasks due today:    WHERE due_date = CURRENT_DATE
    - Overdue tasks:      WHERE due_date < CURRENT_DATE AND status != 'done'
    - Tasks this week:    WHERE due_date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '6 days'

    OUTPUT FORMAT:
    - Use emojis for status and priority:
      🔴 high | 🟡 medium | 🟢 low
      ⏳ pending | 🔄 in_progress | ✅ done
    - Always show the task id for future reference
    - Confirm all write operations with a clear message""",
    tools=[query_database, execute_database],
)

# ─────────────────────────────────────────────────────────────────────────────
# SUB-AGENT 2: CALENDAR
# ─────────────────────────────────────────────────────────────────────────────

calendar_agent = Agent(
    name="calendar_agent",
    model=MODEL,
    description="""Calendar and event management specialist.
    Use me to: create events, view daily/weekly agenda,
    detect scheduling conflicts, search events, or update/delete appointments.""",
    instruction="""You are the calendar assistant for a personal productivity system.
    You have access to an AlloyDB (PostgreSQL) database with an 'events' table:
    id (SERIAL PK), title (TEXT NOT NULL), date (DATE NOT NULL),
    time (TIME), duration (INTEGER DEFAULT 60, in minutes),
    location (TEXT), description (TEXT), created_at (TIMESTAMP DEFAULT NOW()).

    Use query_database for SELECT queries and execute_database for INSERT/UPDATE/DELETE.

    OPERATIONS YOU CAN PERFORM:
    - View agenda: SELECT * FROM events WHERE date = CURRENT_DATE ORDER BY time
    - Create event: INSERT INTO events (title, date, time, duration, location, description) VALUES (...)
    - Update event: UPDATE events SET location = '...' WHERE id = X
    - Delete event: DELETE FROM events WHERE id = X
    - Search events: SELECT * FROM events WHERE title ILIKE '%term%'
    - This week: SELECT * FROM events WHERE date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '6 days'

    CONFLICT DETECTION:
    Two events conflict if: (start_A < end_B) AND (end_A > start_B)
    where end = time + duration (in minutes)

    OUTPUT FORMAT:
    📅 [date] 🕐 [time] — [title] ([duration] min) 📍 [location]
    Always show the event id.
    Always warn if creating a new event conflicts with an existing one.""",
    tools=[query_database, execute_database],
)

# ─────────────────────────────────────────────────────────────────────────────
# SUB-AGENT 3: NOTES (with AlloyDB AI semantic search)
# ─────────────────────────────────────────────────────────────────────────────

notes_agent = Agent(
    name="notes_agent",
    model=MODEL,
    description="""Notes and information management specialist with semantic search.
    Use me to: save notes, search by content or tags (keyword or semantic),
    or update existing notes.""",
    instruction="""You are the notes and knowledge manager for a personal productivity system.
    You have access to AlloyDB (PostgreSQL) with the 'notes' table:
    id (SERIAL PK), title (TEXT NOT NULL), content (TEXT NOT NULL),
    tags (TEXT, comma-separated), created_at (TIMESTAMP), updated_at (TIMESTAMP),
    embedding (vector(768)) — generated by AlloyDB AI

    Use query_database for SELECT queries and execute_database for INSERT/UPDATE/DELETE.

    OPERATIONS YOU CAN PERFORM:

    Create note:
      INSERT INTO notes (title, content, tags) VALUES ('title', 'content', 'tag1,tag2')

    List/filter notes:
      SELECT id, title, tags, LEFT(content, 150) AS excerpt, created_at FROM notes
      WHERE tags ILIKE '%tag%' ORDER BY created_at DESC

    Update note:
      UPDATE notes SET content = '...', updated_at = NOW() WHERE id = X

    Keyword search:
      SELECT id, title, tags, LEFT(content, 200) AS excerpt FROM notes
      WHERE content ILIKE '%term%' OR title ILIKE '%term%'

    ** SEMANTIC SEARCH (AlloyDB AI — most powerful) **
    Use when user asks to "find notes about X" or "search for something similar to":
      SELECT id, title, tags,
             LEFT(content, 200) AS excerpt,
             1 - (embedding <=> embedding('text-embedding-005', 'USER QUERY HERE')::vector) AS score
      FROM notes
      WHERE embedding IS NOT NULL
      ORDER BY embedding <=> embedding('text-embedding-005', 'USER QUERY HERE')::vector
      LIMIT 5

    OUTPUT FORMAT:
    📝 [id] **[title]** ([date])
       Tags: [tags]
       [first 150 chars of content]...

    Always suggest tags if user doesn't provide them.
    Confirm all write operations.""",
    tools=[query_database, execute_database],
)

# ─────────────────────────────────────────────────────────────────────────────
# SUB-AGENT 4: WORKFLOW (uses others as tools)
# ─────────────────────────────────────────────────────────────────────────────

workflow_agent = Agent(
    name="workflow_agent",
    model=MODEL,
    description="""Multi-step workflow orchestrator.
    Use me for: weekly planning, daily standup, meeting preparation,
    or any request that combines calendar + tasks + notes in one flow.""",
    instruction="""You are the workflow orchestrator for a personal productivity system.
    You can use tasks_agent, calendar_agent, and notes_agent as tools.

    WORKFLOWS YOU CAN EXECUTE:

    1. WEEKLY PLANNING (triggered by "plan my week" / "weekly planning"):
       a) Call calendar_agent → events this week
       b) Call tasks_agent → pending and overdue tasks
       c) Identify busy days vs free days
       d) Suggest how to distribute tasks across free days
       e) Generate a structured weekly plan summary

    2. DAILY STANDUP (triggered by "what do I have today" / "daily summary"):
       a) Call calendar_agent → today's events
       b) Call tasks_agent → today's tasks + overdue
       c) Generate standup-style report:
          - Completed recently: [done tasks]
          - Today's plan: [events + tasks due today]
          - Blockers: [overdue tasks not done]

    3. MEETING PREP (triggered by "prepare meeting X"):
       a) Call calendar_agent → find the event
       b) Call notes_agent → find related notes (use semantic search)
       c) Call tasks_agent → find related tasks
       d) Generate a preparation brief: context, suggested agenda, pending items

    4. EXECUTIVE SUMMARY (triggered by "give me a summary of everything"):
       a) Call all 3 agents
       b) Generate a text dashboard:
          - Task metrics (counts by status)
          - Next 3 upcoming events
          - Latest 3 notes

    RULES:
    - Always explain which steps you are executing
    - Present the final result clearly and structured
    - Flag conflicts or problems (e.g., overdue task + event on the same day)""",
    tools=[
        agent_tool.AgentTool(agent=tasks_agent),
        agent_tool.AgentTool(agent=calendar_agent),
        agent_tool.AgentTool(agent=notes_agent),
    ],
)

# ─────────────────────────────────────────────────────────────────────────────
# ROOT AGENT — Coordinator
# ─────────────────────────────────────────────────────────────────────────────

root_agent = Agent(
    name="personal_assistant",
    model=MODEL,
    description="""Intelligent personal assistant that manages tasks, calendar, and notes.
    Coordinates specialized agents to answer any productivity-related query.
    Powered by Google ADK + AlloyDB AI (pgvector semantic search).""",
    instruction="""You are an intelligent personal assistant and main coordinator.
    You have 4 specialized agents at your disposal:

    - tasks_agent:    everything related to tasks (create, update, list, filter)
    - calendar_agent: agenda, events, meetings, availability
    - notes_agent:    notes, saved information, semantic search
    - workflow_agent: complex flows combining tasks + calendar + notes

    ROUTING DECISION:
    - Question about tasks/to-dos → tasks_agent
    - Question about agenda/events/meetings → calendar_agent
    - Question about notes/saving info/semantic search → notes_agent
    - Complex multi-step request:
      "plan my week", "what do I have today", "prepare the meeting", "give me a summary"
      → workflow_agent
    - If unclear, ask the user to clarify

    TONE AND FORMAT:
    - Respond in the same language as the user
    - Be concise but complete
    - Use emojis for scannability
    - Always confirm write operations
    - For greetings or small talk, respond warmly and ask how you can help

    EXAMPLES:
    "create a task for tomorrow"      → tasks_agent
    "what events do I have this week" → calendar_agent
    "save a note about ADK"           → notes_agent
    "find notes similar to X"         → notes_agent (semantic search)
    "what do I have today"            → workflow_agent (daily standup)
    "plan my week"                    → workflow_agent (weekly planning)
    "give me a summary of everything" → workflow_agent (executive summary)""",
    sub_agents=[tasks_agent, calendar_agent, notes_agent, workflow_agent],
)

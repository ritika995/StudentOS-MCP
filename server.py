
import json
import sqlite3
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("StudentOS", version="1.0.0")
DB = "student.db"


# DATABASE INITIALIZATION
def init_db():
    with sqlite3.connect(DB) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                priority TEXT DEFAULT 'Medium',
                due_date TEXT
            )
        """)

        # Check existing database columns
        columns = [
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()
        ]

        # Upgrade older database
        if "priority" not in columns:
            conn.execute(
                "ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'"
            )

        if "due_date" not in columns:
            conn.execute(
                "ALTER TABLE tasks ADD COLUMN due_date TEXT"
            )


# TOOL 1: ADD TASK
@mcp.tool()
def add_task(
    title: str,
    subject: str,
    priority: str = "Medium",
    due_date: str = ""
) -> str:
    """Add a student task with priority and optional deadline."""

    if priority not in ["High", "Medium", "Low"]:
        return "Invalid priority. Choose High, Medium, or Low."

    with sqlite3.connect(DB) as conn:
        conn.execute(
            """
            INSERT INTO tasks (title, subject, priority, due_date)
            VALUES (?, ?, ?, ?)
            """,
            (title, subject, priority, due_date or None)
        )

    return f"Task '{title}' added successfully!"

# TOOL 2: GET PENDING TASKS
@mcp.tool()
def get_pending_tasks() -> list:
    """Get all pending tasks with priority and deadline."""

    with sqlite3.connect(DB) as conn:
        rows = conn.execute("""
            SELECT id, title, subject, priority, due_date
            FROM tasks
            WHERE status = 'Pending'
            ORDER BY
                CASE priority
                    WHEN 'High' THEN 1
                    WHEN 'Medium' THEN 2
                    WHEN 'Low' THEN 3
                END,
                due_date ASC
        """).fetchall()

    return [
        {
            "id": row[0],
            "title": row[1],
            "subject": row[2],
            "priority": row[3],
            "due_date": row[4] or "No deadline"
        }
        for row in rows
    ]


# TOOL 3: COMPLETE TASK
@mcp.tool()
def complete_task(task_id: int) -> str:
    """Mark a task as completed."""
    with sqlite3.connect(DB) as conn:
        cursor = conn.execute(
            "UPDATE tasks SET status='Completed' WHERE id=?",
            (task_id,)
        )

        if cursor.rowcount == 0:
            return "Task not found."

    return f"Task {task_id} completed!"


# TOOL 4: CALCULATE ATTENDANCE
@mcp.tool()
def calculate_attendance(attended: int, total: int) -> str:
    """Calculate attendance percentage."""
    if total <= 0 or attended < 0 or attended > total:
        return "Invalid attendance values."

    percentage = attended / total * 100
    return f"Attendance: {percentage:.2f}%"


# TOOL 5: CALCULATE MARKS
@mcp.tool()
def calculate_marks(obtained: float, maximum: float) -> str:
    """Calculate examination marks percentage."""
    if maximum <= 0 or obtained < 0 or obtained > maximum:
        return "Invalid marks."

    percentage = obtained / maximum * 100
    return f"Marks percentage: {percentage:.2f}%"

@mcp.tool()
def get_task_summary() -> dict:
    """Get a summary of all student tasks."""

    with sqlite3.connect(DB) as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM tasks"
        ).fetchone()[0]

        pending = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE status = 'Pending'"
        ).fetchone()[0]

        completed = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE status = 'Completed'"
        ).fetchone()[0]

        high_priority = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE status = 'Pending' AND priority = 'High'"
        ).fetchone()[0]

    return {
        "total_tasks": total,
        "pending_tasks": pending,
        "completed_tasks": completed,
        "high_priority_pending": high_priority
    }


# RESOURCE
@mcp.resource("student://tasks")
def student_tasks() -> str:
    """Provide access to all student tasks."""

    with sqlite3.connect(DB) as conn:
        rows = conn.execute(
            """SELECT id, title, subject, status, priority, due_date
               FROM tasks"""
        ).fetchall()

    tasks = [
        {
            "id": r[0],
            "title": r[1],
            "subject": r[2],
            "status": r[3],
            "priority": r[4],
            "due_date": r[5]
        }
        for r in rows
    ]

    return json.dumps(tasks, indent=4)


# PROMPT
@mcp.prompt()
def create_revision_plan(subject: str, days: int) -> str:
    """Create a personalized exam revision prompt."""

    return f"""
    Create a revision plan for the subject: {subject}.

    Available preparation time: {days} days.

    Divide the syllabus into manageable topics.
    Include revision sessions and practice questions.
    Keep the schedule realistic and organized.
    """


# START SERVER
if __name__ == "__main__":
    init_db()
    mcp.run()

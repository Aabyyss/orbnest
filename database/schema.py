"""
Database Schema Definition and Initializer
Defines DDL tables, constraints, and indexes for the Command Center.
"""

from database.connection import db_session

SCHEMA_SQL = """
-- Tasks Table
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High', 'Urgent')),
    status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'In Progress', 'Completed')),
    due_date TEXT NOT NULL, -- ISO-8601 YYYY-MM-DD
    created_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_due_date ON tasks(due_date);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);

-- Expenses & Income Table
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK(type IN ('Expense', 'Income')),
    category TEXT NOT NULL,
    amount REAL NOT NULL CHECK(amount >= 0),
    date TEXT NOT NULL, -- ISO-8601 YYYY-MM-DD
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date);
CREATE INDEX IF NOT EXISTS idx_expenses_type ON expenses(type);
CREATE INDEX IF NOT EXISTS idx_expenses_category ON expenses(category);

-- Habits Master Table
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    frequency TEXT NOT NULL DEFAULT 'Daily' CHECK(frequency IN ('Daily', 'Weekly')),
    target_count INTEGER NOT NULL DEFAULT 1 CHECK(target_count > 0),
    created_at TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_habits_active ON habits(is_active);

-- Habit Daily Logs Table
CREATE TABLE IF NOT EXISTS habit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    date TEXT NOT NULL, -- ISO-8601 YYYY-MM-DD
    completed_count INTEGER NOT NULL DEFAULT 1 CHECK(completed_count >= 0),
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE,
    UNIQUE(habit_id, date)
);

CREATE INDEX IF NOT EXISTS idx_habit_logs_date ON habit_logs(date);
CREATE INDEX IF NOT EXISTS idx_habit_logs_habit_id ON habit_logs(habit_id);

-- Document Metadata & Full Text Table
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL, -- bytes
    content_text TEXT NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 1,
    uploaded_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_documents_filename ON documents(filename);

-- Document Chunks for Retrieval-Augmented Context
CREATE TABLE IF NOT EXISTS document_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,
    metadata_json TEXT DEFAULT '{}',
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_document_chunks_doc_id ON document_chunks(document_id);

-- Conversational AI Chat History Table
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL DEFAULT 'default',
    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    context_sources TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);

-- Study & Focus Sessions Table
CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK(duration_minutes >= 0),
    session_type TEXT NOT NULL DEFAULT 'Pomodoro' CHECK(session_type IN ('Pomodoro', 'Short Break', 'Long Break', 'Stopwatch', 'Deep Work', 'Custom Timer')),
    partner_type TEXT NOT NULL DEFAULT 'Rabbit' CHECK(partner_type IN ('Rabbit', 'Fox', 'Koala', 'AI Robot')),
    notes TEXT DEFAULT '',
    date TEXT NOT NULL, -- ISO-8601 YYYY-MM-DD
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_study_sessions_date ON study_sessions(date);
CREATE INDEX IF NOT EXISTS idx_study_sessions_subject ON study_sessions(subject);

-- Study Preferences (daily goal, companion, presets, active session)
CREATE TABLE IF NOT EXISTS study_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Daily focus goal history: one row per day the goal changed, so a past day
-- keeps being scored against the goal that was active on that day.
CREATE TABLE IF NOT EXISTS study_goal_history (
    effective_date TEXT PRIMARY KEY, -- ISO-8601 YYYY-MM-DD, the goal applies from this day on
    goal_minutes INTEGER NOT NULL,
    updated_at TEXT NOT NULL
);

-- Per-subject study targets: deadline plus the hours needed to finish it
CREATE TABLE IF NOT EXISTS study_targets (
    subject TEXT PRIMARY KEY,
    target_date TEXT NOT NULL,      -- ISO-8601 YYYY-MM-DD
    estimated_minutes INTEGER NOT NULL CHECK(estimated_minutes > 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Optional link between a study session and the document being studied
CREATE TABLE IF NOT EXISTS study_session_documents (
    session_id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL,
    FOREIGN KEY (session_id) REFERENCES study_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- iPad-style Notes Table
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT DEFAULT '',
    folder TEXT NOT NULL DEFAULT 'Notes',
    is_pinned INTEGER NOT NULL DEFAULT 0,
    color TEXT DEFAULT '#fef08a',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_notes_folder ON notes(folder);
CREATE INDEX IF NOT EXISTS idx_notes_updated_at ON notes(updated_at);

-- Monthly Budgets per Category
CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    monthly_limit REAL NOT NULL CHECK(monthly_limit >= 0),
    created_at TEXT NOT NULL,
    UNIQUE(category)
);

-- Streak Freezes for Habits
CREATE TABLE IF NOT EXISTS streak_freezes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    used_date TEXT NOT NULL, -- ISO-8601 YYYY-MM-DD
    created_at TEXT NOT NULL,
    FOREIGN KEY (habit_id) REFERENCES habits(id) ON DELETE CASCADE,
    UNIQUE(habit_id, used_date)
);

-- Nova Memory & Strategic User Goals
CREATE TABLE IF NOT EXISTS user_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    target_date TEXT,
    category TEXT DEFAULT 'General',
    status TEXT DEFAULT 'Active',
    created_at TEXT NOT NULL
);

-- Companion Customizations (Outfits, Mood, Level)
CREATE TABLE IF NOT EXISTS companion_customizations (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

-- Flashcards Generated from Documents
CREATE TABLE IF NOT EXISTS document_flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    page_number INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);

-- Quizzes Generated from Documents
CREATE TABLE IF NOT EXISTS document_quizzes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    options_json TEXT NOT NULL,
    answer_index INTEGER NOT NULL,
    explanation TEXT DEFAULT '',
    page_number INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE
);
"""


def init_db() -> None:
    """Creates the base tables, then applies any pending schema migrations."""
    from database.migrations import run_migrations

    with db_session() as conn:
        conn.executescript(SCHEMA_SQL)
        run_migrations(conn)


if __name__ == "__main__":
    init_db()
    print("Database schema successfully initialized.")

# ⚡ AI-Powered Personal Command Center

An enterprise-grade, intelligent desktop and web command center that serves as your personal assistant, productivity tracker, expense analyzer, document intelligence hub, and habit-monitoring platform.

Built with **Python**, **Streamlit**, **SQLite**, **Pandas**, **Plotly**, **PyMuPDF**, and **OpenAI**.

---

## 🌟 Key Capabilities

### 1. ⚡ Executive Dashboard
- **Real-Time KPI Cards**: Active tasks, overdue count, monthly net cash flow, and habit completion percentages.
- **Cash Flow Trends**: Interactive Plotly bar visualizations comparing monthly income versus expenditures.
- **Productivity Velocity Gauge**: Radial indicator displaying task completion progress.
- **Smart Notification Stack**: Alerts for overdue deadlines, upcoming deliverables, and habit reminders.

### 2. 📋 Task & Priority Management
- Full CRUD operations: Create, edit, prioritize, schedule, and mark tasks complete.
- **Deadline Intelligence**: Automated calculation of overdue items and upcoming deliverable countdowns.
- **Priority Matrix**: `Urgent`, `High`, `Medium`, and `Low` classifications with custom badges.
- **Multi-Factor Filtering**: Instant filtering by status, priority level, text search, and sorting.

### 3. 💰 Financial Intelligence & Expense Tracker
- **Income & Expense Ledger**: Detailed transaction tracking with dates, merchants, and categories.
- **Automated Heuristic Categorization**: Intelligently infers transaction categories based on description keywords as you type.
- **Visual Analytics**: Interactive Donut chart breakdown by category and 6-month historical trend analysis.
- **Financial Metrics**: Instant calculation of monthly income, total expenses, net savings, and savings rate percentage.

### 4. 🎯 Habit Tracking & Streak Engine
- **Custom Routines**: Daily or weekly frequency targets with custom counts.
- **7-Day Interactive Matrix**: Visual rolling window table with instant check-in toggles.
- **Streak Calculation Algorithm**: Computes both active current streaks and all-time longest streaks.
- **Discipline Analytics**: Calculates daily completion percentages and habit adherence rates.

### 5. 📄 Document Intelligence (PyMuPDF)
- **Multi-Format Ingestion**: Upload `.pdf` and `.txt` files directly into SQLite.
- **Automated Chunking**: Sliding-window text chunker (400 words with 50-word overlap) preserving semantic context.
- **Document Q&A**: Ask natural language questions against uploaded files with keyword/semantic chunk retrieval.
- **Executive Summaries**: One-click extraction of key takeaways and critical points.

### 6. 🚨 Smart Notification Engine
- **Proactive Alerts**:
  - `Danger`: Overdue tasks, deficit spending.
  - `Warning`: Deadlines due today or tomorrow.
  - `Info`: Incomplete daily habits.
  - `Success`: 100% daily habit completion.
- **Automated Daily Briefing**: Synthesizes a cohesive executive summary paragraph of the user's current day.

### 7. 🤖 AI Executive Chief of Staff
- **Live State Awareness**: Injects real-time database state (overdue tasks, pending priorities, monthly finances, habit streaks, document chunks) directly into the AI context window.
- **Multi-Turn Conversational Memory**: Stores conversation history in SQLite for seamless context retention.
- **Zero-Crash Offline Intelligence**: If no OpenAI API key is configured or network is offline, automatically activates a built-in deterministic assistant to answer task, financial, habit, and document queries without errors.

### 8. 🎙️ Multilingual Voice Agent (Urdu, Saraiki, English, Korean)
- **4-Language Fluidity**: Full bidirectional understanding and vocal speech in:
  - 🇵🇰 **Urdu (اردو)**: Shusta Nastaliq & Roman Urdu
  - 🌾 **Saraiki (سرائیکی)**: Authentic regional vocabulary (تہاݙا، میݙا، کیویں، کم کار) and Perso-Arabic phonetics
  - 🇰🇷 **Korean (한국어)**: Natural polite conversational Korean (존댓말 / 해요체)
  - 🇺🇸 **English**: Executive, voice-friendly brevity
- **Microphone Recording & Whisper STT**: Directly record voice queries via `st.audio_input` with automated transcription.
- **Audio Speech Synthesis (TTS)**: Listens to responses with OpenAI TTS and gTTS audio playback.
- **Context-Aware Intent Engine**: Voice queries directly query tasks, finances, habits, and deadlines.

---

## 🏗️ Architecture & Project Structure

```
AI-Powered Personal Command Center/
├── app.py                      # Main Streamlit application & view routing
├── requirements.txt            # Production dependencies
├── .env.example                # Environment variable template
├── README.md                   # System documentation
│
├── config/
│   ├── __init__.py
│   └── settings.py             # Path resolution, constants, environment settings
│
├── database/
│   ├── __init__.py
│   ├── connection.py           # SQLite connection context manager (WAL mode, FKs)
│   └── schema.py               # DDL schemas & automated table initialization
│
├── services/
│   ├── __init__.py
│   ├── task_service.py         # Task business logic, CRUD & metrics
│   ├── expense_service.py      # Expense tracking, budget calculation, category inference
│   ├── habit_service.py        # Habit tracking, streak engine & matrices
│   ├── document_service.py     # PyMuPDF ingestion, chunking & retrieval
│   ├── notification_service.py # Alert engine (deadlines, overdues, briefings)
│   ├── analytics_service.py    # Plotly interactive visualization builders
│   ├── ai_service.py           # OpenAI client, dynamic prompt context & offline fallback
│   └── voice_service.py        # Speech-to-text, TTS & multilingual agent (Urdu/Saraiki/EN/KO)
│
├── ui/
│   ├── __init__.py
│   ├── styles.py               # Commercial SaaS dark theme stylesheet
│   ├── components.py           # Reusable metric cards, banners, and badges
│   └── views/
│       ├── __init__.py
│       ├── dashboard_view.py   # Primary executive overview
│       ├── tasks_view.py       # Task board and deadline manager
│       ├── expenses_view.py    # Financial tracker and spending charts
│       ├── habits_view.py      # Habit matrix and streak tracker
│       ├── documents_view.py   # Document library and Q&A engine
│       ├── assistant_view.py   # Conversational AI chat interface
│       └── voice_view.py       # Multilingual Voice Agent interface
│
├── data/
│   └── command_center.db       # Persistent SQLite database (auto-created)
│
└── tests/
    ├── __init__.py
    ├── test_core_services.py   # Task, Expense, and Habit unit tests
    ├── test_all_services.py    # Document, Notification, Analytics, and AI tests
    └── test_voice_service.py   # Multilingual Voice Agent unit & integration tests
```

---

## 🚀 Quickstart Guide

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Add your OpenAI API key:
```env
OPENAI_API_KEY=sk-proj-...
OPENAI_MODEL=gpt-4o-mini
```
*(Note: You can also enter or update your API key directly inside the application's sidebar settings drawer at any time!)*

### 3. Launch the Application
```bash
streamlit run app.py
```

### 4. Explore with Demo Data
Click **"🛠️ Sample Data Tools"** -> **"🌱 Populate Sample Data"** in the sidebar to populate realistic tasks, expenses, and habits in seconds to test the charts and assistant immediately.

### 5. Running the Automated Test Suite
Run all unit and integration tests across all services:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 🛡️ Reliability & Security Principles
- **No Hardcoded Secrets**: Secrets are loaded via `.env` or session inputs; never stored in code.
- **SQL Injection Prevention**: All SQL queries use strict parameter substitution (`?`).
- **Data Integrity**: Foreign keys (`PRAGMA foreign_keys = ON;`) and cascading deletes prevent orphaned records.
- **High Concurrency**: SQLite WAL mode (`PRAGMA journal_mode = WAL;`) supports simultaneous reads and writes.

---

## 🆕 What's new in v1.2.0

### 📅 Today — one page for the day
New sidebar workspace that collects **overdue tasks, what is due today and tomorrow, habit check-ins, focus progress, budget warnings and recurring commitments** in one place, with a one-click **`.ics` calendar export** (Google Calendar, Apple Calendar, Outlook).

### 🔁 Recurring commitments
Rent, salary, a weekly review or a daily standup can now repeat **Daily / Weekly / Monthly**. Occurrences are written lazily as normal tasks and expenses the next time the app opens, so budgets, dashboards and notifications keep working unchanged — no background process required.

### 💾 Backup & restore
Download the whole account as a single `.zip` (database + manifest) from **Account & Security**, and restore it later. A restore validates the archive, refuses backups belonging to another account, and keeps a `*.pre-restore-*.db` safety copy of your current data.

### ⏱️ Tasks and focus sessions are linked
A logged session can name the task it belonged to; the task board then shows **how much real focus time** each commitment received, and that task is completed with the session.

### 🔔 Budget alerts
Category budgets now feed the notification engine, so **"Groceries 92% used"** or **"Housing budget exceeded"** appears on the dashboard instead of only inside the Finance page.

### 💱 One currency everywhere
A single display-currency setting (PKR or USD) is used by the dashboard, the daily briefing, notifications, budgets and the finance page — no more `$` next to `Rs.`.

### 🔐 Account hardening
- **Sign out of every device** revokes all saved tokens at once.
- **Login throttling**: five failed attempts pause sign-in for ten minutes.
- **Password recovery** for a lost password, run locally:
  ```bash
  python tools/reset_password.py           # list accounts
  python tools/reset_password.py <username>
  ```
- Session tokens are also stored in a cookie, so opening the bare address no longer signs you out. The `?s=` parameter is only removed once the cookie has been read back successfully.
- The dead `<head>`/PWA block was removed: Streamlit renders markdown inside `<body>`, so those tags never took effect.

### 🧱 Schema migrations
`init_db()` now tracks a `PRAGMA user_version` and applies numbered steps from `database/migrations.py`, so future columns and tables reach existing databases safely. Every step is idempotent.

### 🧰 Developer tooling
```bash
pip install ruff
ruff check .                                  # syntax + undefined names
python -m unittest discover -s tests -p "test_*.py"
```
A GitHub Actions workflow (`.github/workflows/tests.yml`) runs the linter and the full suite on every push, and `pyproject.toml` pins the ruff configuration.

### ⚡ Dashboard caching
The dashboard's aggregate reads are cached with `st.cache_data`, keyed on the account's database path plus its WAL signature, so numbers refresh the moment anything is written and two signed-in accounts never share cache entries.

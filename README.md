# Orbnest — AI-Powered Personal Command Center

**A local-first command center for tasks, money, habits, focus and study — nine workspaces, one private SQLite database, no cloud account required.**

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.35%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/storage-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/tests-168%20passing-2E7D5B)](#testing--ci)
[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/tests.yml)

![Orbnest executive dashboard](assets/screenshots/dashboard.jpg)

Orbnest is a desktop-class personal operating system built with Streamlit and SQLite.
It keeps your commitments, cash flow, routines, documents and study sessions in a single
file you own, and it degrades gracefully: every AI feature has a deterministic offline
path, so nothing breaks without an API key or a network connection.

---

## Table of contents

- [Why Orbnest](#why-orbnest)
- [Screenshots](#screenshots)
- [Feature tour](#feature-tour)
  - [Today — one page for the day](#today--one-page-for-the-day)
  - [Hydration reminders](#hydration-reminders)
  - [Tasks, archiving and CSV import](#tasks-archiving-and-csv-import)
  - [Financial intelligence](#financial-intelligence)
  - [Habits and streaks](#habits-and-streaks)
  - [Study and focus partner](#study-and-focus-partner)
  - [Documents, search and spaced repetition](#documents-search-and-spaced-repetition)
  - [Notes](#notes)
  - [AI Nova](#ai-nova)
  - [Works across every workspace](#works-across-every-workspace)
  - [Phones and tablets](#phones-and-tablets)
- [Architecture](#architecture)
- [Data model and migrations](#data-model-and-migrations)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [Testing and CI](#testing--ci)
- [Security and privacy](#security-and-privacy)
- [Changelog](#changelog)
- [Roadmap](#roadmap)

---

## Why Orbnest

| | |
|---|---|
| **Local-first** | Every account is one SQLite file under `data/users/`. Nothing leaves the machine unless you configure an AI provider. |
| **Multi-account** | Each account has an isolated database, its own preferences and its own login. Two people can share one install without seeing each other's data. |
| **Complete, not scattered** | Tasks, budgets, routines, documents, notes, focus sessions and study deadlines share one data model, so notifications and the daily briefing can reason across all of them. |
| **Honest failure modes** | No API key, no problem: AI Nova falls back to a deterministic assistant. No SQLite FTS5, no problem: document search falls back to a keyword scorer. |
| **Tested** | 168 unit, integration and view-rendering tests, run by GitHub Actions on every push. |

---

## Screenshots

| Today — agenda, hydration and review queue | Task board |
|---|---|
| ![Today](assets/screenshots/today.jpg) | ![Tasks](assets/screenshots/tasks.jpg) |

| Financial intelligence | Habit matrix |
|---|---|
| ![Finance](assets/screenshots/finance.jpg) | ![Habits](assets/screenshots/habits.jpg) |

| Document intelligence | iPad Notes |
|---|---|
| ![Documents](assets/screenshots/documents.jpg) | ![Notes](assets/screenshots/notes.jpg) |

<details>
<summary><strong>Phone layout</strong> — 390 px wide, real interaction targets</summary>

![Orbnest on a phone](assets/screenshots/today-phone.png)

</details>

---

## Feature tour

### Today — one page for the day

The Today workspace gathers everything that needs attention into one scroll:
overdue and due-today tasks, habit check-ins, focus progress, budget warnings,
recurring commitments that fire today, the flashcard review queue, a 30/60/90-day
cash-flow forecast and a weekly review with a portable Markdown export.

A one-click **`.ics` export** puts the same agenda into Google Calendar, Apple
Calendar or Outlook.

### Hydration reminders

Water is tracked like anything else in Orbnest: a log of drinks, a daily goal and
a reminder cadence — **every two hours by default**, with the option to change it.

![Hydration reminder](assets/screenshots/hydration-reminder.jpg)

- **Full options, not a fixed timer.** Interval presets from 30 minutes to 4 hours
  plus a custom value (15–480 minutes), glass size (100–1000 ml), daily goal
  (0.5–6 L), quiet hours with configurable start and end, and an on/off switch.
- **Reminders that actually arrive.** The app checks the schedule on every run and,
  while a tab is open, once a minute via a Streamlit fragment — so a two-hour
  cadence fires without you clicking anything. A toast appears in the corner and
  the same reminder joins the dashboard notification stack.
- **No double-firing.** Showing a reminder advances the schedule; logging a drink
  restarts the clock from that moment.
- **Snooze with a purpose.** 15/30/60-minute snooze, "test reminder" to preview the
  notification, undo for a misclick, and a clear-today action.
- **Progress you can read.** Today's total, percentage of goal, glasses, streak of
  consecutive days at goal, and the last seven days at a glance.
- **Skip today, or forgive a day.** "Skip today" silences the rest of the day
  without turning reminders off; one grace day a week keeps a long streak alive
  after a single missed day.

### Desktop reminders (tray agent)

A reminder that only fires while a browser tab is open is a reminder you will
miss. `tools/tray_agent.py` runs beside the app and delivers the same reminders as
native Windows toasts.

```bash
tray.bat                                         # or: python tools/tray_agent.py
python tools/tray_agent.py --install-autostart   # start with Windows
python tools/tray_agent.py --once --dry-run      # see what is due right now
```

- **One schedule, two front ends.** The agent and the open tab read the same
  `hydration_next_reminder`; whichever fires first advances it, so you never get
  the same reminder twice.
- **Every account on the machine.** It walks `data/users/*.db` (using the auth
  store for display names) and notifies with the account name attached.
- **A daily task digest.** Once a day, after a configurable hour (default 08:00),
  one toast lists overdue and due-today tasks. Set the hour in *Today →
  🖥️ Desktop reminders*.
- **Quiet hours are respected.** Nothing fires overnight, including the digest.
- **No new runtime dependency.** Toasts are sent through the Windows Runtime from
  PowerShell; the tray icon is drawn with `pystray` when it is installed and the
  agent runs quietly in the background when it is not.
- **Safe on old accounts.** A database that has not been opened since the hydration
  release simply produces no water reminder until the app migrates it.

### Quick capture

One sidebar line becomes the right record, without opening a form:

| You type | You get |
|---|---|
| `spent 1,400 on groceries` | Expense, auto-categorised as *Food & Dining* |
| `income 5,000 salary` | Income in the *Salary* category |
| `task pay rent fri !urgent` | Urgent task due Friday |
| `water 300` / `water` | 300 ml, or one glass at your configured size |
| `focus 45 math` | A 45-minute focus session on Maths |

Parsing is deterministic — no AI provider, no network, the same sentence always
produces the same record — and it understands `today`, `tomorrow`, weekday names,
ISO dates, commas in amounts and `!`/`!!` for priority.

### Tasks, archiving and CSV import

Full CRUD with four priorities, status workflow, due dates, keyword search and
sorting. Completed tasks can be **archived** instead of deleted — they leave the
board, metrics and notifications but stay restorable. Tasks can also be imported
from CSV with row-level validation, and a focus session can name the task it
belongs to so the board shows real time invested.

### Financial intelligence

Income and expense ledger with heuristic category suggestion, monthly budgets per
category, a category donut, a six-month cash-flow chart, a savings-rate metric and
CSV import. Budget thresholds feed the notification engine, so *"Housing 92% used"*
appears on the dashboard, not just inside Finance.

### Habits and streaks

Daily or weekly habits with target counts, a 7-day check-in matrix, current and
longest streaks, streak freezes, a 16-week consistency heatmap and adherence
percentages.

### Study and focus partner

Pomodoro, deep-work and custom timers with an animated companion, custom clock
presets, per-subject deadlines with a pace forecast (*"you need 42 min/day"*), a
daily focus goal with history, and streaks. Sessions can link to a document being
studied.

### Documents, search and spaced repetition

Upload PDFs and text files; they are chunked (400 words, 50-word overlap) and
indexed in **SQLite FTS5** with sync triggers and a keyword-scorer fallback.
Ask questions against the library, generate summaries and flashcards, and review
the cards on an **SM-2 schedule** — graded answers set the next due date, so the
queue in Today is always the right size.

### Notes

Apple-Notes-style notes with folders, pinning and colours, included in global
search.

### AI Nova

A conversational assistant with live state awareness — overdue tasks, pending
priorities, monthly finances, habit streaks and document context all go into the
prompt. Multi-turn history is stored per account. Supported engines:

| Provider | Cost | Notes |
|---|---|---|
| Built-in offline intelligence | Free | Deterministic answers and actions, no key, no network |
| Groq | Free tier | Llama 3.3 70B and friends, very fast |
| OpenRouter | Free models | Open-source models behind one key |
| Ollama | Free | Runs locally on your machine |
| OpenAI | Paid | GPT-4o / GPT-4o-mini |

The multilingual voice agent (Urdu, Saraiki, Korean, English) records from the
microphone, transcribes and answers with speech synthesis.

### Reports, patterns and detection

- **Monthly report** — a printable, self-contained HTML month-in-review: tasks,
  focus, habit coverage, money, water and a per-day table. Download it, print to
  PDF, keep it.
- **Recurring detection** — repeated expenses with a steady weekly or monthly
  cadence are offered as *"looks recurring"*; one click turns the pattern into a
  real recurring bill that feeds the forecast.
- **Patterns** — what a good day looks like *for you*: habit completion on focus
  days, spending on deep-work days, focus on water-goal days, and your strongest
  weekday. Suppressed until there is enough history, and worded as observation,
  never causation.

### Works across every workspace

- **Search everything** — one sidebar box searches tasks, notes, finance,
  documents, habits and flashcards, with buttons that jump straight to the hit.
- **Quick capture** — a second sidebar box turns one sentence into a task,
  expense, drink or focus session.
- **Smart notifications** — overdue work, deadlines, habit gaps, budget breaches,
  study pace, recurring commitments and hydration, ranked by severity.
- **Diagnostics** — a 🩺 System health & logs drawer reports schema version,
  database size, row counts, last backup and the most recent log lines.
- **Backups** — download the whole account as a `.zip` and restore it later with
  validation and a pre-restore safety copy.
- **Recurring commitments** — rent, salary or a weekly review repeat daily,
  weekly or monthly, written lazily as ordinary rows so every other feature keeps
  working.
- **Two themes** — Cozy Cream and Midnight Velvet, driven from one stylesheet.

### Phones and tablets

The layout collapses to a single column under 820 px, the sidebar becomes a
drawer at `min(88vw, 420px)`, metric tiles shrink to compact rows, forms get
full-width submit buttons, and focus rings, contrast and reduced-motion
preferences are respected.

---

## Architecture

```
app.py                     Entry point: auth gate, theme, sidebar, view routing
launcher.py                Convenience launcher (Windows: launch.bat)
config/settings.py         Paths, provider configuration, domain constants

database/
  connection.py            Per-account SQLite connection (WAL, foreign keys)
  schema.py                Base DDL + init_db()
  migrations.py            Versioned steps (PRAGMA user_version), currently v4
  auth.py                  Accounts, salted hashes, sessions, throttling

services/
  task_service.py          Tasks, metrics, archiving
  quick_capture.py         One-line natural-language capture
  reminder_engine.py       Headless reminder checks for the tray agent
  insights_service.py      Cross-module patterns
  recurring_detection.py   Spot repeated expenses, offer a bill
  expense_service.py       Ledger, budgets, currency, summaries
  habit_service.py         Habits, logs, streaks, heatmap
  document_service.py      PDF/TXT ingestion, chunking, FTS search, Q&A
  review_service.py        SM-2 scheduling, weekly review and export
  study_service.py         Sessions, goals, deadlines, pace
  notes_service.py         Notes and folders
  hydration_service.py     Water log, reminder schedule, notification
  forecast_service.py      Scheduled outflow and month projection
  import_service.py        Validated CSV import (transactions, tasks)
  search_service.py        Cross-module search
  recurring_service.py     Recurring rules and materialisation
  notification_service.py  Alert engine and daily briefing
  agenda_service.py        Today agenda and .ics export
  analytics_service.py     Plotly builders
  diagnostics.py           Append-only log and health snapshot
  preferences.py           Per-account settings (app_settings)
  ai_service.py            Provider client, prompt context, offline fallback
  ai_response.py           Deterministic assistant
  voice_service.py         Speech-to-text, TTS, intent handling
  backup_service.py        Account export and restore

ui/
  glass_theme.py           Cozy Cream theme, single source of colour
  dark_theme.py            Midnight Velvet theme
  auth_view.py             Sign-in and registration gate
  components.py            Metric tiles, banners, badges
  cache.py                 Account-scoped dashboard caches
  views/                   dashboard, today, tasks, expenses, habits,
                           documents, study, notes, assistant, voice

tests/                     Unit, integration and view-rendering suites
tools/tray_agent.py        Desktop reminder daemon (toasts + tray icon)
tools/reset_password.py    Local password recovery
tray.bat                   Starts the reminder agent
.github/workflows/tests.yml  ruff + full test suite on every push
```

Design rules the codebase follows:

1. **Services own the SQL.** Views and the AI layer call functions, never queries.
2. **Every account is a database.** `set_active_db(user_db_path(user))` happens
   once per run, before anything reads data.
3. **Schema changes are numbered migrations.** Never edited after shipping, always
   idempotent, always reversible in practice by re-running.
4. **Colour lives in one file.** `ui/glass_theme.py` is the only place that defines
   the palette; views use tokens and component classes.

---

## Data model and migrations

`init_db()` creates the base tables and then applies pending steps from
`database/migrations.py`, tracked in `PRAGMA user_version`:

| Version | Adds |
|---|---|
| 1 | Baseline marker for pre-migration databases |
| 2 | `recurring_rules`, `app_settings`, task link on study sessions |
| 3 | SM-2 columns on flashcards, `tasks.archived_at`, FTS5 over document chunks |
| 4 | `hydration_logs` for water tracking and reminder history |

Each step is written to be safe on a database that is already current, and the
whole upgrade runs inside the same transaction as table creation — so a failed
upgrade never leaves a half-migrated account.

---

## Getting started

**Requirements:** Python 3.11 or newer, on Windows, macOS or Linux.

```bash
# 1. Install
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Run
streamlit run app.py
```

On Windows you can also double-click `launch.bat`.

**3. Create an account.** The first screen asks for a username and password. Each
account gets its own database file, so signing in as someone else switches the
entire workspace.

**4. Optional demo data.** Sidebar → *🛠️ Sample Data Demo* → *🌱 Populate Sample
Data* fills an empty account with tasks, transactions and habits so every chart
has something to show.

Nothing else is required. The app runs with no API key, no `.env` file and no
network connection.

---

## Configuration

Copy `.env.example` to `.env` if you prefer file-based configuration; providers can
also be switched live from *Sidebar → ⚙️ AI Intelligence Engine*.

| Variable | Purpose |
|---|---|
| `AI_PROVIDER` | `Built-in Offline Intelligence`, `Groq`, `OpenRouter`, `Ollama` or `OpenAI` |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Paid OpenAI access |
| `GROQ_API_KEY`, `GROQ_MODEL` | Free Groq tier |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Free OpenRouter models |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Local Ollama endpoint |
| `COMMAND_CENTER_DB_PATH` | Override the database location |
| `COMMAND_CENTER_AUTH_DB`, `COMMAND_CENTER_USERS_DIR` | Keep accounts elsewhere (used by tests and demo instances) |
| `COMMAND_CENTER_LOG_DIR` | Where the diagnostics log is written |

Display currency (PKR or USD) is a per-account setting in *Account & Security* and
is applied by the dashboard, briefing, notifications, budgets and Finance page.

---

## Testing and CI

```bash
python -m unittest discover -s tests -p "test_*.py"    # 168 tests
pip install ruff && ruff check .                       # correctness lint
```

Suites cover core services, auth and session flows, study logic, notes, voice and
action parsing, the follow-up batch (archiving, SM-2, forecast, CSV import, search,
diagnostics), hydration reminders and their quiet hours, the tray reminder engine
(per-account scheduling, the daily digest, unmigrated databases), quick capture,
recurring detection, the monthly report, pattern insights, and a smoke test that
renders **all nine workspaces** for a seeded account — the test that caught two
views that could never render. Every test runs against a throwaway database in a
temp directory, so real accounts are never touched.

`tests.yml` runs ruff and the full suite on every push and pull request.

---

## Security and privacy

- **Per-account isolation.** Data lives in `data/users/<account>-<hash>.db`; the
  auth store holds only usernames, salts and password hashes.
- **Hashed passwords.** PBKDF2 with a per-account salt; the plaintext is never
  stored or logged.
- **Session hardening.** Opaque tokens in an HTTP cookie (plus a URL parameter for
  first navigation), revocable individually or all at once, with five-attempt
  login throttling and a local recovery tool (`tools/reset_password.py`).
- **Parameterised SQL everywhere.** No string-built queries, foreign keys on, WAL
  mode for concurrent reads.
- **Secrets stay out of the repo.** Keys come from `.env` or session input; `.env`,
  logs and uploaded files are gitignored.
- **Nothing phones home.** The only outbound calls are the AI provider you choose.

---

## Changelog

### v1.4.0 — reminders that reach you

- **Desktop tray agent** (`tools/tray_agent.py`, `tray.bat`, schema-free): Windows
  toasts for hydration and a once-a-day task digest, every account on the machine,
  quiet hours respected, optional tray icon and Windows autostart.
- **Quick capture**: one sidebar line becomes a task, expense, income, drink or
  focus session, parsed deterministically with no AI provider.
- **"Skip today"** for hydration plus one **grace day a week** so a single missed
  day does not reset a long streak.
- **Monthly report**: a printable, self-contained HTML month-in-review.
- **Recurring detection**: repeated expenses are offered as bills and become
  recurring rules in one click.
- **Patterns**: cross-module observations (focus vs habits, focus vs spending,
  water vs focus, strongest weekday) that stay silent until the data supports them.

### v1.3.0 — hydration, review and mobile

- **Hydration reminders** with a full option set, `hydration_logs` (schema v4),
  toasts, snooze, streaks and dashboard notifications.
- **Spaced repetition** (SM-2) for document flashcards, with a review queue on Today.
- **Weekly review** with a Markdown export, and a **cash-flow forecast** built from
  recurring rules.
- **CSV import** for transactions and tasks, with row-level validation.
- **Global search** across tasks, notes, finance, documents, habits and flashcards;
  document search now uses FTS5 when available.
- **Diagnostics**: an append-only log, a health snapshot and a sidebar drawer.
- **Task archiving** (restorable), so completed work leaves the board without
  losing history.
- **Accessibility and mobile pass**: drawer sizing, tap targets, focus rings,
  reduced-motion support and a compact metric layout under 820 px.

### v1.2.0 — the Today release

- Today workspace with agenda, calendar export and recurring commitments.
- Account backup/restore, budget alerts, one display currency, session hardening.
- Schema migrations introduced.

### Earlier

- Nine workspaces, multilingual voice agent, offline AI fallback, dark theme,
  study companion, document Q&A and analytics.

---

## Roadmap

Shortlisted next steps, roughly in build order (see the discussion in the project
notes for the reasoning):

1. **Bank CSV profiles** — saved column mappings per bank so imports need no edits.
2. **Encrypted backups** — protect the account archive before it leaves the machine.
3. **Shared spaces** — optional household budgets with per-member attribution.
4. **Keyboard-first navigation** — command palette and shortcuts (Streamlit limits
   global key capture, so this needs a custom component).
5. **Voice quick capture** — route the existing multilingual transcription into the
   quick-capture parser.
6. **Mobile install (PWA)** — offline shell and home-screen icon for the same app.
7. **Calendar two-way sync** — read events back, not just export `.ics`.
8. **Per-reminder schedules** — exact times ("08:00, 13:00, 18:00") alongside the
   interval, and per-weekday rules for the task digest.

---

<p align="center">
  <strong>Orbnest</strong> — your cozy space to stay on track.
</p>

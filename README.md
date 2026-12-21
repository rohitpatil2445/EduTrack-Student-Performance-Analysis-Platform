# EduTrack — Student Performance Analytics Platform

A full-stack academic analytics dashboard built with **Python**, **FastAPI**, **SQLite**, **Pandas**, and **Matplotlib**. EduTrack provides educators with actionable insights into student performance through interactive visualizations, a live SQL sandbox, and an AI-powered grade predictor.

---

## Features

- **Analytics Dashboard** — KPI cards (Total Students, Class Average, Top Subject, At-Risk Count) with Matplotlib charts rendered server-side
- **Student Records** — Full CRUD (Create, Read, Update, Delete) on students with grade history via a Report Card modal
- **SQL Sandbox** — Write and execute raw SELECT queries against the live SQLite database, with schema explorer and quick templates
- **Grade Predictor** — Adjust study hours, attendance, and midterm score with sliders to simulate a predicted final grade using Pandas linear regression
- **CSV Import / Export**
  - Export the full flat dataset as a CSV
  - Import a **student-only CSV** or a **full flat dataset CSV** (with subject and grade columns), with automatic chart regeneration
- **REST API** — All data is served via a FastAPI backend with CORS support

---

## Project Structure

```
student_performance_platform/
├── main.py            # Entry point: initializes DB, mounts static files, starts server
├── app.py             # FastAPI routes (students, grades, analytics, import/export, SQL)
├── analysis.py        # Pandas analytics: KPIs, chart generation, grade prediction
├── database.py        # SQLite schema, connection helper, and mock data seeder
├── test_backend.py    # Unit tests (database, pandas, KPIs, predictions, charts, imports)
├── requirements.txt   # Python dependencies
├── data/
│   └── student_performance.db   # SQLite database (auto-created on first run)
└── static/
    ├── index.html     # Frontend SPA
    ├── style.css      # Dark-slate premium UI styles
    ├── app.js         # Frontend JavaScript controller
    └── charts/        # Matplotlib PNG charts (auto-generated)
```

---

## Prerequisites

- **Python 3.9+**
- **pip** (comes with Python)

---

## Setup & Run

### 1. Clone / navigate to the project folder

```bash
cd student_performance_platform
```

### 2. (Optional but recommended) Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the server

```bash
python3 main.py
```

The server will:
- Initialize the SQLite database and seed it with 60 realistic mock students (only on first run)
- Generate the Matplotlib analytics charts
- Start Uvicorn at **http://127.0.0.1:8000**

### 5. Open the dashboard

Open your browser and go to:

```
http://127.0.0.1:8000
```

---

## Running Tests

```bash
python3 test_backend.py
```

Runs 6 unit tests covering:
- Database connection and schema
- Pandas data loading
- KPI calculations
- Grade prediction model
- Matplotlib chart export
- CSV import endpoints (student-only and flat dataset formats)

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/stats` | KPI summary (total students, class average, etc.) |
| POST | `/api/dashboard/charts/generate` | Regenerate Matplotlib charts |
| GET | `/api/students` | List students (supports `search`, `grade_level`, `is_at_risk` filters) |
| POST | `/api/students` | Create a new student |
| GET | `/api/students/{id}` | Get student details + grade history |
| PUT | `/api/students/{id}` | Update student details |
| DELETE | `/api/students/{id}` | Delete student (cascades grade records) |
| POST | `/api/students/{id}/grades` | Add a grade record to a student |
| POST | `/api/sql/run` | Execute a SELECT query in the SQL sandbox |
| GET | `/api/analytics/predict` | Predict final grade (params: `study_hours`, `attendance_rate`, `midterm_grade`) |
| GET | `/api/export` | Download full dataset as CSV |
| POST | `/api/import` | Upload a CSV to import students and/or grade records |

---

## CSV Import Formats

### Format 1 — Students Only

```
first_name,last_name,gender,grade_level,attendance_rate,enrollment_year
John,Doe,Male,Junior,92.5,2025
```

### Format 2 — Full Dataset (Students + Grades)

Columns `subject_name` and `final_grade` trigger automatic grade import. Students are matched by name + enrollment year; duplicates are upserted.

```
student_name,gender,grade_level,attendance_rate,enrollment_year,subject_name,midterm_grade,final_grade,study_hours_per_week,semester
John Doe,Male,Junior,92.5,2025,Mathematics,80.0,87.5,8.0,Fall 2024
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite (via `sqlite3`) |
| Data Analysis | Pandas, NumPy |
| Visualizations | Matplotlib |
| Frontend | HTML5, Vanilla CSS, Vanilla JS |
| Icons & Fonts | Font Awesome 6, Google Fonts (Inter, Outfit) |

---

## Notes

- The database is seeded with **60 mock students** on first launch using a fixed random seed for reproducibility
- Charts are saved as PNG files and served statically. They regenerate automatically after any data modification
- The SQL Sandbox only allows `SELECT` queries for safety
- The server runs with `reload=True` by default, so file changes are picked up automatically during development

import os
import sqlite3
import random

DATABASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DATABASE_PATH = os.path.join(DATABASE_DIR, "student_performance.db")

def get_db_connection():
    """Establishes and returns a connection to the SQLite database."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema and seeds mock data if empty."""
    os.makedirs(DATABASE_DIR, exist_ok=True)
    conn = get_db_connection()
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Create students table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        gender TEXT NOT NULL,
        grade_level TEXT NOT NULL,
        attendance_rate REAL NOT NULL,
        enrollment_year INTEGER NOT NULL
    );
    """)

    # Create subjects table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_name TEXT UNIQUE NOT NULL
    );
    """)

    # Create grades table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS grades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        midterm_grade REAL NOT NULL,
        final_grade REAL NOT NULL,
        study_hours_per_week REAL NOT NULL,
        semester TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
        FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE
    );
    """)

    conn.commit()

    conn.commit()
    conn.close()
    print("Database schema initialized. Ready for CSV import.")

def seed_data(conn):
    cursor = conn.cursor()

    # Seed subjects
    subjects = ['Mathematics', 'Science', 'English', 'History', 'Computer Science']
    for subject in subjects:
        cursor.execute("INSERT OR IGNORE INTO subjects (subject_name) VALUES (?);", (subject,))
    
    # Retrieve subject IDs
    cursor.execute("SELECT id, subject_name FROM subjects;")
    subject_map = {row['subject_name']: row['id'] for row in cursor.fetchall()}

    # Lists of first and last names for seeding
    first_names_m = ['James', 'John', 'Robert', 'Michael', 'William', 'David', 'Richard', 'Joseph', 'Thomas', 'Charles', 'Daniel', 'Matthew', 'Anthony', 'Mark', 'Donald']
    first_names_f = ['Mary', 'Patricia', 'Jennifer', 'Linda', 'Elizabeth', 'Barbara', 'Susan', 'Jessica', 'Sarah', 'Karen', 'Lisa', 'Nancy', 'Betty', 'Sandra', 'Margaret']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Gonzalez', 'Wilson', 'Anderson', 'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin']

    genders = ['Male', 'Female']
    grade_levels = ['Freshman', 'Sophomore', 'Junior', 'Senior']
    semesters = ['Fall 2024', 'Spring 2025', 'Fall 2025', 'Spring 2026']

    random.seed(42) # For reproducible mock data

    # Create ~60 students
    students_to_insert = []
    for _ in range(60):
        gender = random.choice(genders)
        if gender == 'Male':
            first_name = random.choice(first_names_m)
        else:
            first_name = random.choice(first_names_f)
        
        last_name = random.choice(last_names)
        grade_level = random.choice(grade_levels)
        
        # Base attendance rate on grade level slightly, with random fluctuation
        base_attendance = 92 if grade_level in ['Junior', 'Senior'] else 88
        attendance_rate = min(100.0, max(60.0, base_attendance + random.gauss(0, 8)))
        attendance_rate = round(attendance_rate, 1)

        enrollment_year = random.choice([2022, 2023, 2024, 2025])
        
        cursor.execute("""
        INSERT INTO students (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year)
        VALUES (?, ?, ?, ?, ?, ?);
        """, (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year))
        
        student_id = cursor.lastrowid
        students_to_insert.append((student_id, attendance_rate))

    # For each student, insert grades across multiple semesters and subjects
    for student_id, attendance in students_to_insert:
        # Determine performance profile for the student (e.g. high-achiever, average, struggling)
        # We base it on attendance and a hidden capability factor
        capability = random.uniform(0.5, 1.0)
        attendance_factor = attendance / 100.0
        
        # Determine how many subjects they take
        num_subjects = random.randint(3, 5)
        selected_subjects = random.sample(subjects, num_subjects)

        for subject in selected_subjects:
            subject_id = subject_map[subject]
            
            # Select 1 or 2 semesters for this grade record
            num_semesters = random.randint(1, 3)
            selected_semesters = random.sample(semesters, num_semesters)

            for semester in selected_semesters:
                # Study hours per week: correlated with capability and random variation
                base_study_hours = 8 if subject in ['Mathematics', 'Computer Science', 'Science'] else 5
                study_hours = max(1.0, min(20.0, base_study_hours * capability * 1.5 + random.gauss(0, 2)))
                study_hours = round(study_hours, 1)

                # Midterm and final grades: highly correlated with study hours, attendance, and capability
                # Grade model: score = 40 + 2.5 * study_hours + 30 * attendance_factor + 15 * capability + noise
                score_factor = 35 + (2.5 * study_hours) + (35 * attendance_factor) + (15 * capability)
                
                midterm = min(100.0, max(40.0, score_factor + random.gauss(0, 5)))
                
                # Final is strongly related to midterm, plus some improvement or drop
                improvement = random.gauss(2, 4) if study_hours > 8 else random.gauss(-1, 4)
                final = min(100.0, max(35.0, midterm + improvement))
                
                midterm = round(midterm, 1)
                final = round(final, 1)

                cursor.execute("""
                INSERT INTO grades (student_id, subject_id, midterm_grade, final_grade, study_hours_per_week, semester)
                VALUES (?, ?, ?, ?, ?, ?);
                """, (student_id, subject_id, midterm, final, study_hours, semester))

    conn.commit()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    init_db()

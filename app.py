import io
import csv
import sqlite3
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import pandas as pd

from database import get_db_connection
import analysis

app = FastAPI(title="Student Performance Analysis API")

# Enable CORS for frontend flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas
class StudentCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    gender: str = Field(..., pattern="^(Male|Female|Other)$")
    grade_level: str = Field(..., pattern="^(Freshman|Sophomore|Junior|Senior)$")
    attendance_rate: float = Field(..., ge=0.0, le=100.0)
    enrollment_year: int = Field(..., ge=2000, le=2100)

class StudentUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[str] = None
    grade_level: Optional[str] = None
    attendance_rate: Optional[float] = None
    enrollment_year: Optional[int] = None

class GradeCreate(BaseModel):
    subject_name: str
    midterm_grade: float = Field(..., ge=0.0, le=100.0)
    final_grade: float = Field(..., ge=0.0, le=100.0)
    study_hours_per_week: float = Field(..., ge=0.0, le=168.0)
    semester: str

class SQLQueryRequest(BaseModel):
    query: str

# Endpoints
@app.get("/api/dashboard/stats")
def get_dashboard_stats():
    """Fetches key statistics summary using Pandas."""
    try:
        stats = analysis.get_kpis()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/dashboard/charts/generate")
def regenerate_charts():
    """Triggers Matplotlib chart generation."""
    try:
        analysis.generate_charts()
        return {"status": "success", "message": "Charts regenerated successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/students")
def get_students(
    search: Optional[str] = None,
    grade_level: Optional[str] = None,
    is_at_risk: Optional[bool] = None
):
    """Retrieves list of students with optional search and filters."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Base query to fetch students and compute their average grade
    query = """
    SELECT s.*, 
           COALESCE(AVG(g.final_grade), 0.0) as average_grade
    FROM students s
    LEFT JOIN grades g ON s.id = g.student_id
    GROUP BY s.id
    """
    
    try:
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Apply filters in Pandas
        if search:
            search_lower = search.lower()
            df = df[df['first_name'].str.lower().str.contains(search_lower) | 
                    df['last_name'].str.lower().str.contains(search_lower)]
            
        if grade_level:
            df = df[df['grade_level'] == grade_level]
            
        if is_at_risk is not None:
            # Risk defined as average_grade < 60 or attendance_rate < 80
            risk_mask = (df['average_grade'] < 60) | (df['attendance_rate'] < 80)
            if is_at_risk:
                df = df[risk_mask]
            else:
                df = df[~risk_mask]
                
        # Convert numeric values to standard types
        df['average_grade'] = df['average_grade'].round(1)
        
        return df.to_dict(orient="records")
    except Exception as e:
        if conn:
            conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/students", status_code=201)
def create_student(student: StudentCreate):
    """Creates a new student record."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO students (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year)
        VALUES (?, ?, ?, ?, ?, ?);
        """, (student.first_name, student.last_name, student.gender, student.grade_level, 
              student.attendance_rate, student.enrollment_year))
        conn.commit()
        student_id = cursor.lastrowid
        conn.close()
        
        # Regenerate charts since data changed
        analysis.generate_charts()
        
        return {"status": "success", "id": student_id, "message": "Student created successfully"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/students/{student_id}")
def get_student_details(student_id: int):
    """Retrieves full information for a single student including all grade records."""
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Fetch student main info
    cursor.execute("SELECT * FROM students WHERE id = ?;", (student_id,))
    student_row = cursor.fetchone()
    if not student_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Student not found")
        
    student = dict(student_row)
    
    # Fetch student grades
    cursor.execute("""
    SELECT g.id as grade_id, g.midterm_grade, g.final_grade, g.study_hours_per_week, g.semester, s.subject_name, s.id as subject_id
    FROM grades g
    JOIN subjects s ON g.subject_id = s.id
    WHERE g.student_id = ?
    ORDER BY g.semester DESC, s.subject_name ASC;
    """, (student_id,))
    grades_rows = cursor.fetchall()
    
    student['grades'] = [dict(r) for r in grades_rows]
    
    # Calculate overall average final grade
    if student['grades']:
        student['average_grade'] = round(sum(g['final_grade'] for g in student['grades']) / len(student['grades']), 1)
    else:
        student['average_grade'] = 0.0
        
    conn.close()
    return student

@app.put("/api/students/{student_id}")
def update_student(student_id: int, student: StudentUpdate):
    """Updates selected details of an existing student."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if student exists
    cursor.execute("SELECT id FROM students WHERE id = ?;", (student_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Student not found")
        
    # Build update SQL statement dynamically
    update_data = student.dict(exclude_unset=True)
    if not update_data:
        conn.close()
        return {"status": "success", "message": "No changes requested"}
        
    fields = ", ".join([f"{k} = ?" for k in update_data.keys()])
    values = list(update_data.values())
    values.append(student_id)
    
    try:
        cursor.execute(f"UPDATE students SET {fields} WHERE id = ?;", values)
        conn.commit()
        conn.close()
        
        # Regenerate charts
        analysis.generate_charts()
        
        return {"status": "success", "message": "Student details updated successfully"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/students/{student_id}")
def delete_student(student_id: int):
    """Deletes a student and cascadingly deletes all grade history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Enable foreign keys just in case it's a new connection
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    cursor.execute("SELECT id FROM students WHERE id = ?;", (student_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Student not found")
        
    try:
        cursor.execute("DELETE FROM students WHERE id = ?;", (student_id,))
        conn.commit()
        conn.close()
        
        # Regenerate charts
        analysis.generate_charts()
        
        return {"status": "success", "message": "Student deleted successfully"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/students/{student_id}/grades")
def add_student_grade(student_id: int, grade: GradeCreate):
    """Adds a course grade record for a student."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Verify student exists
    cursor.execute("SELECT id FROM students WHERE id = ?;", (student_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Student not found")
        
    try:
        # Check if subject exists, otherwise create it
        cursor.execute("SELECT id FROM subjects WHERE subject_name = ?;", (grade.subject_name,))
        subject_row = cursor.fetchone()
        if not subject_row:
            cursor.execute("INSERT INTO subjects (subject_name) VALUES (?);", (grade.subject_name,))
            subject_id = cursor.lastrowid
        else:
            subject_id = subject_row[0]
            
        # Insert grade record
        cursor.execute("""
        INSERT INTO grades (student_id, subject_id, midterm_grade, final_grade, study_hours_per_week, semester)
        VALUES (?, ?, ?, ?, ?, ?);
        """, (student_id, subject_id, grade.midterm_grade, grade.final_grade, grade.study_hours_per_week, grade.semester))
        
        conn.commit()
        conn.close()
        
        # Regenerate charts
        analysis.generate_charts()
        
        return {"status": "success", "message": "Grade record added successfully"}
    except Exception as e:
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/sql/run")
def run_sql_query(request: SQLQueryRequest):
    """Executes a custom SQL query from the Sandbox and returns results or a safe syntax error."""
    # Check for modification commands to prevent accidental database wipes in educational mode
    # (Allowing SELECT only for safe display)
    cleaned_query = request.query.strip().lower()
    if not cleaned_query.startswith("select"):
        raise HTTPException(status_code=400, detail="Only SELECT queries are allowed in the educational sandbox.")
        
    conn = get_db_connection()
    try:
        df = pd.read_sql_query(request.query, conn)
        conn.close()
        
        # Format df output safely
        # Fill NaN values with None for clean JSON serialization
        df = df.where(pd.notnull(df), None)
        
        columns = list(df.columns)
        rows = df.to_dict(orient="records")
        
        return {
            "status": "success",
            "columns": columns,
            "rows": rows,
            "row_count": len(rows)
        }
    except Exception as e:
        if conn:
            conn.close()
        # Return HTTP 422 with exact SQL compilation errors so users can troubleshoot their syntax
        raise HTTPException(status_code=422, detail=str(e))

@app.get("/api/analytics/predict")
def predict_student_grade(
    study_hours: float = Query(..., ge=0, le=168),
    attendance_rate: float = Query(..., ge=0, le=100),
    midterm_grade: float = Query(..., ge=0, le=100)
):
    """Runs Pandas forecasting logic to simulate final grade predictions."""
    try:
        prediction = analysis.predict_grade(study_hours, attendance_rate, midterm_grade)
        return prediction
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/clear")
def clear_all_data():
    """Wipes all student and grade data from the database, resetting to empty state."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("DELETE FROM grades;")
        cursor.execute("DELETE FROM students;")
        cursor.execute("DELETE FROM subjects;")
        # Reset autoincrement counters
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('students','grades','subjects');")
        conn.commit()
        conn.close()
        
        # Regenerate charts
        analysis.generate_charts()
        
        return {"status": "success", "message": "All data cleared successfully."}
    except Exception as e:
        conn.rollback()
        conn.close()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/export")
def export_dataset_csv():
    """Exports the entire flat dataset using Pandas to download as CSV."""
    try:
        df = analysis.load_data()
        
        output = io.StringIO()
        df.to_csv(output, index=False)
        
        response = Response(content=output.getvalue(), media_type="text/csv")
        response.headers["Content-Disposition"] = "attachment; filename=student_performance_dataset.csv"
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/import")
async def import_dataset_csv(file: UploadFile = File(...)):
    """Imports student records and optionally their grade details from a CSV file."""
    contents = await file.read()
    string_data = contents.decode("utf-8")
    csv_reader = csv.reader(io.StringIO(string_data))
    
    # Read headers
    try:
        header = next(csv_reader)
    except StopIteration:
        raise HTTPException(status_code=400, detail="CSV file is empty")
        
    header = [h.strip().lower() for h in header]
    
    # Check which columns are present
    has_first_name = 'first_name' in header
    has_last_name = 'last_name' in header
    has_student_name = 'student_name' in header
    has_gender = 'gender' in header
    has_grade_level = 'grade_level' in header
    has_attendance = 'attendance_rate' in header
    has_enrollment = 'enrollment_year' in header
    
    has_subject = 'subject_name' in header
    has_midterm = 'midterm_grade' in header
    has_final = 'final_grade' in header
    has_study_hours = 'study_hours_per_week' in header
    has_semester = 'semester' in header
    
    # Determine import mode
    is_flat_dataset = has_subject and has_final and (has_student_name or (has_first_name and has_last_name))
    
    def safe_float(val: str, default: float = 0.0) -> float:
        try:
            return float(val.strip()) if val else default
        except ValueError:
            return default

    def safe_int(val: str, default: int = 0) -> int:
        try:
            return int(val.strip()) if val else default
        except ValueError:
            return default
            
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    students_imported = 0
    grades_imported = 0
    
    try:
        if is_flat_dataset:
            # Extract column indices
            idx_gender = header.index('gender') if has_gender else None
            idx_grade_level = header.index('grade_level') if has_grade_level else None
            idx_attendance = header.index('attendance_rate') if has_attendance else None
            idx_enrollment = header.index('enrollment_year') if has_enrollment else None
            
            idx_subject = header.index('subject_name')
            idx_midterm = header.index('midterm_grade') if has_midterm else None
            idx_final = header.index('final_grade')
            idx_study_hours = header.index('study_hours_per_week') if has_study_hours else None
            idx_semester = header.index('semester') if has_semester else None
            
            if has_student_name:
                idx_student_name = header.index('student_name')
            else:
                idx_first_name = header.index('first_name')
                idx_last_name = header.index('last_name')
                
            for row in csv_reader:
                if not row or len(row) < max(len(header), 2):
                    continue
                    
                # Extract student info
                if has_student_name:
                    name_str = row[idx_student_name].strip()
                    parts = name_str.split(None, 1)
                    first_name = parts[0] if len(parts) > 0 else "Unknown"
                    last_name = parts[1] if len(parts) > 1 else ""
                else:
                    first_name = row[idx_first_name].strip()
                    last_name = row[idx_last_name].strip()
                    
                gender = row[idx_gender].strip() if idx_gender is not None and len(row) > idx_gender else 'Other'
                grade_level = row[idx_grade_level].strip() if idx_grade_level is not None and len(row) > idx_grade_level else 'Freshman'
                attendance_rate = safe_float(row[idx_attendance]) if idx_attendance is not None and len(row) > idx_attendance else 90.0
                enrollment_year = safe_int(row[idx_enrollment]) if idx_enrollment is not None and len(row) > idx_enrollment else 2025
                
                # Validation
                if gender not in ['Male', 'Female', 'Other']:
                    gender = 'Other'
                if grade_level not in ['Freshman', 'Sophomore', 'Junior', 'Senior']:
                    grade_level = 'Freshman'
                    
                # Look up or insert student
                cursor.execute("""
                    SELECT id FROM students 
                    WHERE first_name = ? AND last_name = ? AND enrollment_year = ?;
                """, (first_name, last_name, enrollment_year))
                student_row = cursor.fetchone()
                if student_row:
                    student_id = student_row[0]
                else:
                    cursor.execute("""
                        INSERT INTO students (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year)
                        VALUES (?, ?, ?, ?, ?, ?);
                    """, (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year))
                    student_id = cursor.lastrowid
                    students_imported += 1
                    
                # Subject mapping
                subject_name = row[idx_subject].strip() if len(row) > idx_subject else ''
                if not subject_name:
                    continue
                cursor.execute("SELECT id FROM subjects WHERE subject_name = ?;", (subject_name,))
                subj_row = cursor.fetchone()
                if subj_row:
                    subject_id = subj_row[0]
                else:
                    cursor.execute("INSERT INTO subjects (subject_name) VALUES (?);", (subject_name,))
                    subject_id = cursor.lastrowid
                    
                # Grade record details
                midterm_grade = safe_float(row[idx_midterm]) if idx_midterm is not None and len(row) > idx_midterm else 70.0
                final_grade = safe_float(row[idx_final]) if len(row) > idx_final else 70.0
                study_hours = safe_float(row[idx_study_hours]) if idx_study_hours is not None and len(row) > idx_study_hours else 5.0
                semester = row[idx_semester].strip() if idx_semester is not None and len(row) > idx_semester else 'Fall 2024'
                
                # Look up or insert/update grade
                cursor.execute("""
                    SELECT id FROM grades 
                    WHERE student_id = ? AND subject_id = ? AND semester = ?;
                """, (student_id, subject_id, semester))
                grade_row = cursor.fetchone()
                if grade_row:
                    cursor.execute("""
                        UPDATE grades 
                        SET midterm_grade = ?, final_grade = ?, study_hours_per_week = ?
                        WHERE id = ?;
                    """, (midterm_grade, final_grade, study_hours, grade_row[0]))
                else:
                    cursor.execute("""
                        INSERT INTO grades (student_id, subject_id, midterm_grade, final_grade, study_hours_per_week, semester)
                        VALUES (?, ?, ?, ?, ?, ?);
                    """, (student_id, subject_id, midterm_grade, final_grade, study_hours, semester))
                    grades_imported += 1
            
            conn.commit()
            conn.close()
            
            # Regenerate charts
            analysis.generate_charts()
            
            return {
                "status": "success",
                "message": f"Successfully imported dataset. Created {students_imported} new students and {grades_imported} new grades."
            }
            
        else:
            # Traditional student-only import
            expected_headers = ['first_name', 'last_name', 'gender', 'grade_level', 'attendance_rate', 'enrollment_year']
            try:
                indices = [header.index(h) for h in expected_headers]
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail=f"CSV must contain either a flat dataset (including 'subject_name' and 'final_grade') or student columns: {', '.join(expected_headers)}"
                )
                
            for row in csv_reader:
                if not row or len(row) < len(expected_headers):
                    continue
                first_name = row[indices[0]].strip()
                last_name = row[indices[1]].strip()
                gender = row[indices[2]].strip()
                grade_level = row[indices[3]].strip()
                attendance_rate = safe_float(row[indices[4]])
                enrollment_year = safe_int(row[indices[5]])
                
                if gender not in ['Male', 'Female', 'Other']:
                    gender = 'Other'
                if grade_level not in ['Freshman', 'Sophomore', 'Junior', 'Senior']:
                    grade_level = 'Freshman'
                    
                cursor.execute("""
                    INSERT INTO students (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year)
                    VALUES (?, ?, ?, ?, ?, ?);
                """, (first_name, last_name, gender, grade_level, attendance_rate, enrollment_year))
                students_imported += 1
                
            conn.commit()
            conn.close()
            
            # Regenerate charts
            analysis.generate_charts()
            
            return {
                "status": "success",
                "message": f"Successfully imported {students_imported} student records."
            }
            
    except Exception as e:
        if conn:
            conn.rollback()
            conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to import CSV data. Error: {str(e)}")

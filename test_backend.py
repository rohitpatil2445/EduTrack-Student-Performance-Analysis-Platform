import unittest
import os
import sqlite3
import pandas as pd
from database import get_db_connection, init_db, DATABASE_PATH
import analysis

class TestStudentPerformancePlatform(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        """Prepares database setup for testing."""
        # Initialize database and populate data if not present
        init_db()

    def test_database_connection(self):
        """Verifies database exists and has table schemas."""
        self.assertTrue(os.path.exists(DATABASE_PATH), "Database file does not exist.")
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Test tables count
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        
        self.assertIn("students", tables)
        self.assertIn("subjects", tables)
        self.assertIn("grades", tables)
        conn.close()

    def test_pandas_load_data(self):
        """Verifies that Pandas loads a valid data frame with custom columns."""
        df = analysis.load_data()
        self.assertIsInstance(df, pd.DataFrame)
        self.assertFalse(df.empty, "Pandas loaded an empty dataframe.")
        
        required_cols = ['student_id', 'student_name', 'gender', 'grade_level', 
                         'attendance_rate', 'midterm_grade', 'final_grade', 
                         'study_hours_per_week', 'semester', 'subject_name']
        
        for col in required_cols:
            self.assertIn(col, df.columns, f"Column '{col}' is missing in loaded DataFrame.")

    def test_kpi_calculations(self):
        """Checks if get_kpis calculates correct metrics."""
        kpis = analysis.get_kpis()
        self.assertIn("total_students", kpis)
        self.assertIn("class_average", kpis)
        self.assertIn("top_subject", kpis)
        self.assertIn("at_risk_students", kpis)
        
        self.assertGreater(kpis["total_students"], 0)
        self.assertGreaterEqual(kpis["class_average"], 0.0)
        self.assertLessEqual(kpis["class_average"], 100.0)
        self.assertIsInstance(kpis["top_subject"], str)

    def test_prediction_model(self):
        """Verifies grade forecasting logic output keys and values."""
        # Simulate parameters: 10 hours study, 95% attendance, 78% midterm
        pred = analysis.predict_grade(10.0, 95.0, 78.0)
        
        self.assertIn("predicted_grade", pred)
        self.assertIn("grade_change", pred)
        self.assertIn("letter_grade", pred)
        self.assertIn("is_at_risk", pred)
        
        self.assertGreaterEqual(pred["predicted_grade"], 0.0)
        self.assertLessEqual(pred["predicted_grade"], 100.0)
        self.assertIn(pred["letter_grade"], ['A', 'B', 'C', 'D', 'F'])

    def test_chart_generation(self):
        """Ensures Matplotlib successfully exports analytical charts to disk."""
        charts = ["grade_distribution.png", "study_hours_vs_grade.png", 
                  "subject_performance.png", "attendance_vs_grade.png"]
        
        # Regenerate charts
        analysis.generate_charts()
        
        for chart in charts:
            path = os.path.join(analysis.CHARTS_DIR, chart)
            self.assertTrue(os.path.exists(path), f"Chart image '{chart}' was not exported by Matplotlib.")

    def test_import_endpoints(self):
        """Tests both formats of CSV import through the API endpoints."""
        from fastapi.testclient import TestClient
        from app import app
        client = TestClient(app)
        
        # 1. Test student-only CSV import
        student_csv_data = "first_name,last_name,gender,grade_level,attendance_rate,enrollment_year\nTestFirst,TestLast,Male,Junior,92.5,2025\n"
        response = client.post(
            "/api/import",
            files={"file": ("test_students.csv", student_csv_data, "text/csv")}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Successfully imported 1 student records", response.json()["message"])
        
        # 2. Test flat dataset CSV import (student + grade records)
        flat_csv_data = "student_name,gender,grade_level,attendance_rate,enrollment_year,subject_name,midterm_grade,final_grade,study_hours_per_week,semester\nTestFirst TestLast,Male,Junior,92.5,2025,Science,85.0,90.0,6.5,Fall 2024\n"
        response = client.post(
            "/api/import",
            files={"file": ("test_flat.csv", flat_csv_data, "text/csv")}
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("Successfully imported dataset", response.json()["message"])

if __name__ == "__main__":
    unittest.main()

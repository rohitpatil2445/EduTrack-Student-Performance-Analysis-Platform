import os
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use('Agg') # Run in headless mode to prevent GUI window popping up
import matplotlib.pyplot as plt
import numpy as np
from database import get_db_connection

# Directory to save generated charts
CHARTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

# Custom color palette matching the UI theme (Dark Slate, Indigo, Violet, Cyan)
THEME_COLORS = {
    'background': '#0f172a',      # Slate 900
    'surface': '#1e293b',         # Slate 800
    'primary': '#6366f1',         # Indigo 500
    'secondary': '#a855f7',       # Violet 500
    'accent': '#06b6d4',          # Cyan 500
    'text': '#f8fafc',            # Slate 50
    'muted': '#64748b',           # Slate 500
    'danger': '#ef4444',          # Red 500
    'success': '#10b981',         # Emerald 500
    'grid': '#334155'             # Slate 700
}

def apply_plot_styling(ax, title, xlabel, ylabel):
    """Applies custom premium dark slate aesthetics to a Matplotlib axes object."""
    ax.set_title(title, fontsize=14, color=THEME_COLORS['text'], fontweight='bold', pad=15)
    ax.set_xlabel(xlabel, fontsize=11, color=THEME_COLORS['text'], labelpad=10)
    ax.set_ylabel(ylabel, fontsize=11, color=THEME_COLORS['text'], labelpad=10)
    
    # Tick colors
    ax.tick_params(colors=THEME_COLORS['text'], labelsize=9)
    
    # Grid lines
    ax.grid(True, color=THEME_COLORS['grid'], linestyle='--', alpha=0.5, zorder=0)
    
    # Remove top and right spines
    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)
    
    # Color remaining spines
    for spine in ['left', 'bottom']:
        ax.spines[spine].set_color(THEME_COLORS['grid'])
        
    # Set background color of the plot area
    ax.set_facecolor(THEME_COLORS['surface'])

def load_data():
    """Loads all student and grade data from SQLite into a Pandas DataFrame."""
    conn = get_db_connection()
    query = """
    SELECT 
        s.id AS student_id,
        s.first_name || ' ' || s.last_name AS student_name,
        s.gender,
        s.grade_level,
        s.attendance_rate,
        s.enrollment_year,
        g.id AS grade_id,
        g.midterm_grade,
        g.final_grade,
        g.study_hours_per_week,
        g.semester,
        sub.subject_name
    FROM grades g
    JOIN students s ON g.student_id = s.id
    JOIN subjects sub ON g.subject_id = sub.id
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def get_kpis():
    """Calculates overall metrics for the dashboard using Pandas."""
    df = load_data()
    if df.empty:
        return {
            "total_students": 0,
            "average_gpa": 0.0,
            "at_risk_count": 0,
            "top_subject": "N/A"
        }
    
    # Total unique students
    total_students = df['student_id'].nunique()
    
    # Class Average Grade (final grades average)
    avg_final = df['final_grade'].mean()
    
    # Top performing subject (highest average final grade)
    subject_performance = df.groupby('subject_name')['final_grade'].mean()
    top_subject = subject_performance.idxmax() if not subject_performance.empty else "N/A"
    
    # At-risk count (final grade < 60 or attendance < 80)
    # Group by student to see their individual risk
    student_summary = df.groupby('student_id').agg({
        'final_grade': 'mean',
        'attendance_rate': 'first'
    })
    at_risk_count = int(((student_summary['final_grade'] < 60) | (student_summary['attendance_rate'] < 80)).sum())
    
    return {
        "total_students": total_students,
        "class_average": round(avg_final, 1),
        "top_subject": top_subject,
        "at_risk_students": at_risk_count
    }

def generate_charts():
    """Generates and saves the analytical Matplotlib charts."""
    df = load_data()
    if df.empty:
        print("No data available to generate charts.")
        return
    
    # Set global matplotlib parameters
    plt.rcParams['figure.facecolor'] = THEME_COLORS['background']
    plt.rcParams['text.color'] = THEME_COLORS['text']
    plt.rcParams['axes.labelcolor'] = THEME_COLORS['text']
    plt.rcParams['xtick.color'] = THEME_COLORS['text']
    plt.rcParams['ytick.color'] = THEME_COLORS['text']

    # Chart 1: Grade Distribution (Histogram & KDE approximation)
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    grades_data = df['final_grade']
    
    # Create histogram
    n, bins, patches = ax.hist(grades_data, bins=15, color=THEME_COLORS['primary'], 
                               alpha=0.8, edgecolor=THEME_COLORS['surface'], zorder=3)
    
    # Gradient coloring of histogram bins to look modern
    for patch, bin_left in zip(patches, bins):
        # Color bins based on score ranges (red for low, green for high, indigo for middle)
        if bin_left < 60:
            patch.set_facecolor(THEME_COLORS['danger'])
        elif bin_left > 85:
            patch.set_facecolor(THEME_COLORS['success'])
        else:
            # Shift from indigo to violet
            ratio = (bin_left - 60) / 25
            patch.set_facecolor(matplotlib.colors.to_hex(
                np.array(matplotlib.colors.to_rgb(THEME_COLORS['primary'])) * (1 - ratio) + 
                np.array(matplotlib.colors.to_rgb(THEME_COLORS['secondary'])) * ratio
            ))

    # Add vertical line for average
    mean_val = grades_data.mean()
    ax.axvline(mean_val, color=THEME_COLORS['accent'], linestyle='dashed', linewidth=2, 
               label=f'Class Average: {mean_val:.1f}%', zorder=5)
    
    apply_plot_styling(ax, "Grade Distribution (Final Grades)", "Score (%)", "Number of Students")
    ax.legend(facecolor=THEME_COLORS['surface'], edgecolor=THEME_COLORS['grid'], loc='upper left')
    fig.tight_layout()
    fig.savefig(os.path.join(CHARTS_DIR, "grade_distribution.png"), facecolor=THEME_COLORS['background'])
    plt.close(fig)

    # Chart 2: Study Hours vs Final Grade (Scatter plot with trendline)
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    x = df['study_hours_per_week']
    y = df['final_grade']
    
    # Scatter points with color intensity based on attendance
    scatter = ax.scatter(x, y, c=df['attendance_rate'], cmap='cool', 
                         alpha=0.85, edgecolors=THEME_COLORS['background'], s=50, zorder=3)
    
    # Fit line using numpy
    m, b = np.polyfit(x, y, 1)
    x_line = np.linspace(x.min(), x.max(), 100)
    ax.plot(x_line, m * x_line + b, color=THEME_COLORS['secondary'], linewidth=2.5, 
            label=f'Trendline (R-value correlation)', zorder=4)
    
    apply_plot_styling(ax, "Study Hours vs. Final Grade", "Study Hours / Week", "Final Grade (%)")
    
    # Add Colorbar for attendance
    cbar = plt.colorbar(scatter, ax=ax)
    cbar.set_label('Attendance Rate (%)', color=THEME_COLORS['text'], labelpad=10)
    cbar.ax.yaxis.set_tick_params(color=THEME_COLORS['text'], labelcolor=THEME_COLORS['text'])
    cbar.outline.set_color(THEME_COLORS['grid'])
    
    ax.legend(facecolor=THEME_COLORS['surface'], edgecolor=THEME_COLORS['grid'], loc='lower right')
    fig.tight_layout()
    fig.savefig(os.path.join(CHARTS_DIR, "study_hours_vs_grade.png"), facecolor=THEME_COLORS['background'])
    plt.close(fig)

    # Chart 3: Subject Performance (Grouped Bar Chart)
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    subject_stats = df.groupby('subject_name')[['midterm_grade', 'final_grade']].mean().reset_index()
    
    x_indices = np.arange(len(subject_stats['subject_name']))
    width = 0.35
    
    ax.bar(x_indices - width/2, subject_stats['midterm_grade'], width, 
           label='Midterm Average', color=THEME_COLORS['primary'], alpha=0.9, zorder=3)
    ax.bar(x_indices + width/2, subject_stats['final_grade'], width, 
           label='Final Average', color=THEME_COLORS['accent'], alpha=0.9, zorder=3)
    
    apply_plot_styling(ax, "Average Performance by Subject", "Subject", "Average Score (%)")
    ax.set_xticks(x_indices)
    ax.set_xticklabels(subject_stats['subject_name'])
    ax.set_ylim(0, 105)
    ax.legend(facecolor=THEME_COLORS['surface'], edgecolor=THEME_COLORS['grid'], loc='lower right')
    fig.tight_layout()
    fig.savefig(os.path.join(CHARTS_DIR, "subject_performance.png"), facecolor=THEME_COLORS['background'])
    plt.close(fig)

    # Chart 4: Attendance vs Final Grade (Scatter plot with trendline)
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    x_att = df['attendance_rate']
    y_final = df['final_grade']
    
    ax.scatter(x_att, y_final, color=THEME_COLORS['accent'], alpha=0.75, edgecolors=THEME_COLORS['background'], s=45, zorder=3)
    
    m_att, b_att = np.polyfit(x_att, y_final, 1)
    x_line_att = np.linspace(x_att.min(), x_att.max(), 100)
    ax.plot(x_line_att, m_att * x_line_att + b_att, color=THEME_COLORS['danger'], linewidth=2.5, 
            label=f'Trendline', zorder=4)
    
    apply_plot_styling(ax, "Attendance Rate vs. Final Grade", "Attendance Rate (%)", "Final Grade (%)")
    ax.legend(facecolor=THEME_COLORS['surface'], edgecolor=THEME_COLORS['grid'], loc='lower right')
    fig.tight_layout()
    fig.savefig(os.path.join(CHARTS_DIR, "attendance_vs_grade.png"), facecolor=THEME_COLORS['background'])
    plt.close(fig)
    
    print("Charts generated successfully in static/charts/.")

def predict_grade(study_hours, attendance_rate, midterm_grade):
    """
    Predicts a final grade using statistical correlation model based on the dataset.
    Built using Pandas correlations.
    """
    df = load_data()
    if df.empty:
        # Fallback to standard formula
        pred = (midterm_grade * 0.6) + (study_hours * 1.5) + (attendance_rate * 0.2)
        return min(100.0, max(0.0, round(pred, 1)))

    # Compute a simple linear regression using pandas/numpy for study hours and attendance vs final grade delta
    # Final Grade = Midterm Grade + Change
    df['grade_change'] = df['final_grade'] - df['midterm_grade']
    
    # Fit coefficients for grade change using multiple linear regression
    # grade_change = c1 * study_hours + c2 * attendance + intercept
    X = df[['study_hours_per_week', 'attendance_rate']].values
    Y = df['grade_change'].values
    
    # Solve X^T X b = X^T Y for beta coefficients
    # Add a column of ones for intercept
    X_design = np.column_stack((np.ones(len(X)), X))
    beta = np.linalg.lstsq(X_design, Y, rcond=None)[0]
    
    intercept = beta[0]
    c_hours = beta[1]
    c_att = beta[2]
    
    # Calculate prediction
    predicted_change = intercept + (c_hours * study_hours) + (c_att * attendance_rate)
    predicted_final = midterm_grade + predicted_change
    
    # Guard bounds
    predicted_final = min(100.0, max(0.0, predicted_final))
    
    # Calculate grade category
    if predicted_final >= 90:
        letter = 'A'
    elif predicted_final >= 80:
        letter = 'B'
    elif predicted_final >= 70:
        letter = 'C'
    elif predicted_final >= 60:
        letter = 'D'
    else:
        letter = 'F'
        
    return {
        "predicted_grade": round(predicted_final, 1),
        "grade_change": round(predicted_change, 1),
        "letter_grade": letter,
        "is_at_risk": predicted_final < 60 or attendance_rate < 80
    }

if __name__ == "__main__":
    # Test chart generation and prediction
    generate_charts()
    print("KPIs:", get_kpis())
    print("Prediction test (12 hrs, 95% att, 82% midterm):", predict_grade(12, 95, 82))

import os
import uvicorn
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app import app
from database import init_db
from analysis import generate_charts

# Initialize db and generate charts on startup
print("Initializing database...")
init_db()

print("Generating initial charts...")
generate_charts()

# Mount static files directory
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
def read_root():
    """Serves the frontend SPA index page."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Student Performance Analysis API is running. static/index.html is missing."}

if __name__ == "__main__":
    print("Starting uvicorn server at http://localhost:8000")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

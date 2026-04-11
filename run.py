"""
run.py - Application Entry Point
Run with: python run.py
Or with gunicorn in production: gunicorn run:app
"""

import os
from app import create_app, db

# Read environment (defaults to 'development' if not set)
env = os.getenv("FLASK_ENV", "development")
app = create_app(env)


@app.cli.command("init-db")
def init_db():
    """
    Flask CLI command to create all database tables.
    Usage: flask init-db
    """
    with app.app_context():
        db.create_all()
        print("✅ Database tables created successfully.")


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"], port=5000)

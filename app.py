import os
from datetime import datetime
from flask import Flask, jsonify, render_template
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, scoped_session

from config import get_database_url
from models import Base, ensure_sqlite_schema

def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["JSON_SORT_KEYS"] = False  # keep ordering

    # --- Database engine/session ---
    database_url = get_database_url()
    engine = create_engine(database_url, echo=False, future=True)

    # Create tables automatically for SQLite demo; for MySQL assume pre-created
    if database_url.startswith("sqlite"):
        Base.metadata.create_all(engine)
        ensure_sqlite_schema(engine)

    SessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))

    # Dependency-injection: store session factory on app
    app.session_factory = SessionLocal

    # Simple sanity endpoint
    @app.route("/samples_lab/api/sanity")
    def sanity():
        return jsonify({"ok": True})

    # Page
    @app.route("/samples_lab/")
    def samples_lab_page():
        return render_template("samples_lab.html")

    # Register API blueprint
    from api import api_bp
    from api_progress import progress_api
    app.register_blueprint(api_bp, url_prefix="/samples_lab/api")
    app.register_blueprint(progress_api, url_prefix="/samples_lab/api")


    @app.teardown_appcontext
    def remove_session(exc):
        # Clean up scoped sessions
        SessionLocal.remove()

    # Root redirect convenience
    @app.route("/")
    def index():
        return render_template("index.html")

    return app

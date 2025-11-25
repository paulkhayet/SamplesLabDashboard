import os
from pathlib import Path

def get_database_url() -> str:
    """
    DATABASE_URL precedence:
      - env DATABASE_URL
      - else: SQLite file in ./.data/manual_tickets.db
    """
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    data_dir = Path(__file__).resolve().parent / ".data"
    data_dir.mkdir(exist_ok=True)
    return f"sqlite:///{data_dir / 'manual_tickets.db'}"

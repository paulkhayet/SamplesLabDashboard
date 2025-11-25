from app import create_app
from models import Ticket
from sqlalchemy import select

app = create_app()
session = app.session_factory()

# Only seed if table is empty
existing = session.execute(select(Ticket)).first()
if existing:
    print("Tickets already exist, skipping seed.")
else:
    samples = [
        Ticket(ticket_number="LAB-1001", status="Open", priority="High", reporter="alice", assignee="bob", total_drive_count=12, description="Initial ingest"),
        Ticket(ticket_number="LAB-1002", status="In Progress", priority="Medium", reporter="carol", assignee="dave", total_drive_count=8, drives_updated=4),
        Ticket(ticket_number="LAB-1003", status="Done", priority="Low", reporter="eve", assignee="frank", total_drive_count=3, drives_relabeled=3),
    ]
    session.add_all(samples)
    session.commit()
    print("Seeded 3 tickets.")
session.close()

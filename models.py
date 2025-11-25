from __future__ import annotations
from datetime import datetime
from typing import Optional, Any

from sqlalchemy import (
    Column,
    String,
    Integer,
    BigInteger,
    Text,
    Date,
    DateTime,
    DECIMAL,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    event,
    text,
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.engine import Engine

Base = declarative_base()

class Ticket(Base):
    __tablename__ = "jira_tickets"

    ticket_number = Column(String(32), primary_key=True)             # PK
    reporter = Column(String(255), nullable=True)
    total_drive_count = Column(Integer, nullable=True)
    label_change_required = Column(Boolean, nullable=True)           # tinyint(1) maps to Boolean
    fw_required = Column(Boolean, nullable=True)
    ls_required = Column(Boolean, nullable=True)
    vpd_required = Column(Boolean, nullable=True)
    ticket_weight = Column(DECIMAL(10, 2), nullable=True)
    drives_updated = Column(Integer, nullable=True)
    drives_relabeled = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    status = Column(String(128), nullable=True, index=True)
    type = Column(String(128), nullable=True, index=True)
    priority = Column(String(128), nullable=True)
    assignee = Column(String(255), nullable=True, index=True)
    parent_link = Column(String(64), nullable=True, index=True)
    updated_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, nullable=True)
    raw_json = Column(Text, nullable=True)
    work_logs = relationship(
        "TicketWorkLog",
        back_populates="ticket",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def as_dict(self) -> dict[str, Any]:
        return {
            "ticket_number": self.ticket_number,
            "reporter": self.reporter,
            "total_drive_count": self.total_drive_count,
            "label_change_required": bool(self.label_change_required) if self.label_change_required is not None else None,
            "fw_required": bool(self.fw_required) if self.fw_required is not None else None,
            "ls_required": bool(self.ls_required) if self.ls_required is not None else None,
            "vpd_required": bool(self.vpd_required) if self.vpd_required is not None else None,
            "ticket_weight": float(self.ticket_weight) if self.ticket_weight is not None else None,
            "drives_updated": self.drives_updated,
            "drives_relabeled": self.drives_relabeled,
            "description": self.description,
            "status": self.status,
            "type": self.type,
            "priority": self.priority,
            "assignee": self.assignee,
            "parent_link": self.parent_link,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "raw_json": self.raw_json,
        }

# Auto-set timestamps
def set_created_updated(mapper, connection, target: Ticket):
    now = datetime.utcnow()
    if not target.created_at:
        target.created_at = now
    target.updated_at = now

def set_updated(mapper, connection, target: Ticket):
    target.updated_at = datetime.utcnow()

event.listen(Ticket, "before_insert", set_created_updated)
event.listen(Ticket, "before_update", set_updated)


class TicketWorkLog(Base):
    __tablename__ = "ticket_work_log"
    __table_args__ = (
        UniqueConstraint("ticket_number", "work_date", name="uq_twl"),
        {"sqlite_autoincrement": True},
    )

    id = Column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    ticket_number = Column(
        String(32),
        ForeignKey("jira_tickets.ticket_number", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    work_date = Column(Date, nullable=False, index=True)
    drives_updated = Column(Integer, nullable=False, default=0)
    drives_relabeled = Column(Integer, nullable=False, default=0)
    note = Column(Text, nullable=True)
    worker = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    ticket = relationship(
        "Ticket",
        back_populates="work_logs",
    )

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "ticket_number": self.ticket_number,
            "work_date": self.work_date.isoformat(),
            "drives_updated": self.drives_updated or 0,
            "drives_relabeled": self.drives_relabeled or 0,
            "note": self.note,
            "worker": self.worker,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


def set_twl_created(mapper, connection, target: TicketWorkLog):
    now = datetime.utcnow()
    if not target.created_at:
        target.created_at = now
    target.updated_at = now


def set_twl_updated(mapper, connection, target: TicketWorkLog):
    target.updated_at = datetime.utcnow()


event.listen(TicketWorkLog, "before_insert", set_twl_created)
event.listen(TicketWorkLog, "before_update", set_twl_updated)

def ensure_sqlite_schema(engine: Engine):
    if engine.dialect.name != "sqlite":
        return

    with engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=ON"))

        # ensure work log table uses INTEGER primary key for autoincrement
        info = conn.execute(text("PRAGMA table_info('ticket_work_log')")).fetchall()
        if info:
            id_col = next((col for col in info if col[1] == "id"), None)
            id_is_integer = id_col and id_col[2].upper() == "INTEGER"
            if not id_is_integer:
                conn.execute(text("ALTER TABLE ticket_work_log RENAME TO ticket_work_log_old"))
                conn.execute(
                    text(
                        """
                    CREATE TABLE ticket_work_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ticket_number VARCHAR(32) NOT NULL,
                        work_date DATE NOT NULL,
                        drives_updated INTEGER NOT NULL DEFAULT 0,
                        drives_relabeled INTEGER NOT NULL DEFAULT 0,
                        note TEXT,
                        worker VARCHAR(255),
                        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT fk_twl_ticket FOREIGN KEY (ticket_number)
                            REFERENCES jira_tickets(ticket_number)
                            ON DELETE CASCADE,
                        CONSTRAINT uq_twl UNIQUE (ticket_number, work_date)
                    )
                    """
                    )
                )
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_twl_ticket ON ticket_work_log(ticket_number)"))
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_twl_work_date ON ticket_work_log(work_date)"))
                conn.execute(
                    text(
                        """
                    INSERT INTO ticket_work_log
                        (ticket_number, work_date, drives_updated, drives_relabeled, note, worker, created_at, updated_at)
                    SELECT
                        ticket_number, work_date, drives_updated, drives_relabeled, note, worker, created_at, updated_at
                    FROM ticket_work_log_old
                    """
                    )
                )
                conn.execute(text("DROP TABLE ticket_work_log_old"))

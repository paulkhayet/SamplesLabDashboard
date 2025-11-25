from __future__ import annotations

from datetime import datetime, date

from flask import Blueprint, request, jsonify, abort, current_app
from sqlalchemy import select, func, and_, or_
from sqlalchemy.exc import IntegrityError

from models import Ticket, TicketWorkLog

progress_api = Blueprint("progress_api", __name__)


def get_session():
    return current_app.session_factory()


def _parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        abort(400, "work_date must be in YYYY-MM-DD format")


@progress_api.get("/progress")
def list_progress():
    ticket_number = request.args.get("ticket")
    dfrom = request.args.get("from")
    dto = request.args.get("to")

    session = get_session()
    stmt = select(TicketWorkLog).order_by(
        TicketWorkLog.work_date.desc(),
        TicketWorkLog.ticket_number,
    )

    if ticket_number:
        stmt = stmt.where(TicketWorkLog.ticket_number == ticket_number)
    if dfrom:
        stmt = stmt.where(TicketWorkLog.work_date >= _parse_date(dfrom))
    if dto:
        stmt = stmt.where(TicketWorkLog.work_date <= _parse_date(dto))

    rows = session.execute(stmt).scalars().all()
    return jsonify([row.as_dict() for row in rows])


@progress_api.put("/progress/<ticket_number>/<work_date>")
def upsert_progress(ticket_number: str, work_date: str):
    payload = request.get_json(silent=True) or {}
    work_date_obj = _parse_date(work_date)

    session = get_session()
    ticket = session.get(Ticket, ticket_number)
    if not ticket:
        abort(404, f"Ticket {ticket_number} does not exist")

    du = int(payload.get("drives_updated") or 0)
    dr = int(payload.get("drives_relabeled") or 0)
    note = payload.get("note")
    worker = payload.get("worker")

    stmt = select(TicketWorkLog).where(
        and_(
            TicketWorkLog.ticket_number == ticket_number,
            TicketWorkLog.work_date == work_date_obj,
        )
    )
    existing = session.execute(stmt).scalar_one_or_none()
    if existing:
        existing.drives_updated = du
        existing.drives_relabeled = dr
        existing.note = note
        existing.worker = worker
        target = existing
    else:
        target = TicketWorkLog(
            ticket_number=ticket_number,
            work_date=work_date_obj,
            drives_updated=du,
            drives_relabeled=dr,
            note=note,
            worker=worker,
        )
    session.add(target)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        abort(400, "Unable to record progress due to constraint violation")
    return jsonify(target.as_dict())


@progress_api.delete("/progress/<ticket_number>/<work_date>")
def delete_progress(ticket_number: str, work_date: str):
    session = get_session()
    work_date_obj = _parse_date(work_date)
    stmt = select(TicketWorkLog).where(
        and_(
            TicketWorkLog.ticket_number == ticket_number,
            TicketWorkLog.work_date == work_date_obj,
        )
    )
    twl = session.execute(stmt).scalar_one_or_none()
    if not twl:
        abort(404, "No work-log row to delete")
    session.delete(twl)
    session.commit()
    return jsonify(
        {
            "deleted": {
                "ticket_number": ticket_number,
                "work_date": work_date_obj.isoformat(),
            }
        }
    )


@progress_api.get("/progress/daily_summary")
def daily_summary():
    dfrom = request.args.get("from")
    dto = request.args.get("to")

    session = get_session()
    stmt = (
        select(
            TicketWorkLog.work_date,
            func.sum(TicketWorkLog.drives_updated).label("total_drives_updated"),
            func.sum(TicketWorkLog.drives_relabeled).label("total_drives_relabeled"),
            func.count().label("active_ticket_count"),
            func.avg(TicketWorkLog.drives_updated).label("avg_drives_updated"),
            func.avg(TicketWorkLog.drives_relabeled).label("avg_drives_relabeled"),
        )
        .where(
            or_(
                TicketWorkLog.drives_updated > 0,
                TicketWorkLog.drives_relabeled > 0,
            )
        )
        .group_by(TicketWorkLog.work_date)
        .order_by(TicketWorkLog.work_date.desc())
    )

    if dfrom:
        stmt = stmt.where(TicketWorkLog.work_date >= _parse_date(dfrom))
    if dto:
        stmt = stmt.where(TicketWorkLog.work_date <= _parse_date(dto))

    rows = session.execute(stmt).all()
    response = []
    for row in rows:
        work_date, total_updated, total_relabeled, active_count, avg_updated, avg_relabeled = row
        response.append(
            {
                "work_date": work_date.isoformat(),
                "total_drives_updated": int(total_updated or 0),
                "total_drives_relabeled": int(total_relabeled or 0),
                "active_ticket_count": int(active_count or 0),
                "avg_drives_updated": float(avg_updated or 0),
                "avg_drives_relabeled": float(avg_relabeled or 0),
            }
        )
    return jsonify(response)

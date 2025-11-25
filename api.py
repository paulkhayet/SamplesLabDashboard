from __future__ import annotations
import json
from datetime import datetime
from typing import Any

from flask import Blueprint, request, jsonify, current_app, abort
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from models import Ticket

api_bp = Blueprint("manual_tickets_api", __name__)

def get_session():
    return current_app.session_factory()

@api_bp.get("/tickets")
def list_tickets():
    session = get_session()
    order_stmt = select(Ticket).order_by(
        Ticket.updated_at.is_(None),
        Ticket.updated_at.desc(),
        Ticket.created_at.desc(),
    )
    q = session.execute(order_stmt)
    rows = [t.as_dict() for (t,) in q.all()]
    return jsonify(rows)

@api_bp.post("/tickets")
def create_ticket():
    payload = request.get_json(silent=True) or {}
    if not payload.get("ticket_number"):
        abort(400, "ticket_number is required")

    t = Ticket(
        ticket_number = payload.get("ticket_number"),
        reporter = payload.get("reporter"),
        total_drive_count = payload.get("total_drive_count"),
        label_change_required = payload.get("label_change_required"),
        fw_required = payload.get("fw_required"),
        ls_required = payload.get("ls_required"),
        vpd_required = payload.get("vpd_required"),
        ticket_weight = payload.get("ticket_weight"),
        drives_updated = payload.get("drives_updated"),
        drives_relabeled = payload.get("drives_relabeled"),
        description = payload.get("description"),
        status = payload.get("status"),
        type = payload.get("type"),
        priority = payload.get("priority"),
        assignee = payload.get("assignee"),
        parent_link = payload.get("parent_link"),
        raw_json = json.dumps(payload.get("raw_json")) if isinstance(payload.get("raw_json"), (dict, list)) else payload.get("raw_json"),
    )
    session = get_session()
    session.add(t)
    try:
        session.commit()
    except IntegrityError as e:
        session.rollback()
        abort(409, f"Ticket with ticket_number '{t.ticket_number}' already exists.")
    return jsonify(t.as_dict()), 201

@api_bp.put("/tickets/<ticket_number>")
def update_ticket(ticket_number: str):
    payload = request.get_json(silent=True) or {}
    session = get_session()
    t = session.get(Ticket, ticket_number)
    if not t:
        abort(404, "Ticket not found")

    for field in [
        "reporter","total_drive_count","label_change_required","fw_required","ls_required","vpd_required","ticket_weight",
        "drives_updated","drives_relabeled","description","status","type","priority",
        "assignee","parent_link","raw_json"
    ]:
        if field in payload:
            if field == "raw_json" and isinstance(payload[field], (dict, list)):
                setattr(t, field, json.dumps(payload[field]))
            else:
                setattr(t, field, payload[field])
    session.add(t)
    session.commit()
    return jsonify(t.as_dict())

@api_bp.delete("/tickets/<ticket_number>")
def delete_ticket(ticket_number: str):
    session = get_session()
    t = session.get(Ticket, ticket_number)
    if not t:
        abort(404, "Ticket not found")
    session.delete(t)
    session.commit()
    return jsonify({"deleted": ticket_number})

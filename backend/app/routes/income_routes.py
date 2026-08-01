from flask import Blueprint, request

from app.extensions import db
from app.models.income import IncomeEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_date_string,
    validate_string_length,
    get_user_id,
)

income_bp = Blueprint("income", __name__, url_prefix="/api/income")


@income_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = IncomeEntry.query.filter_by(user_id=user_id)

        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        if start_date:
            query = query.filter(IncomeEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(IncomeEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(IncomeEntry.entry_date.desc(), IncomeEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch income entries: {e}", 500)


@income_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["source", "amount", "entry_date"])
        source = validate_string_length(payload["source"], "source", 1, 100)
        amount = validate_positive_number(payload["amount"], "amount")
        entry_date = validate_date_string(payload["entry_date"])

        entry = IncomeEntry(
            user_id=user_id,
            source=source,
            category=payload.get("category", "other"),
            amount=amount,
            notes=payload.get("notes"),
            is_recurring=bool(payload.get("is_recurring", False)),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Income entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log income entry: {e}", 500)


@income_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = IncomeEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Income entry not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "source" in payload:
            entry.source = validate_string_length(payload["source"], "source", 1, 100)
        if "amount" in payload:
            entry.amount = validate_positive_number(payload["amount"], "amount")
        if "entry_date" in payload:
            entry.entry_date = validate_date_string(payload["entry_date"])
        if "category" in payload:
            entry.category = payload["category"]
        if "notes" in payload:
            entry.notes = payload["notes"]
        if "is_recurring" in payload:
            entry.is_recurring = bool(payload["is_recurring"])
        db.session.commit()
        return success_response(entry.to_dict(), "Income entry updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update income entry: {e}", 500)


@income_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = IncomeEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Income entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Income entry deleted.")


@income_bp.route("/summary", methods=["GET"])
def summary():
    try:
        user_id = get_user_id(request.args)
        month = request.args.get("month")
        year = request.args.get("year")

        entries = IncomeEntry.query.filter_by(user_id=user_id).all()
        if month and year:
            entries = [e for e in entries if e.entry_date.month == int(month) and e.entry_date.year == int(year)]

        by_source = {}
        for e in entries:
            by_source[e.source] = round(by_source.get(e.source, 0) + e.amount, 2)

        return success_response({
            "total": round(sum(by_source.values()), 2),
            "by_source": by_source,
            "entry_count": len(entries),
        })
    except Exception as e:
        return error_response(f"Failed to compute income summary: {e}", 500)

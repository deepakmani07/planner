from flask import Blueprint, request

from app.extensions import db
from app.models.expense import ExpenseEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_date_string,
    validate_string_length,
    get_user_id,
)

expense_bp = Blueprint("expense", __name__, url_prefix="/api/expenses")


@expense_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = ExpenseEntry.query.filter_by(user_id=user_id)

        category = request.args.get("category")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        if category:
            query = query.filter(ExpenseEntry.category == category)
        if start_date:
            query = query.filter(ExpenseEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(ExpenseEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(ExpenseEntry.entry_date.desc(), ExpenseEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch expenses: {e}", 500)


@expense_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["category", "amount", "entry_date"])
        category = validate_string_length(payload["category"], "category", 1, 50)
        amount = validate_positive_number(payload["amount"], "amount")
        entry_date = validate_date_string(payload["entry_date"])

        entry = ExpenseEntry(
            user_id=user_id,
            category=category,
            amount=amount,
            description=payload.get("description"),
            payment_method=payload.get("payment_method"),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Expense logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log expense: {e}", 500)


@expense_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = ExpenseEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Expense not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "category" in payload:
            entry.category = validate_string_length(payload["category"], "category", 1, 50)
        if "amount" in payload:
            entry.amount = validate_positive_number(payload["amount"], "amount")
        if "entry_date" in payload:
            entry.entry_date = validate_date_string(payload["entry_date"])
        if "description" in payload:
            entry.description = payload["description"]
        if "payment_method" in payload:
            entry.payment_method = payload["payment_method"]
        db.session.commit()
        return success_response(entry.to_dict(), "Expense updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update expense: {e}", 500)


@expense_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = ExpenseEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Expense not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Expense deleted.")


@expense_bp.route("/breakdown", methods=["GET"])
def category_breakdown():
    try:
        user_id = get_user_id(request.args)
        month = request.args.get("month")
        year = request.args.get("year")

        query = ExpenseEntry.query.filter_by(user_id=user_id)
        entries = query.all()
        if month and year:
            entries = [e for e in entries if e.entry_date.month == int(month) and e.entry_date.year == int(year)]

        breakdown = {}
        for e in entries:
            breakdown[e.category] = round(breakdown.get(e.category, 0) + e.amount, 2)

        return success_response({
            "total": round(sum(breakdown.values()), 2),
            "by_category": breakdown,
        })
    except Exception as e:
        return error_response(f"Failed to compute expense breakdown: {e}", 500)

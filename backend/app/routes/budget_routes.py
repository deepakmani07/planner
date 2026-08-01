from flask import Blueprint, request

from app.extensions import db
from app.models.budget import BudgetPlan
from app.models.expense import ExpenseEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_int,
    validate_string_length,
    get_user_id,
)

budget_bp = Blueprint("budget", __name__, url_prefix="/api/budgets")


@budget_bp.route("", methods=["GET"])
def list_budgets():
    try:
        user_id = get_user_id(request.args)
        query = BudgetPlan.query.filter_by(user_id=user_id)

        month = request.args.get("month")
        year = request.args.get("year")
        if month:
            query = query.filter_by(month=validate_int(month, "month", 1, 12))
        if year:
            query = query.filter_by(year=validate_int(year, "year", 2000, 2100))

        budgets = query.order_by(BudgetPlan.year.desc(), BudgetPlan.month.desc()).all()
        return success_response([b.to_dict() for b in budgets])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch budgets: {e}", 500)


@budget_bp.route("", methods=["POST"])
def create_budget():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["category", "monthly_limit", "month", "year"])
        category = validate_string_length(payload["category"], "category", 1, 50)
        monthly_limit = validate_positive_number(payload["monthly_limit"], "monthly_limit")
        month = validate_int(payload["month"], "month", 1, 12)
        year = validate_int(payload["year"], "year", 2000, 2100)

        existing = BudgetPlan.query.filter_by(
            user_id=user_id, category=category, month=month, year=year
        ).first()
        if existing:
            return error_response(
                f"A budget for '{category}' already exists for {month}/{year}. Use PUT to update it.", 409
            )

        budget = BudgetPlan(
            user_id=user_id, category=category, monthly_limit=monthly_limit, month=month, year=year
        )
        db.session.add(budget)
        db.session.commit()
        return success_response(budget.to_dict(), "Budget created.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to create budget: {e}", 500)


@budget_bp.route("/<int:budget_id>", methods=["PUT"])
def update_budget(budget_id):
    budget = BudgetPlan.query.filter_by(id=budget_id, user_id=get_user_id()).first()
    if not budget:
        return error_response("Budget not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "monthly_limit" in payload:
            budget.monthly_limit = validate_positive_number(payload["monthly_limit"], "monthly_limit")
        db.session.commit()
        return success_response(budget.to_dict(), "Budget updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update budget: {e}", 500)


@budget_bp.route("/<int:budget_id>", methods=["DELETE"])
def delete_budget(budget_id):
    budget = BudgetPlan.query.filter_by(id=budget_id, user_id=get_user_id()).first()
    if not budget:
        return error_response("Budget not found.", 404)
    db.session.delete(budget)
    db.session.commit()
    return success_response(None, "Budget deleted.")


@budget_bp.route("/status", methods=["GET"])
def budget_status():
    """For each budget in the given month/year, show spent vs limit (using Expense data)."""
    try:
        user_id = get_user_id(request.args)
        month = validate_int(request.args.get("month"), "month", 1, 12)
        year = validate_int(request.args.get("year"), "year", 2000, 2100)

        budgets = BudgetPlan.query.filter_by(user_id=user_id, month=month, year=year).all()
        expenses = ExpenseEntry.query.filter_by(user_id=user_id).all()
        expenses = [e for e in expenses if e.entry_date.month == month and e.entry_date.year == year]

        spent_by_category = {}
        for e in expenses:
            spent_by_category[e.category] = spent_by_category.get(e.category, 0) + e.amount

        status = []
        for b in budgets:
            spent = round(spent_by_category.get(b.category, 0), 2)
            status.append({
                "category": b.category,
                "monthly_limit": b.monthly_limit,
                "spent": spent,
                "remaining": round(b.monthly_limit - spent, 2),
                "is_over_budget": spent > b.monthly_limit,
                "percent_used": round(min(spent / b.monthly_limit * 100, 999), 1) if b.monthly_limit else 0,
            })
        return success_response(status)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to compute budget status: {e}", 500)

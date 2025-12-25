from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from datetime import datetime
import pandas as pd

from models import db, Expense
from ml_model import predict_next_month

# Create Blueprint
api = Blueprint("api", __name__, url_prefix="/api")

# ---------------- GET ALL EXPENSES ----------------
@api.route("/expenses", methods=["GET"])
@login_required
def get_expenses():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    return jsonify([
        {
            "id": e.id,
            "amount": e.amount,
            "category": e.category,
            "date": e.date.strftime("%Y-%m-%d")
        } for e in expenses
    ])


# ---------------- ADD EXPENSE ----------------
@api.route("/expenses", methods=["POST"])
@login_required
def add_expense_api():
    data = request.json

    expense = Expense(
        amount=float(data["amount"]),
        category=data["category"],
        date=datetime.strptime(data["date"], "%Y-%m-%d"),
        user_id=current_user.id
    )

    db.session.add(expense)
    db.session.commit()

    return jsonify({"message": "Expense added successfully"}), 201


# ---------------- DELETE EXPENSE ----------------
@api.route("/expenses/<int:expense_id>", methods=["DELETE"])
@login_required
def delete_expense_api(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(expense)
    db.session.commit()

    return jsonify({"message": "Expense deleted"})


# ---------------- DASHBOARD SUMMARY ----------------
@api.route("/dashboard", methods=["GET"])
@login_required
def dashboard_api():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    category_totals = {}
    for e in expenses:
        category_totals[e.category] = category_totals.get(e.category, 0) + e.amount

    prediction = None
    if len(expenses) >= 2:
        prediction = round(
            predict_next_month([{"amount": e.amount} for e in expenses]), 2
        )

    return jsonify({
        "categories": list(category_totals.keys()),
        "totals": list(category_totals.values()),
        "prediction_next_month": prediction
    })


# ---------------- EXPORT CSV API ----------------
@api.route("/export", methods=["GET"])
@login_required
def export_csv_api():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    df = pd.DataFrame([
        {
            "Amount": e.amount,
            "Category": e.category,
            "Date": e.date.strftime("%Y-%m-%d")
        } for e in expenses
    ])

    return jsonify(df.to_dict(orient="records"))

from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from datetime import datetime
import pandas as pd

from models import db, Expense
from ml_model import predict_next_month

# Create Blueprint
api = Blueprint("api", __name__, url_prefix="/api")

# ---------------- GET ALL EXPENSES ----------------
@api.route("/expenses", methods=["GET"])
@login_required
def get_expenses():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    return jsonify([
        {
            "id": e.id,
            "amount": e.amount,
            "category": e.category,
            "date": e.date.strftime("%Y-%m-%d")
        } for e in expenses
    ])


# ---------------- ADD EXPENSE ----------------
@api.route("/expenses", methods=["POST"])
@login_required
def add_expense_api():
    data = request.json

    expense = Expense(
        amount=float(data["amount"]),
        category=data["category"],
        date=datetime.strptime(data["date"], "%Y-%m-%d"),
        user_id=current_user.id
    )

    db.session.add(expense)
    db.session.commit()

    return jsonify({"message": "Expense added successfully"}), 201


# ---------------- DELETE EXPENSE ----------------
@api.route("/expenses/<int:expense_id>", methods=["DELETE"])
@login_required
def delete_expense_api(expense_id):
    expense = Expense.query.filter_by(
        id=expense_id,
        user_id=current_user.id
    ).first_or_404()

    db.session.delete(expense)
    db.session.commit()

    return jsonify({"message": "Expense deleted"})


# ---------------- DASHBOARD SUMMARY ----------------
@api.route("/dashboard", methods=["GET"])
@login_required
def dashboard_api():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    category_totals = {}
    for e in expenses:
        category_totals[e.category] = category_totals.get(e.category, 0) + e.amount

    prediction = None
    if len(expenses) >= 2:
        prediction = round(
            predict_next_month([{"amount": e.amount} for e in expenses]), 2
        )

    return jsonify({
        "categories": list(category_totals.keys()),
        "totals": list(category_totals.values()),
        "prediction_next_month": prediction
    })


# ---------------- EXPORT CSV API ----------------
@api.route("/export", methods=["GET"])
@login_required
def export_csv_api():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    df = pd.DataFrame([
        {
            "Amount": e.amount,
            "Category": e.category,
            "Date": e.date.strftime("%Y-%m-%d")
        } for e in expenses
    ])

    return jsonify(df.to_dict(orient="records"))

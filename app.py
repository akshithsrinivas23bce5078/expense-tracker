from flask import Flask, render_template, request, redirect, url_for, send_file
from flask_login import (
    LoginManager, login_user, login_required,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import shutil
import pandas as pd
import os
from sqlalchemy.exc import IntegrityError
from flask import flash

# ---------------- IMPORT PROJECT FILES ----------------
from models import db, User, Expense
from ml_model import predict_next_month
from api_routes import api   # ✅ Blueprint import

# ---------------- CREATE APP ----------------
app = Flask(__name__)
app.secret_key = "secret-key"

# ---------------- CONFIG ----------------
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expenses.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# ---------------- INIT EXTENSIONS ----------------
db.init_app(app)

# ✅ REGISTER BLUEPRINT (CORRECT PLACE)
app.register_blueprint(api)

# Create export directory safely
os.makedirs("static/exports", exist_ok=True)

# ---------------- LOGIN MANAGER ----------------
login_manager = LoginManager(app)
login_manager.login_view = "login"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- AUTH ROUTES ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        # Prevent duplicate usernames
        if User.query.filter_by(username=username).first():
            return render_template("register.html", error="Username already taken")

        user = User(
            username=username,
            password=generate_password_hash(request.form["password"]),
            budget=float(request.form["budget"])
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return render_template("register.html", error="Username already taken")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(
            username=request.form["username"]
        ).first()
        if user and check_password_hash(
            user.password, request.form["password"]
        ):
            login_user(user)
            return redirect(url_for("index"))

        # invalid credentials
        return render_template("login.html", error="Invalid username or password")

    # also support success messages passed via query string
    message = request.args.get('message')
    return render_template("login.html", message=message)


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        username = request.form.get('username')
        new_pw = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if not user:
            return render_template('forgot_password.html', error='User not found')

        user.password = generate_password_hash(new_pw)
        db.session.add(user)
        db.session.commit()
        return redirect(url_for('login', message='Password reset successful'))

    return render_template('forgot_password.html')


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

# ---------------- HOME / LIST ----------------
@app.route("/")
@login_required
def index():
    month = request.args.get("month")
    query = Expense.query.filter_by(user_id=current_user.id)

    if month:
        year, m = map(int, month.split("-"))
        query = query.filter(
            db.extract("year", Expense.date) == year,
            db.extract("month", Expense.date) == m
        )

    expenses = query.all()
    # Only consider non-income entries as spent expenses
    total_spent = sum(e.amount for e in expenses if not getattr(e, 'is_income', False))

    return render_template(
        "index.html",
        expenses=expenses,
        total_spent=total_spent,
        budget=current_user.budget
    )

# ---------------- ADD EXPENSE ----------------
@app.route("/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        expense = Expense(
            amount=float(request.form["amount"]),
            category=request.form["category"],
            date=datetime.strptime(request.form["date"], "%Y-%m-%d"),
            user_id=current_user.id
        )
        db.session.add(expense)
        db.session.commit()
        return redirect(url_for("index"))

    return render_template("add_expense.html")


@app.route("/add_income", methods=["GET", "POST"])
@login_required
def add_income():
    if request.method == "POST":
        # store income as positive amount and mark as income
        amount = float(request.form["amount"])
        expense = Expense(
            amount=abs(amount),
            category=request.form["category"],
            date=datetime.strptime(request.form["date"], "%Y-%m-%d"),
            user_id=current_user.id,
            is_income=True
        )
        db.session.add(expense)
        db.session.commit()
        return redirect(url_for("index"))

    return render_template("add_expense.html", title="Add Income", button_text="Add Income")


@app.route('/delete/<int:expense_id>', methods=['POST'])
@login_required
def delete_expense(expense_id):
    expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
    if not expense:
        return redirect(url_for('index'))

    db.session.delete(expense)
    db.session.commit()
    return redirect(url_for('index'))

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
@login_required
def dashboard():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    # Split expenses into debited (amount > 0) and credited (amount < 0)
    debited_totals = {}
    credited_totals = {}

    for e in expenses:
        # Use explicit is_income flag when available; fallback to sign
        if getattr(e, 'is_income', None) is not None:
            if e.is_income:
                credited_totals[e.category] = credited_totals.get(e.category, 0) + e.amount
            else:
                debited_totals[e.category] = debited_totals.get(e.category, 0) + e.amount
        else:
            # older rows without the flag: infer from negative amount
            if e.amount < 0:
                credited_totals[e.category] = credited_totals.get(e.category, 0) + abs(e.amount)
            else:
                debited_totals[e.category] = debited_totals.get(e.category, 0) + e.amount

    total_earned = sum(credited_totals.values())
    total_spent = sum(debited_totals.values())

    prediction = None
    if len(expenses) >= 2:
        prediction = round(
            predict_next_month([{"amount": e.amount} for e in expenses]), 2
        )

    return render_template(
        "dashboard.html",
        debited_categories=list(debited_totals.keys()),
        debited_totals=list(debited_totals.values()),
        credited_categories=list(credited_totals.keys()),
        credited_totals=list(credited_totals.values()),
        prediction=prediction,
        total_earned=total_earned,
        total_spent=total_spent
    )


@app.route('/income')
@login_required
def income():
    # show income entries (use is_income flag when available)
    incomes = Expense.query.filter_by(user_id=current_user.id).filter(getattr(Expense, 'is_income', True) == True).all()
    # fallback: also include negative amounts if column missing
    if incomes is None:
        incomes = Expense.query.filter_by(user_id=current_user.id).filter(Expense.amount < 0).all()

    total_income = sum(e.amount if getattr(e, 'is_income', False) else abs(e.amount) for e in incomes)
    return render_template('income.html', incomes=incomes, total_income=total_income)

# ---------------- EXPORT CSV ----------------
@app.route("/export")
@login_required
def export_csv():
    expenses = Expense.query.filter_by(user_id=current_user.id).all()

    df = pd.DataFrame([
        {
            "Amount": e.amount,
            "Category": e.category,
            "Date": e.date.strftime("%Y-%m-%d")
        } for e in expenses
    ])

    file_path = "static/exports/expenses.csv"
    df.to_csv(file_path, index=False)

    return send_file(file_path, as_attachment=True)


@app.route('/download_db')
@login_required
def download_db():
    # create a timestamped copy of the DB and send it as a download
    project_root = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(project_root, 'expenses.db')
    if not os.path.exists(db_path):
        flash('Database file not found', 'error')
        return redirect(url_for('index'))

    exports_dir = os.path.join(project_root, 'static', 'exports')
    os.makedirs(exports_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    out_name = f'expenses_backup_{timestamp}.db'
    out_path = os.path.join(exports_dir, out_name)
    try:
        shutil.copy2(db_path, out_path)
    except Exception as e:
        flash(f'Backup failed: {e}', 'error')
        return redirect(url_for('index'))

    return send_file(out_path, as_attachment=True, download_name=out_name)

# ---------------- ERROR HANDLER ----------------
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

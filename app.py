from __future__ import annotations

import csv
import io
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    Response,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "instance" / "budgetflow.db"
SCHEMA_FILE = BASE_DIR / "database" / "schema.sql"

DEFAULT_CATEGORIES = [
    ("Wynagrodzenie", "income"),
    ("Premia", "income"),
    ("Inne przychody", "income"),
    ("Jedzenie", "expense"),
    ("Transport", "expense"),
    ("Mieszkanie", "expense"),
    ("Zdrowie", "expense"),
    ("Rozrywka", "expense"),
    ("Edukacja", "expense"),
    ("Inne wydatki", "expense"),
]


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "change-this-key-in-production"
    app.config["DATABASE"] = DATABASE
    DATABASE.parent.mkdir(exist_ok=True)

    @app.before_request
    def _ensure_database() -> None:
        if not DATABASE.exists():
            init_database()

    @app.teardown_appcontext
    def close_db(error: Exception | None = None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.route("/")
    def dashboard() -> str:
        selected_month = request.args.get("month") or date.today().strftime("%Y-%m")
        stats = calculate_summary(selected_month)
        last_transactions = query_transactions(limit=8)
        category_report = get_expenses_by_category(selected_month)
        return render_template(
            "dashboard.html",
            selected_month=selected_month,
            stats=stats,
            last_transactions=last_transactions,
            category_report=category_report,
        )

    @app.route("/transactions")
    def transactions() -> str:
        filters = {
            "type": request.args.get("type", ""),
            "category_id": request.args.get("category_id", ""),
            "month": request.args.get("month", ""),
            "q": request.args.get("q", "").strip(),
        }
        items = query_transactions(filters=filters)
        categories = get_categories()
        return render_template(
            "transactions.html",
            transactions=items,
            categories=categories,
            filters=filters,
        )

    @app.route("/transactions/add", methods=["GET", "POST"])
    def add_transaction() -> Response | str:
        categories = get_categories()
        if request.method == "POST":
            form, errors = validate_transaction_form(request.form)
            if not errors:
                db = get_db()
                db.execute(
                    """
                    INSERT INTO transactions
                    (title, amount, type, category_id, transaction_date, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        form["title"],
                        form["amount"],
                        form["type"],
                        form["category_id"],
                        form["transaction_date"],
                        form["description"],
                    ),
                )
                db.commit()
                flash("Transakcja została dodana.", "success")
                return redirect(url_for("transactions"))
            for error in errors:
                flash(error, "danger")
        return render_template("transaction_form.html", categories=categories, transaction=None)

    @app.route("/transactions/<int:transaction_id>/edit", methods=["GET", "POST"])
    def edit_transaction(transaction_id: int) -> Response | str:
        transaction = get_transaction_or_404(transaction_id)
        categories = get_categories()
        if request.method == "POST":
            form, errors = validate_transaction_form(request.form)
            if not errors:
                db = get_db()
                db.execute(
                    """
                    UPDATE transactions
                    SET title = ?, amount = ?, type = ?, category_id = ?,
                        transaction_date = ?, description = ?
                    WHERE id = ?
                    """,
                    (
                        form["title"],
                        form["amount"],
                        form["type"],
                        form["category_id"],
                        form["transaction_date"],
                        form["description"],
                        transaction_id,
                    ),
                )
                db.commit()
                flash("Transakcja została zaktualizowana.", "success")
                return redirect(url_for("transactions"))
            for error in errors:
                flash(error, "danger")
        return render_template(
            "transaction_form.html",
            categories=categories,
            transaction=transaction,
        )

    @app.route("/transactions/<int:transaction_id>/delete", methods=["POST"])
    def delete_transaction(transaction_id: int) -> Response:
        get_transaction_or_404(transaction_id)
        db = get_db()
        db.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        db.commit()
        flash("Transakcja została usunięta.", "success")
        return redirect(url_for("transactions"))

    @app.route("/categories", methods=["GET", "POST"])
    def categories() -> Response | str:
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            category_type = request.form.get("type", "").strip()
            if not name:
                flash("Nazwa kategorii jest wymagana.", "danger")
            elif category_type not in {"income", "expense"}:
                flash("Nieprawidłowy typ kategorii.", "danger")
            else:
                try:
                    db = get_db()
                    db.execute(
                        "INSERT INTO categories (name, type) VALUES (?, ?)",
                        (name, category_type),
                    )
                    db.commit()
                    flash("Kategoria została dodana.", "success")
                    return redirect(url_for("categories"))
                except sqlite3.IntegrityError:
                    flash("Kategoria o takiej nazwie już istnieje.", "warning")
        return render_template("categories.html", categories=get_categories())

    @app.route("/categories/<int:category_id>/delete", methods=["POST"])
    def delete_category(category_id: int) -> Response:
        db = get_db()
        used = db.execute(
            "SELECT COUNT(*) AS count FROM transactions WHERE category_id = ?",
            (category_id,),
        ).fetchone()["count"]
        if used:
            flash("Nie można usunąć kategorii, która jest przypisana do transakcji.", "warning")
        else:
            db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
            db.commit()
            flash("Kategoria została usunięta.", "success")
        return redirect(url_for("categories"))

    @app.route("/reports")
    def reports() -> str:
        selected_month = request.args.get("month") or date.today().strftime("%Y-%m")
        stats = calculate_summary(selected_month)
        category_report = get_expenses_by_category(selected_month)
        monthly_report = get_monthly_balance()
        return render_template(
            "reports.html",
            selected_month=selected_month,
            stats=stats,
            category_report=category_report,
            monthly_report=monthly_report,
        )

    @app.route("/export.csv")
    def export_csv() -> Response:
        filters = {
            "type": request.args.get("type", ""),
            "category_id": request.args.get("category_id", ""),
            "month": request.args.get("month", ""),
            "q": request.args.get("q", "").strip(),
        }
        items = query_transactions(filters=filters)
        output = io.StringIO()
        writer = csv.writer(output, delimiter=";")
        writer.writerow(["ID", "Tytuł", "Kwota", "Typ", "Kategoria", "Data", "Opis"])
        for item in items:
            writer.writerow(
                [
                    item["id"],
                    item["title"],
                    f"{item['amount']:.2f}",
                    translate_type(item["type"]),
                    item["category_name"],
                    item["transaction_date"],
                    item["description"] or "",
                ]
            )
        filename = f"budgetflow_transakcje_{date.today().isoformat()}.csv"
        return Response(
            output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    @app.route("/demo-data", methods=["POST"])
    def demo_data() -> Response:
        insert_demo_data()
        flash("Dodano przykładowe dane demonstracyjne.", "success")
        return redirect(url_for("dashboard"))

    return app


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


def init_database() -> None:
    DATABASE.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DATABASE) as db:
        with open(SCHEMA_FILE, encoding="utf-8") as file:
            db.executescript(file.read())
        db.executemany(
            "INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)",
            DEFAULT_CATEGORIES,
        )
        db.commit()


def get_categories() -> list[sqlite3.Row]:
    return get_db().execute("SELECT * FROM categories ORDER BY type, name").fetchall()


def get_transaction_or_404(transaction_id: int) -> sqlite3.Row:
    row = get_db().execute(
        """
        SELECT t.*, c.name AS category_name
        FROM transactions t
        JOIN categories c ON c.id = t.category_id
        WHERE t.id = ?
        """,
        (transaction_id,),
    ).fetchone()
    if row is None:
        from flask import abort

        abort(404)
    return row


def validate_transaction_form(form_data: Any) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    title = form_data.get("title", "").strip()
    transaction_type = form_data.get("type", "").strip()
    category_id_raw = form_data.get("category_id", "").strip()
    amount_raw = form_data.get("amount", "").replace(",", ".").strip()
    transaction_date = form_data.get("transaction_date", "").strip()
    description = form_data.get("description", "").strip()

    if not title:
        errors.append("Tytuł transakcji jest wymagany.")
    if transaction_type not in {"income", "expense"}:
        errors.append("Typ transakcji musi być ustawiony jako przychód albo wydatek.")

    try:
        amount = round(float(amount_raw), 2)
        if amount <= 0:
            errors.append("Kwota musi być większa od zera.")
    except ValueError:
        amount = 0.0
        errors.append("Kwota musi być poprawną liczbą.")

    try:
        category_id = int(category_id_raw)
    except ValueError:
        category_id = 0
        errors.append("Kategoria jest wymagana.")

    if category_id:
        category = get_db().execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if category is None:
            errors.append("Wybrana kategoria nie istnieje.")
        elif category["type"] != transaction_type:
            errors.append("Kategoria musi pasować do typu transakcji.")

    try:
        datetime.strptime(transaction_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Data musi być podana w formacie RRRR-MM-DD.")

    return (
        {
            "title": title,
            "type": transaction_type,
            "category_id": category_id,
            "amount": amount,
            "transaction_date": transaction_date,
            "description": description,
        },
        errors,
    )


def query_transactions(
    filters: dict[str, str] | None = None,
    limit: int | None = None,
) -> list[sqlite3.Row]:
    filters = filters or {}
    sql = [
        """
        SELECT t.*, c.name AS category_name
        FROM transactions t
        JOIN categories c ON c.id = t.category_id
        WHERE 1 = 1
        """
    ]
    params: list[Any] = []

    if filters.get("type") in {"income", "expense"}:
        sql.append("AND t.type = ?")
        params.append(filters["type"])
    if filters.get("category_id"):
        sql.append("AND t.category_id = ?")
        params.append(filters["category_id"])
    if filters.get("month"):
        sql.append("AND strftime('%Y-%m', t.transaction_date) = ?")
        params.append(filters["month"])
    if filters.get("q"):
        sql.append("AND (LOWER(t.title) LIKE ? OR LOWER(t.description) LIKE ?)")
        query = f"%{filters['q'].lower()}%"
        params.extend([query, query])

    sql.append("ORDER BY t.transaction_date DESC, t.id DESC")
    if limit:
        sql.append("LIMIT ?")
        params.append(limit)
    return get_db().execute(" ".join(sql), params).fetchall()


def calculate_summary(selected_month: str | None = None) -> dict[str, float | int]:
    sql = "SELECT type, SUM(amount) AS total, COUNT(*) AS count FROM transactions"
    params: list[Any] = []
    if selected_month:
        sql += " WHERE strftime('%Y-%m', transaction_date) = ?"
        params.append(selected_month)
    sql += " GROUP BY type"

    income = 0.0
    expense = 0.0
    count = 0
    for row in get_db().execute(sql, params).fetchall():
        if row["type"] == "income":
            income = row["total"] or 0.0
        elif row["type"] == "expense":
            expense = row["total"] or 0.0
        count += row["count"] or 0
    return {
        "income": income,
        "expense": expense,
        "balance": income - expense,
        "count": count,
    }


def get_expenses_by_category(selected_month: str) -> list[dict[str, Any]]:
    rows = get_db().execute(
        """
        SELECT c.name AS category_name, SUM(t.amount) AS total
        FROM transactions t
        JOIN categories c ON c.id = t.category_id
        WHERE t.type = 'expense' AND strftime('%Y-%m', t.transaction_date) = ?
        GROUP BY c.id, c.name
        ORDER BY total DESC
        """,
        (selected_month,),
    ).fetchall()
    max_total = max([row["total"] or 0 for row in rows], default=0)
    return [
        {
            "category_name": row["category_name"],
            "total": row["total"] or 0,
            "percent": round(((row["total"] or 0) / max_total) * 100, 1) if max_total else 0,
        }
        for row in rows
    ]


def get_monthly_balance() -> list[dict[str, Any]]:
    rows = get_db().execute(
        """
        SELECT
            strftime('%Y-%m', transaction_date) AS month,
            SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) AS income,
            SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) AS expense
        FROM transactions
        GROUP BY strftime('%Y-%m', transaction_date)
        ORDER BY month DESC
        LIMIT 12
        """
    ).fetchall()
    return [
        {
            "month": row["month"],
            "income": row["income"] or 0,
            "expense": row["expense"] or 0,
            "balance": (row["income"] or 0) - (row["expense"] or 0),
        }
        for row in rows
    ]


def insert_demo_data() -> None:
    db = get_db()
    existing = db.execute("SELECT COUNT(*) AS count FROM transactions").fetchone()["count"]
    if existing:
        return
    category_ids = {
        row["name"]: row["id"] for row in db.execute("SELECT id, name FROM categories").fetchall()
    }
    demo_rows = [
        ("Wynagrodzenie", 5200.00, "income", category_ids["Wynagrodzenie"], "2026-06-01", "Wpływ wynagrodzenia"),
        ("Zakupy spożywcze", 286.45, "expense", category_ids["Jedzenie"], "2026-06-02", "Tygodniowe zakupy"),
        ("Bilet miesięczny", 110.00, "expense", category_ids["Transport"], "2026-06-03", "Komunikacja miejska"),
        ("Czynsz", 1850.00, "expense", category_ids["Mieszkanie"], "2026-06-05", "Opłata za mieszkanie"),
        ("Kino", 72.00, "expense", category_ids["Rozrywka"], "2026-06-07", "Weekend"),
        ("Premia sprzedażowa", 600.00, "income", category_ids["Premia"], "2026-06-10", "Dodatkowa premia"),
        ("Leki", 64.99, "expense", category_ids["Zdrowie"], "2026-06-12", "Apteka"),
        ("Kurs online", 149.00, "expense", category_ids["Edukacja"], "2026-06-15", "Materiały szkoleniowe"),
    ]
    db.executemany(
        """
        INSERT INTO transactions
        (title, amount, type, category_id, transaction_date, description)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        demo_rows,
    )
    db.commit()


def translate_type(value: str) -> str:
    return "Przychód" if value == "income" else "Wydatek"


app = create_app()

if __name__ == "__main__":
    init_database()
    app.run(debug=True)

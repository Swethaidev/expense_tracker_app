from flask import Flask, render_template, request, redirect
from flask import Response
import sqlite3
import csv
from io import StringIO


app = Flask(__name__)

def get_db():
    conn = sqlite3.connect("expenses.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exp_date TEXT,
            title TEXT,
            amount REAL,
            category TEXT
        )
    """)
    conn.commit()
    conn.close()

@app.route("/")
def home():
    conn = get_db()
    expenses = conn.execute("SELECT * FROM expenses ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", expenses=expenses)

@app.route("/add", methods=["POST"])
def add():
    exp_date = request.form["exp_date"]
    title = request.form["title"]
    amount = float(request.form["amount"])
    category = request.form["category"]

    conn = get_db()
    conn.execute(
        "INSERT INTO expenses (exp_date, title, amount, category) VALUES (?, ?, ?, ?)",
        (exp_date, title, amount, category)
    )
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/delete/<int:eid>")
def delete_expense(eid):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id = ?", (eid,))
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/edit/<int:eid>")
def edit_expense(eid):
    conn = get_db()
    expense = conn.execute(
        "SELECT * FROM expenses WHERE id = ?", (eid,)
    ).fetchone()
    conn.close()

    return render_template("edit.html", expense=expense)

@app.route("/update/<int:eid>", methods=["POST"])
def update_expense(eid):
    exp_date = request.form["exp_date"]
    title = request.form["title"]
    amount = float(request.form["amount"])
    category = request.form["category"]

    conn = get_db()
    conn.execute("""
        UPDATE expenses
        SET exp_date = ?, title = ?, amount = ?, category = ?
        WHERE id = ?
    """, (exp_date, title, amount, category, eid))
    conn.commit()
    conn.close()

    return redirect("/")



@app.route("/dashboard")
def dashboard():
    month = request.args.get("month", "")        # like 2025-12
    category = request.args.get("category", "")  # like Food

    where = []
    params = []

    if month:
        where.append("substr(exp_date, 1, 7) = ?")
        params.append(month)

    if category:
        where.append("category = ?")
        params.append(category)

    where_sql = ("WHERE " + " AND ".join(where)) if where else ""

    conn = get_db()

    total = conn.execute(
        f"SELECT IFNULL(SUM(amount), 0) FROM expenses {where_sql}",
        params
    ).fetchone()[0]

    by_category = conn.execute(
        f"""
        SELECT category, IFNULL(SUM(amount), 0) AS total
        FROM expenses
        {where_sql}
        GROUP BY category
        ORDER BY total DESC
        """,
        params
    ).fetchall()

    categories = conn.execute("SELECT DISTINCT category FROM expenses ORDER BY category").fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        total=total,
        by_category=by_category,
        categories=[c["category"] for c in categories],
        month=month,
        selected_category=category
    )



@app.route("/export")
def export_csv():
    conn = get_db()
    rows = conn.execute(
        "SELECT exp_date, title, amount, category FROM expenses ORDER BY id DESC"
    ).fetchall()
    conn.close()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Title", "Amount", "Category"])

    for r in rows:
        writer.writerow([r["exp_date"], r["title"], r["amount"], r["category"]])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses.csv"}
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)

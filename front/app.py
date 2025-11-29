from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret")  # Replace in production

DB_CFG = {
    "host": "postgres-service",
    "database": "librarydb",
    "user": "postgres",
    "password": "postgres123",
}

def get_db_connection():
    return psycopg2.connect(**DB_CFG)

# ---------- Auth ----------
@app.route("/", methods=["GET"])
def home():
    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT role FROM users WHERE username=%s AND password=%s", (username, password))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        return render_template("login.html", error="Invalid username or password")

    session["username"] = username
    session["role"] = row[0]

    if row[0] == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("user_dashboard"))

@app.route("/logout", methods=["GET"])
def logout():
    session.clear()
    return redirect(url_for("home"))

# ---------- User Dashboard ----------
@app.route("/user", methods=["GET"])
def user_dashboard():
    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, title FROM books WHERE is_borrowed = 0 ORDER BY title;")
    available_books = [{"id": r[0], "title": r[1]} for r in cur.fetchall()]

    cur.execute("""
        SELECT id, title, borrow_date, return_date
        FROM books
        WHERE borrowed_by = %s
        ORDER BY COALESCE(borrow_date, '1900-01-01'), title;
    """, (username,))
    borrowed_books = [
        {"id": r[0], "title": r[1], "borrow_date": r[2], "return_date": r[3]}
        for r in cur.fetchall()
    ]

    cur.close()
    conn.close()

    return render_template(
        "dashboard_user.html",
        user=username,
        available_books=available_books,
        borrowed_books=borrowed_books
    )

@app.route("/borrow/<int:book_id>", methods=["GET"])
def borrow_book(book_id):
    if "username" not in session:
        return redirect(url_for("home"))

    username = session["username"]
    now = datetime.utcnow()

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE books
        SET is_borrowed = 1,
            borrowed_by = %s,
            borrow_date = %s,
            return_date = NULL
        WHERE id = %s AND is_borrowed = 0;
    """, (username, now, book_id))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("user_dashboard"))

@app.route("/return/<int:book_id>", methods=["GET"])
def return_book(book_id):
    if "username" not in session:
        return redirect(url_for("home"))

    now = datetime.utcnow()

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE books
        SET is_borrowed = 0,
            borrowed_by = NULL,
            return_date = %s,
            borrow_date = NULL
        WHERE id = %s AND is_borrowed = 1;
    """, (now, book_id))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("user_dashboard"))

# ---------- Admin Dashboard ----------
@app.route("/admin", methods=["GET"])
def admin_dashboard():
    if "username" not in session or session["role"] != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT id, title, author, is_borrowed FROM books ORDER BY id;")
    rows = cur.fetchall()
    books = [{"id": r[0], "title": r[1], "author": r[2], "available": (r[3] == 0)} for r in rows]

    total_books = len(books)
    available_count = sum(1 for b in books if b["available"])
    borrowed_count = total_books - available_count

    cur.execute("""
        SELECT b.title, u.username, b.borrow_date, b.return_date
        FROM books b
        LEFT JOIN users u ON b.borrowed_by = u.username
        WHERE b.borrowed_by IS NOT NULL
        ORDER BY COALESCE(b.borrow_date, '1900-01-01'), b.title;
    """)
    borrowed_records = [
        {"title": r[0], "username": r[1], "borrow_date": r[2], "return_date": r[3]}
        for r in cur.fetchall()
    ]

    cur.close()
    conn.close()

    return render_template(
        "dashboard_admin.html",
        user=session["username"],
        total_books=total_books,
        available_books=available_count,
        borrowed_books=borrowed_count,
        books=books,
        borrowed=borrowed_records
    )

# ---------- Admin CRUD ----------
@app.route("/admin/add_book", methods=["POST"])
def admin_add_book():
    if "username" not in session or session["role"] != "admin":
        return redirect(url_for("home"))

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()

    if title and author:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO books (title, author) VALUES (%s, %s) ON CONFLICT (title, author) DO NOTHING;",
            (title, author)
        )
        conn.commit()
        cur.close()
        conn.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/admin/edit_book/<int:book_id>", methods=["POST"])
def admin_edit_book(book_id):
    if "username" not in session or session["role"] != "admin":
        return redirect(url_for("home"))

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()

    if title and author:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE books SET title=%s, author=%s WHERE id=%s;",
            (title, author, book_id)
        )
        conn.commit()
        cur.close()
        conn.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/admin/delete_book/<int:book_id>", methods=["POST"])
def admin_delete_book(book_id):
    if "username" not in session or session["role"] != "admin":
        return redirect(url_for("home"))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM books WHERE id=%s;", (book_id,))
    conn.commit()
    cur.close()
    conn.close()

    return redirect(url_for("admin_dashboard"))

# ---------- Run ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)

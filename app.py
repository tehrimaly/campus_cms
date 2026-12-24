"""
Campus Complaint and Maintenance Management System
Flask + SQLite. No external APIs, no cloud, no AI, no payment gateway.

Modules (3):
  1. User Access        (register, login, logout, role check)
  2. Complaint Handling (students submit and track complaints)
  3. Admin and Reports  (admin views, updates status, summary report)

Roles (2): student, admin
Extra features (2): status history timeline, CSV export of summary
"""
import csv
import io
import os
import sqlite3
from functools import wraps

from flask import (Flask, Response, abort, flash, g, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-me-for-real-use"
app.config["DATABASE"] = os.path.join(BASE_DIR, "campus.db")

STATUSES = ["Pending", "In Progress", "Resolved", "Rejected"]
PRIORITIES = ["Low", "Medium", "High"]


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and seed categories plus the default admin."""
    db = sqlite3.connect(app.config["DATABASE"])
    with open(os.path.join(BASE_DIR, "schema.sql")) as f:
        db.executescript(f.read())
    for name in ["Classroom", "Laboratory", "Furniture", "Electricity", "Internet"]:
        db.execute("INSERT OR IGNORE INTO categories(name) VALUES (?)", (name,))
    db.execute(
        "INSERT OR IGNORE INTO users(full_name,email,password_hash,role) VALUES (?,?,?,?)",
        ("System Admin", "admin@campus.edu",
         generate_password_hash("admin123"), "admin"),
    )
    db.commit()
    db.close()


# ------------------------------------------------------------- auth helpers
def login_required(role=None):
    def deco(view):
        @wraps(view)
        def wrapped(*a, **kw):
            if "user_id" not in session:
                flash("Please log in first.", "error")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                abort(403)
            return view(*a, **kw)
        return wrapped
    return deco


# ----------------------------------------------------- MODULE 1: user access
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("admin_dashboard" if session["role"] == "admin"
                                else "my_complaints"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        if not name or not email or len(pw) < 6:
            flash("Name, email and a password of 6+ characters are required.", "error")
            return render_template("register.html")
        try:
            get_db().execute(
                "INSERT INTO users(full_name,email,password_hash,role) VALUES (?,?,?, 'student')",
                (name, email, generate_password_hash(pw)))
            get_db().commit()
        except sqlite3.IntegrityError:
            flash("That email is already registered.", "error")
            return render_template("register.html")
        flash("Account created. You can log in now.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        pw = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], pw):
            session.clear()
            session.update(user_id=user["id"], role=user["role"], name=user["full_name"])
            return redirect(url_for("index"))
        flash("Wrong email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# -------------------------------------------- MODULE 2: complaint handling
def validate_complaint(form):
    errors = []
    if not form.get("title", "").strip():
        errors.append("Title is required.")
    if not form.get("description", "").strip():
        errors.append("Description is required.")
    if not form.get("location", "").strip():
        errors.append("Location is required.")
    if form.get("priority") not in PRIORITIES:
        errors.append("Invalid priority.")
    return errors


@app.route("/complaints/new", methods=["GET", "POST"])
@login_required("student")
def new_complaint():
    db = get_db()
    cats = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    if request.method == "POST":
        errors = validate_complaint(request.form)
        cat = db.execute("SELECT id FROM categories WHERE id=?",
                         (request.form.get("category_id"),)).fetchone()
        if not cat:
            errors.append("Pick a valid category.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("new_complaint.html", cats=cats,
                                   priorities=PRIORITIES, form=request.form)
        cur = db.execute(
            """INSERT INTO complaints(student_id,category_id,title,description,location,priority)
               VALUES (?,?,?,?,?,?)""",
            (session["user_id"], cat["id"], request.form["title"].strip(),
             request.form["description"].strip(), request.form["location"].strip(),
             request.form["priority"]))
        db.execute(
            "INSERT INTO status_history(complaint_id,old_status,new_status,remark,changed_by) "
            "VALUES (?,?,?,?,?)",
            (cur.lastrowid, None, "Pending", "Complaint submitted", session["user_id"]))
        db.commit()
        flash(f"Complaint #{cur.lastrowid} submitted.", "success")
        return redirect(url_for("my_complaints"))
    return render_template("new_complaint.html", cats=cats, priorities=PRIORITIES, form={})


@app.route("/my-complaints")
@login_required("student")
def my_complaints():
    rows = get_db().execute(
        """SELECT c.*, cat.name AS category FROM complaints c
           JOIN categories cat ON cat.id=c.category_id
           WHERE c.student_id=? ORDER BY c.id DESC""", (session["user_id"],)).fetchall()
    return render_template("my_complaints.html", complaints=rows)


@app.route("/complaints/<int:cid>")
@login_required()
def complaint_detail(cid):
    db = get_db()
    c = db.execute(
        """SELECT c.*, cat.name AS category, u.full_name AS student
           FROM complaints c JOIN categories cat ON cat.id=c.category_id
           JOIN users u ON u.id=c.student_id WHERE c.id=?""", (cid,)).fetchone()
    if not c:
        abort(404)
    # students can only see their own complaints
    if session["role"] == "student" and c["student_id"] != session["user_id"]:
        abort(403)
    history = db.execute(
        """SELECT h.*, u.full_name AS who FROM status_history h
           JOIN users u ON u.id=h.changed_by WHERE complaint_id=? ORDER BY h.id""",
        (cid,)).fetchall()
    return render_template("detail.html", c=c, history=history, statuses=STATUSES)


# ---------------------------------------------- MODULE 3: admin and reports
@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    db = get_db()
    status = request.args.get("status", "")
    cat = request.args.get("category", "")
    sql = """SELECT c.*, cat.name AS category, u.full_name AS student
             FROM complaints c JOIN categories cat ON cat.id=c.category_id
             JOIN users u ON u.id=c.student_id WHERE 1=1"""
    params = []
    if status in STATUSES:
        sql += " AND c.status=?"
        params.append(status)
    if cat.isdigit():
        sql += " AND c.category_id=?"
        params.append(int(cat))
    sql += " ORDER BY CASE c.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, c.id DESC"
    rows = db.execute(sql, params).fetchall()
    cats = db.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return render_template("admin.html", complaints=rows, cats=cats,
                           statuses=STATUSES, sel_status=status, sel_cat=cat)


@app.route("/admin/complaints/<int:cid>/status", methods=["POST"])
@login_required("admin")
def update_status(cid):
    db = get_db()
    new = request.form.get("status", "")
    remark = request.form.get("remark", "").strip()
    c = db.execute("SELECT * FROM complaints WHERE id=?", (cid,)).fetchone()
    if not c:
        abort(404)
    if new not in STATUSES:
        flash("Invalid status.", "error")
        return redirect(url_for("complaint_detail", cid=cid))
    if new == c["status"]:
        flash("Status is already " + new + ".", "error")
        return redirect(url_for("complaint_detail", cid=cid))
    db.execute("UPDATE complaints SET status=?, updated_at=datetime('now') WHERE id=?",
               (new, cid))
    db.execute(
        "INSERT INTO status_history(complaint_id,old_status,new_status,remark,changed_by) "
        "VALUES (?,?,?,?,?)", (cid, c["status"], new, remark, session["user_id"]))
    db.commit()
    flash(f"Complaint #{cid} moved to {new}.", "success")
    return redirect(url_for("complaint_detail", cid=cid))


def summary_data():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
    by_status = {s: 0 for s in STATUSES}
    for r in db.execute("SELECT status, COUNT(*) n FROM complaints GROUP BY status"):
        by_status[r["status"]] = r["n"]
    by_cat = db.execute(
        """SELECT cat.name, COUNT(c.id) n FROM categories cat
           LEFT JOIN complaints c ON c.category_id=cat.id
           GROUP BY cat.id ORDER BY cat.name""").fetchall()
    by_pri = {p: 0 for p in PRIORITIES}
    for r in db.execute("SELECT priority, COUNT(*) n FROM complaints GROUP BY priority"):
        by_pri[r["priority"]] = r["n"]
    return total, by_status, by_cat, by_pri


@app.route("/admin/summary")
@login_required("admin")
def summary():
    total, by_status, by_cat, by_pri = summary_data()
    rate = round(100 * by_status["Resolved"] / total, 1) if total else 0
    return render_template("summary.html", total=total, by_status=by_status,
                           by_cat=by_cat, by_pri=by_pri, rate=rate)


@app.route("/admin/summary.csv")  # Extra feature 2
@login_required("admin")
def summary_csv():
    total, by_status, by_cat, by_pri = summary_data()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Section", "Item", "Count"])
    w.writerow(["Total", "All complaints", total])
    for k, v in by_status.items():
        w.writerow(["Status", k, v])
    for r in by_cat:
        w.writerow(["Category", r["name"], r["n"]])
    for k, v in by_pri.items():
        w.writerow(["Priority", k, v])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=complaint_summary.csv"})


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403, msg="You are not allowed to see this page."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, msg="Page not found."), 404


if __name__ == "__main__":
    init_db()
    app.run(debug=False, port=5000)

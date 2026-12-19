
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "college_admission_secret_2026"

DATABASE = "admission.db"
UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# DATABASE TABLE CREATION
def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            course TEXT NOT NULL,
            marks INTEGER NOT NULL,
            phone TEXT,
            address TEXT,
            document TEXT,
            status TEXT DEFAULT 'Pending',
            remarks TEXT,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()

# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html", page="home")

# STUDENT REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO students (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password))

            conn.commit()
            flash("Registration successful! Please login.")

            return redirect(url_for("student_login"))

        except sqlite3.IntegrityError:
            flash("Email already registered.")

        finally:
            conn.close()

    return render_template("index.html", page="register")

# STUDENT LOGIN
@app.route("/student-login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        student = conn.execute("""
            SELECT * FROM students WHERE email = ?
        """, (email,)).fetchone()

        conn.close()

        if student and check_password_hash(student["password"], password):

            session["student_id"] = student["id"]
            session["student_name"] = student["name"]

            return redirect(url_for("student_dashboard"))

        flash("Invalid email or password.")

    return render_template("index.html", page="student_login")

# STUDENT DASHBOARD
@app.route("/dashboard")
def student_dashboard():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    conn = get_db()

    applications = conn.execute("""
        SELECT * FROM applications
        WHERE student_id = ?
        ORDER BY id DESC
    """, (session["student_id"],)).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="dashboard",
        applications=applications
    )

# APPLICATION FORM
@app.route("/apply", methods=["GET", "POST"])
def apply():

    if "student_id" not in session:
        return redirect(url_for("student_login"))

    if request.method == "POST":

        course = request.form["course"]
        marks = request.form["marks"]
        phone = request.form["phone"]
        address = request.form["address"]

        file = request.files.get("document")
        filename = ""

        if file and file.filename:

            filename = secure_filename(file.filename)

            file.save(
                os.path.join(
                    app.config["UPLOAD_FOLDER"],
                    filename
                )
            )

        conn = get_db()

        conn.execute("""
            INSERT INTO applications
            (student_id, course, marks, phone, address, document)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            session["student_id"],
            course,
            marks,
            phone,
            address,
            filename
        ))

        conn.commit()
        conn.close()

        flash("Application submitted successfully!")

        return redirect(url_for("student_dashboard"))

    return render_template("index.html", page="apply")

# ADMIN LOGIN
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "Admin@123":

            session["admin"] = True

            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin username or password.")

    return render_template("index.html", page="admin_login")

# ADMIN DASHBOARD
@app.route("/admin-dashboard")
def admin_dashboard():

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    conn = get_db()

    total = conn.execute("""
        SELECT COUNT(*) FROM applications
    """).fetchone()[0]

    pending = conn.execute("""
        SELECT COUNT(*) FROM applications
        WHERE status = 'Pending'
    """).fetchone()[0]

    approved = conn.execute("""
        SELECT COUNT(*) FROM applications
        WHERE status = 'Approved'
    """).fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        page="admin_dashboard",
        total=total,
        pending=pending,
        approved=approved
    )

# APPLICATION LIST
@app.route("/applications")
def application_list():

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    search = request.args.get("search", "")

    conn = get_db()

    applications = conn.execute("""
        SELECT applications.*, students.name, students.email
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        WHERE students.name LIKE ?
        OR students.email LIKE ?
        ORDER BY applications.id DESC
    """, (f"%{search}%", f"%{search}%")).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="application_list",
        applications=applications
    )

# APPLICATION DETAILS AND REVIEW
@app.route("/application/<int:app_id>", methods=["GET", "POST"])
def application_detail(app_id):

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    conn = get_db()

    if request.method == "POST":

        status = request.form["status"]
        remarks = request.form["remarks"]

        conn.execute("""
            UPDATE applications
            SET status = ?, remarks = ?
            WHERE id = ?
        """, (status, remarks, app_id))

        conn.commit()

        flash("Application updated successfully!")

    application = conn.execute("""
        SELECT applications.*, students.name, students.email
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        WHERE applications.id = ?
    """, (app_id,)).fetchone()

    conn.close()

    return render_template(
        "index.html",
        page="application_detail",
        application=application
    )

# MERIT LIST
@app.route("/merit-list")
def merit_list():

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    conn = get_db()

    students = conn.execute("""
        SELECT applications.*, students.name, students.email
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        WHERE applications.status = 'Approved'
        ORDER BY applications.marks DESC
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="merit_list",
        students=students
    )

# ADMISSION CONFIRMATION
@app.route("/admissions")
def admissions():

    if not session.get("admin"):
        return redirect(url_for("admin_login"))

    conn = get_db()

    students = conn.execute("""
        SELECT applications.*, students.name, students.email
        FROM applications
        JOIN students
        ON applications.student_id = students.id
        WHERE applications.status = 'Approved'
        ORDER BY applications.marks DESC
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        page="admissions",
        students=students
    )

# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

# RUN PROJECT
if __name__ == "__main__":

    init_db()

    app.run(debug=True)
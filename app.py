from flask import Flask, request, jsonify, render_template, redirect, session
from pathlib import Path
import json
import sqlite3
from database import create_database, get_college_info, get_chat_history
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
create_database()
app.secret_key = "change-this-development-secret"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "College@2026"

DATA_FILE = Path(__file__).parent / "templates" / "college_data.json"

def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

college_data = load_data()
def save_chat_history(question, answer):
    connection = sqlite3.connect("college.db")
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO chat_history (question, answer)
        VALUES (?, ?)
    """, (question, answer))

    connection.commit()
    connection.close()

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json() or {}
    question = data.get("question", "").lower().strip()

    if any(word in question for word in [
        "time", "timing", "start", "begin", "when does college start",
        "class time", "college time"
    ]):
        category = "timetable"

    elif any(word in question for word in [
        "timetable", "subject", "class", "schedule"
    ]):
        category = "timetable"

    elif any(word in question for word in [
        "exam", "test", "internal", "semester"
    ]):
        category = "exam"

    elif any(word in question for word in [
        "holiday", "vacation", "leave"
    ]):
        category = "holiday"

    elif any(word in question for word in [
        "notice", "announcement", "update", "latest news"
    ]):
        category = "notice"

    elif any(word in question for word in [
        "contact", "phone", "email", "address"
    ]):
        category = "contact"

    else:
        return jsonify({
            "answer": "Sorry, I couldn't understand. Please ask about timetable, exams, holidays, notices or contact details."
        })

    answer = get_college_info(category)
    save_chat_history(question, answer)
    return jsonify({"answer": answer})

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect("/admin")

        return "Incorrect username or password. Please try again."

    return """
    <h2>Admin Login</h2>

    <form method="POST">
        <input type="text" name="username"
               placeholder="Enter username" required>

        <br><br>

        <input type="password" name="password"
               placeholder="Enter password" required>

        <br><br>

        <button type="submit">Login</button>
    </form>
    """


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if not session.get("admin"):
        return redirect("/admin/login")

    if request.method == "POST":
        with sqlite3.connect("college.db") as connection:
            cursor = connection.cursor()

            categories = [
                "timetable",
                "exam",
                "holiday",
                "notice",
                "contact"
            ]

            for category in categories:
                information = request.form.get(category, "")

                cursor.execute(
                    "INSERT OR REPLACE INTO college_info (category, information) VALUES (?, ?)",
                    (category, information)
                )

        return redirect("/admin")

    college_info = {}

    with sqlite3.connect("college.db") as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT category, information FROM college_info"
        )

        rows = cursor.fetchall()

        for category, information in rows:
            college_info[category] = information

    return render_template(
        "admin.html",
        college_info=college_info
    )

# ---------------- STUDENT REGISTRATION ----------------

@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")

        if not name or not email or not password:
            return "Please fill all fields."

        hashed_password = generate_password_hash(password)

        try:
            with sqlite3.connect("college.db") as connection:
                cursor = connection.cursor()

                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS students (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        password TEXT NOT NULL
                    )
                """)

                cursor.execute("""
                    INSERT INTO students (name, email, password)
                    VALUES (?, ?, ?)
                """, (name, email, hashed_password))

            return redirect("/student/login")

        except sqlite3.IntegrityError:
            return "This email is already registered."

    return render_template("student_register.html")


# ---------------- STUDENT LOGIN ----------------

@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        with sqlite3.connect("college.db") as connection:
            cursor = connection.cursor()

            cursor.execute(
                "SELECT id, name, password FROM students WHERE email = ?",
                (email,)
            )

            student = cursor.fetchone()

        if student and check_password_hash(student[2], password):
            session["student_id"] = student[0]
            session["student_name"] = student[1]
            return redirect("/student/dashboard")

        return "Invalid email or password."

    return render_template("student_login.html")


# ---------------- STUDENT DASHBOARD ----------------

@app.route("/student/dashboard")
def student_dashboard():
    if "student_id" not in session:
        return redirect("/student/login")

    return render_template(
        "student_dashboard.html",
        student_name=session["student_name"],
        chat_history=get_chat_history()
    )
# ---------------- STUDENT LOGOUT ----------------

@app.route("/student/logout")
def student_logout():
    session.pop("student_id", None)
    session.pop("student_name", None)
    return redirect("/student/login")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin/login")
if __name__ == "__main__":
    app.run(debug=True)

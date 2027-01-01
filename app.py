from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, jsonify, redirect, session
import json
import requests
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "campus.db"
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
# IMPORTANT: app route se pehle app create hona chahiye
load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "smart-campus-secret-key")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
with open("data/campus_data.json", "r", encoding="utf-8") as file:
    campus_data = json.load(file)
def save_campus_data():
    with open("data/campus_data.json", "w", encoding="utf-8") as file:
        json.dump(campus_data, file, indent=4, ensure_ascii=False)
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
       # Add profile photo column if it does not exist
    try:
        cursor.execute(
            "ALTER TABLE students ADD COLUMN profile_photo TEXT"
        )
    except sqlite3.OperationalError:
        pass
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT UNIQUE NOT NULL
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM courses")
    course_count = cursor.fetchone()[0]
    if course_count == 0:
        default_courses = [
            "Java Programming",
            "Python Programming",
            "Database Management System",
            "Web Development",
            "Artificial Intelligence"
        ]
        for course in default_courses:
            cursor.execute(
                "INSERT INTO courses (course_name) VALUES (?)",
                (course,)
            )
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notice_text TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            class_time TEXT NOT NULL,
            subject TEXT NOT NULL,
            room TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            due_date TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            marks INTEGER NOT NULL,
            total_marks INTEGER NOT NULL,
            exam_type TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM timetable")
    timetable_count = cursor.fetchone()[0]
    if timetable_count == 0:
        for day, classes in campus_data["timetable"].items():
            for item in classes:
                cursor.execute(
                    """
                    INSERT INTO timetable (day, class_time, subject, room)
                    VALUES (?, ?, ?, ?)
                    """,
                    (day, item["time"], item["subject"], item["room"])
                )
    cursor.execute("SELECT COUNT(*) FROM notices")
    notice_count = cursor.fetchone()[0]
    if notice_count == 0:
        for notice in campus_data["notices"]:
            cursor.execute(
                "INSERT INTO notices (notice_text, created_at) VALUES (?, ?)",
                (notice, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
    conn.commit()
    conn.close()
@app.route("/")
@app.route("/index")
def home():
    return render_template("index.html")
@app.route("/dashboard")
def dashboard():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    # Total courses
    cursor.execute("SELECT COUNT(*) FROM courses")
    total_courses = cursor.fetchone()[0]
    # Total notices
    cursor.execute("SELECT COUNT(*) FROM notices")
    total_notices = cursor.fetchone()[0]
    # Total classes
    cursor.execute("SELECT COUNT(*) FROM timetable")
    total_classes = cursor.fetchone()[0]
    # Today's classes
    today = datetime.now().strftime("%A").lower()
    cursor.execute(
        """
        SELECT class_time, subject, room
        FROM timetable
        WHERE day = ?
        ORDER BY id
        """,
        (today,)
    )
    today_rows = cursor.fetchall()
    today_classes = []
    for row in today_rows:
        today_classes.append({
            "time": row[0],
            "subject": row[1],
            "room": row[2]
        })
    # Attendance percentage
    cursor.execute(
        """
        SELECT status
        FROM attendance
        WHERE student_id = ?
        """,
        (session["student_id"],)
    )
    attendance_records = cursor.fetchall()
    attendance_total = len(attendance_records)
    attendance_present = sum(
        1 for record in attendance_records
        if record[0] == "Present"
    )
    if attendance_total > 0:
        attendance_percentage = round(
            (attendance_present / attendance_total) * 100,
            2
        )
    else:
        attendance_percentage = None
    # Upcoming assignment
    today_date = datetime.now().date()
    cursor.execute(
        """
        SELECT title, subject, due_date
        FROM assignments
        WHERE due_date >= ?
        ORDER BY due_date ASC
        LIMIT 1
        """,
        (today_date.strftime("%Y-%m-%d"),)
    )
    assignment = cursor.fetchone()
    upcoming_assignment = None
    if assignment:
        due_date = datetime.strptime(
            assignment[2],
            "%Y-%m-%d"
        ).date()
        days_left = (due_date - today_date).days
        upcoming_assignment = {
            "title": assignment[0],
            "subject": assignment[1],
            "due_date": assignment[2],
            "days_left": days_left
        }
    # Latest notice
    cursor.execute(
        """
        SELECT notice_text
        FROM notices
        ORDER BY id DESC
        LIMIT 1
        """
    )
    notice = cursor.fetchone()
    latest_notice = notice[0] if notice else None
    conn.close()
    return render_template(
        "dashboard.html",
        student_name=session["student_name"],
        total_courses=total_courses,
        total_notices=total_notices,
        total_classes=total_classes,
        today=today.title(),
        today_classes=today_classes,
        attendance_percentage=attendance_percentage,
        upcoming_assignment=upcoming_assignment,
        latest_notice=latest_notice
    )
@app.route("/chatbot")
def chatbot():
    if "student_id" not in session:
        return redirect("/login")
    return render_template("chatbot.html")
@app.route("/timetable")
def timetable():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT day, class_time, subject, room
        FROM timetable
        ORDER BY id
    """)
    rows = cursor.fetchall()
    conn.close()
    timetable_data = {}
    for row in rows:
        day = row[0]
        if day not in timetable_data:
            timetable_data[day] = []
        timetable_data[day].append({
            "time": row[1],
            "subject": row[2],
            "room": row[3]
        })
    print("TIMETABLE TEMPLATE PATH:", app.jinja_loader.searchpath)
    return render_template(
        "timetable.html",
        timetable=timetable_data
    )
@app.route("/notices")
def notices():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT notice_text FROM notices ORDER BY id DESC"
    )
    notice_rows = cursor.fetchall()
    conn.close()
    notices = [row[0] for row in notice_rows]
    return render_template(
        "notices.html",
        notices=notices
    )
@app.route("/courses")
def courses():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute("SELECT course_name FROM courses ORDER BY id")
    course_rows = cursor.fetchall()
    conn.close()
    courses = [row[0] for row in course_rows]
    return render_template(
        "courses.html",
        courses=courses
    )
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        hashed_password = generate_password_hash(password)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO students (name, email, password) VALUES (?, ?, ?)",
                (name, email, hashed_password)
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except sqlite3.IntegrityError:
            conn.close()
            return "Email already registered!"
    return render_template("register.html")
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        conn = sqlite3.connect("campus.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM students WHERE email = ?",
            (email,)
        )
        student = cursor.fetchone()
        conn.close()
        if student and check_password_hash(student[3], password):
            session["student_id"] = student[0]
            session["student_name"] = student[1]
            session["student_email"] = student[2]
            return redirect("/dashboard")
        return "Invalid Email or Password!"
    return render_template("login.html")
@app.route("/attendance")
def attendance():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT subject, date, status
        FROM attendance
        WHERE student_id = ?
        ORDER BY date DESC
        """,
        (session["student_id"],)
    )
    records = cursor.fetchall()
    total_classes = len(records)
    present_classes = sum(1 for record in records if record[2] == "Present")
    absent_classes = total_classes - present_classes
    if total_classes > 0:
        percentage = round((present_classes / total_classes) * 100, 2)
    else:
        percentage = 0
    conn.close()
    return render_template(
        "attendance.html",
        records=records,
        total_classes=total_classes,
        present_classes=present_classes,
        absent_classes=absent_classes,
        percentage=percentage
    )
@app.route("/assignments")
def assignments():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT title, subject, description, due_date
        FROM assignments
        ORDER BY due_date ASC
        """
    )
    assignment_rows = cursor.fetchall()
    conn.close()
    return render_template(
        "assignments.html",
        assignments=assignment_rows
    )
@app.route("/results")
def results():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT subject, exam_type, marks, total_marks
        FROM results
        WHERE student_id = ?
        ORDER BY id DESC
        """,
        (session["student_id"],)
    )
    result_rows = cursor.fetchall()
    conn.close()
    return render_template(
        "results.html",
        results=result_rows
    )
@app.route("/profile")
def profile():
    if "student_id" not in session:
        return redirect("/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, name, email, profile_photo
        FROM students
        WHERE id = ?
        """,
        (session["student_id"],)
    )
    student = cursor.fetchone()
    conn.close()
    return render_template(
        "profile.html",
        student=student
    )
@app.route("/upload-profile-photo", methods=["POST"])
def upload_profile_photo():
    if "student_id" not in session:
        return redirect("/login")
    if "profile_photo" not in request.files:
        return redirect("/profile")
    photo = request.files["profile_photo"]
    if photo.filename == "":
        return redirect("/profile")
    allowed_extensions = {"png", "jpg", "jpeg", "webp"}
    if "." not in photo.filename:
        return "Invalid image file!"
    extension = photo.filename.rsplit(".", 1)[1].lower()
    if extension not in allowed_extensions:
        return "Only JPG, JPEG, PNG and WEBP images are allowed!"
    import os
    upload_folder = os.path.join(
        app.root_path,
        "static",
        "images",
        "profiles"
    )
    os.makedirs(upload_folder, exist_ok=True)
    filename = f"student_{session['student_id']}.{extension}"
    photo_path = os.path.join(
        upload_folder,
        filename
    )
    photo.save(photo_path)
    database_photo_path = f"images/profiles/{filename}"
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE students
        SET profile_photo = ?
        WHERE id = ?
        """,
        (
            database_photo_path,
            session["student_id"]
        )
    )
    conn.commit()
    conn.close()
    return redirect("/profile")
# ==========================================
# FREE AI BRAIN - OLLAMA
# ==========================================
def get_free_ai_response(question):
    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "qwen3:1.7b",
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "You are SmartCampus AI. "
                            "Help students with Python, Java, DBMS, "
                            "AI and other academic subjects. "
                            "Reply in Hindi, English or Hinglish."
                        )
                    },
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                "stream": False,
                "options": {"num_predict": 350}
            },
            timeout=120
        )
        response.raise_for_status()
        data = response.json()
        return (
            data.get("message", {}).get("content", "").strip()
            or "AI response nahi mila."
        )
    except requests.RequestException as error:
        print("Ollama Error:", error)
        return "⚠️ Local AI connect nahi ho raha."
# ==========================================
# EXISTING CHATBOT ROUTE - ISKO MAT HATAO
# ==========================================
@app.route("/ask", methods=["POST"])
def ask():
    if "student_id" not in session:
        return jsonify({"reply": "Please login to use AI Assistant."}), 401
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip().lower()
    if not message:
        return jsonify({"reply": "Please enter your question."}), 400
    student_id = session["student_id"]
    conn = sqlite3.connect("campus.db")
    try:
        cursor = conn.cursor()
        if any(term in message for term in ("attendance", "attendence", "haziri", "haaziri", "हाजिरी", "हाज़िरी", "उपस्थिति")):
            cursor.execute("""
                SELECT COUNT(*), COALESCE(SUM(CASE WHEN LOWER(TRIM(status)) = 'present' THEN 1 ELSE 0 END), 0)
                FROM attendance WHERE student_id = ?
            """, (student_id,))
            total, present = cursor.fetchone()
            if total == 0:
                reply = "📊 Your attendance records are not available yet."
            else:
                percentage = round(present * 100 / total, 2)
                reply = (f"📊 Your Attendance Report\nTotal Classes: {total}\nPresent: {present}"
                         f"\nAbsent: {total - present}\nAttendance: {percentage}%")
                reply += "\n⚠️ Attendance below 75%." if percentage < 75 else "\n✅ Attendance is 75% or above."
        elif any(term in message for term in ("assignment", "homework", "असाइनमेंट")):
            cursor.execute("SELECT title, subject, due_date FROM assignments ORDER BY due_date ASC LIMIT 15")
            rows = cursor.fetchall()
            if rows:
                reply = "📝 College Assignments:\n" + "\n".join(
                    f"• {title} ({subject}) — Due: {due}" for title, subject, due in rows
                )
                reply += "\nNote: Submission tracking is not yet implemented."
            else:
                reply = "📝 No assignments available."
        elif any(term in message for term in ("result", "marks", "score", "grade", "नंबर", "मार्क्स")):
            cursor.execute("""
                SELECT subject, exam_type, marks, total_marks FROM results
                WHERE student_id = ? ORDER BY id DESC LIMIT 15
            """, (student_id,))
            rows = cursor.fetchall()
            reply = ("🎓 Your Results:\n" + "\n".join(
                f"• {subject} ({exam}): {marks}/{total}" for subject, exam, marks, total in rows
            )) if rows else "🎓 Your results are not available yet."
        elif any(term in message for term in ("notice", "announcement", "सूचना")):
            cursor.execute("SELECT notice_text FROM notices ORDER BY id DESC LIMIT 5")
            rows = cursor.fetchall()
            reply = ("📢 Latest Notices:\n" + "\n".join(f"• {r[0]}" for r in rows)) if rows else "📢 No notices available."
        elif any(term in message for term in ("course", "subject", "विषय")) and not any(term in message for term in ("timetable", "lecture", "class")):
            cursor.execute("SELECT course_name FROM courses ORDER BY id")
            rows = cursor.fetchall()
            reply = ("📚 Available Courses:\n" + "\n".join(f"• {r[0]}" for r in rows)) if rows else "📚 No courses available."
        elif any(term in message for term in ("timetable", "time table", "lecture", "next class", "today", "tomorrow", "schedule", "class", "कल", "आज", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार")) or any(day in message for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")):
            now = datetime.now()
            days = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
            hindi_days = {"सोमवार": "monday", "मंगलवार": "tuesday", "बुधवार": "wednesday", "गुरुवार": "thursday", "शुक्रवार": "friday", "शनिवार": "saturday", "रविवार": "sunday"}
            if "tomorrow" in message or "कल" in message or message.startswith("kal"):
                selected_day = (now + timedelta(days=1)).strftime("%A").lower()
            elif "today" in message or "आज" in message or "aaj" in message or "next class" in message or "next lecture" in message:
                selected_day = now.strftime("%A").lower()
            else:
                selected_day = next((d for d in days if d in message), None)
                if selected_day is None:
                    selected_day = next((day for hindi, day in hindi_days.items() if hindi in message), None)
            if selected_day is None:
                selected_day = now.strftime("%A").lower()
            cursor.execute(
                "SELECT class_time, subject, room FROM timetable WHERE LOWER(day) = ? ORDER BY id",
                (selected_day,)
            )
            rows = cursor.fetchall()
            if "next class" in message or "next lecture" in message:
                upcoming = []
                for time_text, subject, room in rows:
                    start_text = time_text.split("-")[0].strip()
                    for fmt in ("%I:%M %p", "%H:%M", "%I %p"):
                        try:
                            parsed = datetime.strptime(start_text, fmt)
                            lecture_time = now.replace(hour=parsed.hour, minute=parsed.minute, second=0, microsecond=0)
                            if lecture_time > now:
                                upcoming.append((lecture_time, time_text, subject, room))
                            break
                        except ValueError:
                            continue
                if upcoming:
                    _, time_text, subject, room = min(upcoming)
                    reply = f"⏰ Next lecture: {subject} at {time_text}, Room {room}."
                else:
                    reply = "🎉 No upcoming lectures found for today."
            else:
                reply = (f"📅 {selected_day.title()} Timetable:\n" + "\n".join(
                    f"• {time_text} — {subject} — Room {room}" for time_text, subject, room in rows
                )) if rows else f"📅 No classes scheduled for {selected_day.title()}."
        elif message in ("hello", "hi", "hey", "namaste", "नमस्ते"):
            reply = "Hello 👋 I am your Smart Campus Assistant. Ask me about attendance, timetable, assignments, results or notices."
        else:
            reply = get_free_ai_response(str(data.get("message", "")).strip())
        return jsonify({"reply": reply})
    except sqlite3.Error:
        app.logger.exception("Academic assistant database error")
        return jsonify({"reply": "Database is temporarily unavailable. Please try again."}), 500
    finally:
        conn.close()
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")
@app.route("/admin")
def admin():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    return render_template("admin.html")
@app.route("/admin/lecture-notification")
def admin_lecture_notification():
    if not session.get("admin_logged_in"):
        return {
            "status": "error",
            "message": "Admin not logged in"
        }
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    today = datetime.now().strftime("%A").lower()
    cursor.execute(
        """
        SELECT class_time, subject, room
        FROM timetable
        WHERE day = ?
        ORDER BY id
        """,
        (today,)
    )
    rows = cursor.fetchall()
    conn.close()
    lectures = []
    for row in rows:
        lectures.append({
            "time": row[0],
            "subject": row[1],
            "room": row[2]
        })
    return {
        "status": "success",
        "day": today.title(),
        "lectures": lectures
    }
@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect("/admin/login")
@app.route("/admin/notices", methods=["GET", "POST"])
def admin_notices():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    if request.method == "POST":
        new_notice = request.form["notice"].strip()
        if new_notice:
            cursor.execute(
                "INSERT INTO notices (notice_text, created_at) VALUES (?, ?)",
                (
                    new_notice,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )
            conn.commit()
        conn.close()
        return redirect("/admin/notices")
    cursor.execute(
        "SELECT id, notice_text, created_at FROM notices ORDER BY id DESC"
    )
    notices = cursor.fetchall()
    conn.close()
    return render_template(
        "admin_notices.html",
        notices=notices
    )
@app.route("/admin/notices/delete/<int:notice_id>")
def delete_notice(notice_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM notices WHERE id = ?",
        (notice_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/notices")
@app.route("/admin/courses", methods=["GET", "POST"])
def admin_courses():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    if request.method == "POST":
        new_course = request.form["course"].strip()
        if new_course:
            try:
                cursor.execute(
                    "INSERT INTO courses (course_name) VALUES (?)",
                    (new_course,)
                )
                conn.commit()
            except sqlite3.IntegrityError:
                pass
        conn.close()
        return redirect("/admin/courses")
    cursor.execute(
        "SELECT id, course_name FROM courses ORDER BY id"
    )
    courses = cursor.fetchall()
    conn.close()
    return render_template(
        "admin_courses.html",
        courses=courses
    )
@app.route("/admin/courses/delete/<int:course_id>")
def delete_course(course_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM courses WHERE id = ?",
        (course_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/courses")
@app.route("/admin/timetable", methods=["GET", "POST"])
def admin_timetable():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    if request.method == "POST":
        day = request.form["day"].lower().strip()
        time = request.form["time"].strip()
        subject = request.form["subject"].strip()
        room = request.form["room"].strip()
        if day and time and subject and room:
            cursor.execute(
                """
                INSERT INTO timetable (day, class_time, subject, room)
                VALUES (?, ?, ?, ?)
                """,
                (day, time, subject, room)
            )
            conn.commit()
        conn.close()
        return redirect("/admin/timetable")
    cursor.execute(
        """
        SELECT id, day, class_time, subject, room
        FROM timetable
        ORDER BY id
        """
    )
    rows = cursor.fetchall()
    conn.close()
    timetable_data = {}
    for row in rows:
        day = row[1]
        if day not in timetable_data:
            timetable_data[day] = []
        timetable_data[day].append({
            "id": row[0],
            "time": row[2],
            "subject": row[3],
            "room": row[4]
        })
    return render_template(
        "admin_timetable.html",
        timetable=timetable_data
    )
@app.route("/admin/timetable/delete/<int:class_id>")
def delete_timetable(class_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM timetable WHERE id = ?",
        (class_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/timetable")
@app.route("/admin/attendance", methods=["GET", "POST"])
def admin_attendance():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM students ORDER BY name")
    students = cursor.fetchall()
    cursor.execute("SELECT course_name FROM courses ORDER BY id")
    courses = cursor.fetchall()
    if request.method == "POST":
        student_id = request.form["student_id"]
        subject = request.form["subject"]
        date = request.form["date"]
        status = request.form["status"]
        # Check duplicate attendance
        cursor.execute(
            """
            SELECT id
            FROM attendance
            WHERE student_id = ?
            AND subject = ?
            AND date = ?
            """,
            (student_id, subject, date)
        )
        existing_attendance = cursor.fetchone()
        if existing_attendance:
            conn.close()
            return "Attendance already marked for this student, subject and date!"
        # Insert attendance
        cursor.execute(
            """
            INSERT INTO attendance (student_id, subject, date, status)
            VALUES (?, ?, ?, ?)
            """,
            (student_id, subject, date, status)
        )
        conn.commit()
        conn.close()
        return redirect("/admin/attendance")
    cursor.execute(
        """
        SELECT attendance.id,
               students.name,
               attendance.subject,
               attendance.date,
               attendance.status
        FROM attendance
        JOIN students ON attendance.student_id = students.id
        ORDER BY attendance.id DESC
        """
    )
    attendance_records = cursor.fetchall()
    conn.close()
    return render_template(
        "admin_attendance.html",
        students=students,
        courses=courses,
        attendance_records=attendance_records
    )
@app.route("/admin/attendance/delete/<int:attendance_id>")
def delete_attendance(attendance_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM attendance WHERE id = ?",
        (attendance_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/attendance")
@app.route("/admin/assignments", methods=["GET", "POST"])
def admin_assignments():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute("SELECT course_name FROM courses ORDER BY id")
    courses = cursor.fetchall()
    if request.method == "POST":
        title = request.form["title"].strip()
        subject = request.form["subject"].strip()
        description = request.form["description"].strip()
        due_date = request.form["due_date"].strip()
        if not title or not subject or not description or not due_date:
            conn.close()
            return "All assignment fields are required!"
        try:
            selected_due_date = datetime.strptime(
                due_date,
                "%Y-%m-%d"
            ).date()
        except ValueError:
            conn.close()
            return "Invalid due date!"
        today_date = datetime.now().date()
        if selected_due_date < today_date:
            conn.close()
            return "Assignment due date cannot be in the past!"
        cursor.execute(
            """
            INSERT INTO assignments
            (title, subject, description, due_date, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                title,
                subject,
                description,
                due_date,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )
        conn.commit()
        conn.close()
        return redirect("/admin/assignments")
    cursor.execute(
        """
        SELECT id, title, subject, description, due_date
        FROM assignments
        ORDER BY id DESC
        """
    )
    assignments = cursor.fetchall()
    conn.close()
    return render_template(
        "admin_assignments.html",
        courses=courses,
        assignments=assignments
    )
@app.route("/admin/assignments/delete/<int:assignment_id>")
def delete_assignment(assignment_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM assignments WHERE id = ?",
        (assignment_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/assignments")
@app.route("/admin/results", methods=["GET", "POST"])
def admin_results():
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM students ORDER BY name")
    students = cursor.fetchall()
    cursor.execute("SELECT course_name FROM courses ORDER BY id")
    courses = cursor.fetchall()
    if request.method == "POST":
        student_id = request.form["student_id"]
        subject = request.form["subject"]
        exam_type = request.form["exam_type"]
        marks = request.form["marks"]
        total_marks = request.form["total_marks"]
        try:
            marks = int(marks)
            total_marks = int(total_marks)
        except ValueError:
            conn.close()
            return "Marks must be valid numbers!"
        if marks < 0 or total_marks <= 0:
            conn.close()
            return "Marks cannot be negative and total marks must be greater than 0!"
        if marks > total_marks:
            conn.close()
            return "Obtained marks cannot be greater than total marks!"
        cursor.execute(
            """
            INSERT INTO results
            (student_id, subject, marks, total_marks, exam_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                subject,
                marks,
                total_marks,
                exam_type,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )
        conn.commit()
        conn.close()
        return redirect("/admin/results")
    cursor.execute(
        """
        SELECT results.id,
               students.name,
               results.subject,
               results.exam_type,
               results.marks,
               results.total_marks
        FROM results
        JOIN students ON results.student_id = students.id
        ORDER BY results.id DESC
        """
    )
    results = cursor.fetchall()
    conn.close()
    return render_template(
        "admin_results.html",
        students=students,
        courses=courses,
        results=results
    )
@app.route("/admin/results/delete/<int:result_id>")
def delete_result(result_id):
    if not session.get("admin_logged_in"):
        return redirect("/admin/login")
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM results WHERE id = ?",
        (result_id,)
    )
    conn.commit()
    conn.close()
    return redirect("/admin/results")
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect("/admin")
        else:
            return render_template(
                "admin_login.html",
                error="Invalid username or password!"
            )
    return render_template("admin_login.html")
@app.route("/admin/attendance-notification")
def admin_attendance_notification():
    # Admin login check
    if not session.get("admin_logged_in"):
        return {
            "status": "error",
            "message": "Admin not logged in"
        }
    conn = sqlite3.connect("campus.db")
    cursor = conn.cursor()
    today_date = datetime.now().strftime("%Y-%m-%d")
    # Check whether attendance exists for today
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM attendance
        WHERE date = ?
        """,
        (today_date,)
    )
    attendance_count = cursor.fetchone()[0]
    conn.close()
    if attendance_count == 0:
        return {
            "status": "success",
            "attendance_pending": True,
            "date": today_date,
            "message": "Today's attendance is pending."
        }
    return {
        "status": "success",
        "attendance_pending": False,
        "date": today_date,
        "message": "Today's attendance has been updated."
    }

# Initialize database when the application starts
init_db()

if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)

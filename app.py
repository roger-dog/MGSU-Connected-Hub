from flask import Flask, render_template, request, redirect, flash, session
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "gsu_connected_hub_secret"

# ==========================
# Create Database Folder
# ==========================

os.makedirs("database", exist_ok=True)

# ==========================
# Database Initialization
# ==========================

def init_db():

    conn = sqlite3.connect("database/gsu.db")
    cur = conn.cursor()

    # Users Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(

        id INTEGER PRIMARY KEY AUTOINCREMENT,

        username TEXT UNIQUE,

        password TEXT,

        role TEXT

    )
    """)

    # Enrollment Table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS enrollment(

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    username TEXT UNIQUE,

    fullname TEXT,

    father_name TEXT,

    mother_name TEXT,

    gender TEXT,

    age INTEGER,

    blood_group TEXT,

    phone TEXT,

    email TEXT,

    address TEXT,

    branch TEXT,

    qualification TEXT,

    college TEXT,

    state TEXT,

    semester TEXT,

    technical TEXT,

    technical_other TEXT,

    interest TEXT,

    skills TEXT,

    other_skills TEXT,

    remarks TEXT,

    signature TEXT

)
    """)

    conn.commit()
    conn.close()


init_db()

# ==========================
# Home
# ==========================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================
# Login
# ==========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database/gsu.db")
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )

        user = cur.fetchone()

        conn.close()

        if user:

            session["username"] = user[1]
            session["role"] = user[3]

            flash("Login Successful", "success")
            return redirect("/dashboard")

        flash("Invalid Username or Password", "danger")

    return render_template("login.html")


# ==========================
# Signup
# ==========================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]
        confirm = request.form["confirm_password"]
        role = request.form["role"]
        secret = request.form.get("secret_key", "")

        if password != confirm:

            flash("Passwords do not match", "danger")
            return redirect("/signup")

        if role == "ob" and secret != "GSU2026OB":

            flash("Invalid Committee Secret Key", "danger")
            return redirect("/signup")

        conn = sqlite3.connect("database/gsu.db")
        cur = conn.cursor()

        try:

            cur.execute(
                "INSERT INTO users(username,password,role) VALUES(?,?,?)",
                (username, password, role)
            )

            conn.commit()

            # Login session create
            session["username"] = username
            session["role"] = role
            
            flash("Account Created Successfully", "success")

            return redirect("/enrollment")

        except sqlite3.IntegrityError:

            flash("Username already exists", "danger")

        finally:

            conn.close()

    return render_template("signup.html")


# ==========================
# Enrollment
# ==========================

@app.route("/enrollment", methods=["GET", "POST"])
def enrollment():

    if request.method == "POST":

        technical = ", ".join(request.form.getlist("technical[]"))
        interest = ", ".join(request.form.getlist("interest[]"))
        skills = ", ".join(request.form.getlist("skills[]"))

        conn = sqlite3.connect("database/gsu.db")
        cur = conn.cursor()

        cur.execute("""

        INSERT INTO enrollment(

        username,
        fullname,
        father_name,
        mother_name,
        gender,
        age,
        blood_group,
        phone,
        email,
        address,
        branch,
        qualification,
        college,
        state,
        semester,
        technical,
        technical_other,
        interest,
        skills,
        other_skills,
        remarks,
        signature

        )

        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)

        """,(

        session["username"],
        request.form["fullname"],
        request.form["father_name"],
        request.form["mother_name"],
        request.form["gender"],
        request.form["age"],
        request.form["blood_group"],
        request.form["phone"],
        request.form["email"],
        request.form["address"],
        request.form["branch"],
        request.form["qualification"],
        request.form["college"],
        request.form["state"],
        request.form["semester"],
        technical,
        request.form["technical_other"],
        interest,
        skills,
        request.form["other_skills"],
        request.form["remarks"],
        request.form["signature"]

        ))

        conn.commit()
        conn.close()

        flash("Enrollment Submitted Successfully", "success")

        return redirect("/dashboard")

    return render_template("enrollment.html")


# ==========================
# Dashboard
# ==========================

@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/gsu.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM enrollment WHERE username=?",
        (session["username"],)
    )

    student = cur.fetchone()

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        student=student
    )


# ==========================
# My Profile
# ==========================

@app.route("/profile")
def profile():

    if "username" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/gsu.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM enrollment WHERE username=?",
        (session["username"],)
    )

    student = cur.fetchone()

    conn.close()

    if student is None:
        flash("Please complete your enrollment first.", "warning")
        return redirect("/enrollment")

    return render_template(
        "profile.html",
        student=student
    )
# ==========================
# Committee Dashboard
# ==========================

@app.route("/admin")
def admin():

    if "username" not in session:
        return redirect("/login")

    if session.get("role") != "ob":
        flash("Access Denied", "danger")
        return redirect("/dashboard")

    search = request.args.get("search", "").strip()

    conn = sqlite3.connect("database/gsu.db")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if search:

        cur.execute("""

        SELECT *

        FROM enrollment

        WHERE

        username LIKE ?

        OR fullname LIKE ?

        OR father_name LIKE ?

        OR mother_name LIKE ?

        OR phone LIKE ?

        OR email LIKE ?

        OR branch LIKE ?

        OR address LIKE ?

        OR qualification LIKE ?

        ORDER BY id DESC

        """,(

        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%",
        f"%{search}%"

        ))

    else:

        cur.execute("""

        SELECT *

        FROM enrollment

        ORDER BY id DESC

        """)

    students = cur.fetchall()

    # Dashboard Statistics

    cur.execute("SELECT COUNT(*) FROM enrollment")
    total_members = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM enrollment WHERE gender='Male'")
    male = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM enrollment WHERE gender='Female'")
    female = cur.fetchone()[0]

    cur.execute("SELECT COUNT(DISTINCT branch) FROM enrollment")
    branches = cur.fetchone()[0]

    conn.close()

    return render_template(

        "admin.html",

        students=students,

        search=search,

        total_members=total_members,

        male=male,

        female=female,

        branches=branches

    )
# ==========================
# Delete Student
# ==========================

@app.route("/delete_student/<int:id>")
def delete_student(id):

    if "username" not in session:
        return redirect("/login")

    if session.get("role") != "ob":
        flash("Access Denied", "danger")
        return redirect("/dashboard")

    conn = sqlite3.connect("database/gsu.db")
    cur = conn.cursor()

    cur.execute("DELETE FROM enrollment WHERE id=?", (id,))

    conn.commit()
    conn.close()

    flash("Student Deleted Successfully", "success")

    return redirect("/admin")

# ==========================
# View Student
# ==========================

@app.route("/view_student/<int:id>")
def view_student(id):

    if "username" not in session:
        return redirect("/login")

    if session.get("role") != "ob":
        flash("Access Denied", "danger")
        return redirect("/dashboard")

    conn = sqlite3.connect("database/gsu.db")
    conn.row_factory = sqlite3.Row

    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM enrollment WHERE id=?",
        (id,)
    )

    student = cur.fetchone()

    conn.close()

    if student is None:

        flash("Student Not Found", "danger")

        return redirect("/admin")

    return render_template(
        "view_student.html",
        student=student
    )

# ==========================
# Edit Student
# ==========================

@app.route("/edit_student/<int:id>", methods=["GET","POST"])
def edit_student(id):

    if "username" not in session:
        return redirect("/login")

    if session.get("role") != "ob":
        flash("Access Denied", "danger")
        return redirect("/dashboard")

    conn = sqlite3.connect("database/gsu.db")
    conn.row_factory = sqlite3.Row

    cur = conn.cursor()

    if request.method == "POST":

        cur.execute("""

        UPDATE enrollment SET

        fullname=?,
        father_name=?,
        mother_name=?,
        gender=?,
        age=?,
        blood_group=?,
        phone=?,
        email=?,
        address=?,
        branch=?,
        qualification=?

        WHERE id=?

        """,(

        request.form["fullname"],
        request.form["father_name"],
        request.form["mother_name"],
        request.form["gender"],
        request.form["age"],
        request.form["blood_group"],
        request.form["phone"],
        request.form["email"],
        request.form["address"],
        request.form["branch"],
        request.form["qualification"],
        id

        ))

        conn.commit()

        conn.close()

        flash("Student Updated Successfully","success")

        return redirect("/admin")

    cur.execute(
        "SELECT * FROM enrollment WHERE id=?",
        (id,)
    )

    student = cur.fetchone()

    conn.close()

    return render_template(
        "edit_student.html",
        student=student
    )
# ==========================
# Logout
# ==========================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

# ==========================
# Run
# ==========================



if __name__ == "__main__":

    app.run(debug=True)
from flask import Flask, request, render_template, redirect, session
import sqlite3
import pdfplumber
import os
import random

app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['UPLOAD_FOLDER'] = 'uploads'

# ----------- HARD CODED JOB ROLE -----------
REQUIRED_SKILLS = [
    "python",
    "sql",
    "flask",
    "html",
    "css",
    "javascript"
]

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ----------- DATABASE INIT -----------
def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        candidate_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        resume_text TEXT,
        experience_years INTEGER,
        score INTEGER,
        status TEXT,
        match_percentage INTEGER
    )
    """)

    conn.commit()
    conn.close()


# ----------- SCORING FUNCTION -----------
def calculate_score(resume_text):

    keywords = [
        "python", "flask", "sql",
        "machine learning", "data",
        "html", "css", "javascript",
        "aws", "docker"
    ]

    resume_text = resume_text.lower()

    match_count = 0

    for word in keywords:
        if word in resume_text:
            match_count += 1

    match_percentage = int((match_count / len(keywords)) * 100)

    score = match_percentage

    if score >= 70:
        status = "Highly Recommended"
    elif score >= 50:
        status = "Recommended"
    else:
        status = "Not Selected"

    experience_years = match_count  # basic simulation

    return score, status, experience_years, match_percentage

# ----------- DUMMY DATA GENERATOR -----------
def generate_dummy_data():

    names = [
        "Arjun Kumar", "Sneha Reddy", "Rahul Sharma", "Priya Nair",
        "Vikram Rao", "Anjali Mehta", "Karan Verma", "Divya Iyer",
        "Rohit Singh", "Meera Patel"
    ]

    skills_pool = [
        "python", "sql", "flask", "aws", "machine learning",
        "tableau", "html", "css", "javascript"
    ]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    for i in range(60):

        name = random.choice(names) + f" {i}"
        email = f"user{i}@example.com"

        selected_skills = random.sample(skills_pool, random.randint(3, 6))
        experience = random.randint(0, 3)

        resume_text = " ".join(selected_skills) + f" {experience} year experience"

        score, status, experience_years, match = calculate_score(resume_text)

        cursor.execute("""
            INSERT INTO candidates
            (name, email, resume_text, experience_years, score, status, match_percentage)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, email, resume_text, experience_years, score, status, match))

    conn.commit()
    conn.close()


# ----------- ROUTES -----------

@app.route("/")
def home():
    return render_template("upload.html")


@app.route("/admin", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect("/results")
        else:
            return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")


@app.route("/upload", methods=["POST"])
def upload_resume():

    name = request.form["name"]
    email = request.form["email"]
    file = request.files["resume"]

    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    resume_text = ""
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            resume_text += page.extract_text() or ""

    score, status, experience_years, match = calculate_score(resume_text)

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO candidates
        (name, email, resume_text, experience_years, score, status, match_percentage)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, email, resume_text, experience_years, score, status, match))

    conn.commit()
    conn.close()

    return redirect("/admin")


@app.route("/results")
def results():

    if not session.get("admin"):
        return redirect("/admin")

    search_query = request.args.get("search", "")
    filter_status = request.args.get("status", "")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    query = """
        SELECT name, email, score, status, match_percentage
        FROM candidates
        WHERE 1=1
    """

    params = []

    if search_query:
        query += " AND name LIKE ?"
        params.append(f"%{search_query}%")

    if filter_status:
        query += " AND status = ?"
        params.append(filter_status)

    query += " ORDER BY score DESC"

    cursor.execute(query, params)
    data = cursor.fetchall()

    # Top 5
    top5 = data[:5]

    # Dashboard Stats
    cursor.execute("SELECT COUNT(*) FROM candidates")
    total_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Highly Recommended'")
    high_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Recommended'")
    rec_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Not Selected'")
    not_count = cursor.fetchone()[0]

    conn.close()

    return render_template("results.html",
                           candidates=data,
                           top5=top5,
                           search_query=search_query,
                           filter_status=filter_status,
                           total_count=total_count,
                           high_count=high_count,
                           rec_count=rec_count,
                           not_count=not_count)

@app.route("/generate_dummy")
def generate_dummy():

    if not session.get("admin"):
        return redirect("/admin")

    generate_dummy_data()
    return redirect("/results")


@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/admin")


@app.route("/analytics")
def analytics():

    if not session.get("admin"):
        return redirect("/admin")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM candidates")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Highly Recommended'")
    high = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Recommended'")
    recommended = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Not Selected'")
    not_selected = cursor.fetchone()[0]

    conn.close()

    return render_template("analytics.html",
                           total=total,
                           high=high,
                           recommended=recommended,
                           not_selected=not_selected)

import random

def insert_dummy_data():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    # Check if table already has data
    cursor.execute("SELECT COUNT(*) FROM candidates")
    count = cursor.fetchone()[0]

    if count > 0:
        conn.close()
        return   # Do NOT insert again

    import random

    skills_list = [
        "Python Flask SQL",
        "Java Spring MySQL",
        "HTML CSS JavaScript",
        "React Node MongoDB",
        "Machine Learning Python Pandas",
        "Data Analysis Excel SQL",
        "C++ DSA Algorithms",
        "AWS Docker DevOps",
        "Cybersecurity Networking",
        "UI UX Figma"
    ]

    names = [
        "Arjun Kumar", "Sneha Reddy", "Rahul Sharma",
        "Priya Singh", "Vikram Rao", "Ananya Das",
        "Rohit Verma", "Meera Joshi",
        "Karan Patel", "Divya Nair"
    ]

    for i in range(60):

        name = random.choice(names) + f" {i}"
        email = f"user{i}@example.com"
        skills = random.choice(skills_list)

        score = random.randint(45, 95)
        match_percentage = random.randint(50, 100)

        if score >= 80:
            status = "Highly Recommended"
        elif score >= 60:
            status = "Recommended"
        else:
            status = "Not Selected"

        cursor.execute("""
            INSERT INTO candidates (name, email, score, status, match_percentage)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, score, status, match_percentage))

    conn.commit()
        # Dashboard Stats
    cursor.execute("SELECT COUNT(*) FROM candidates")
    total_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Highly Recommended'")
    high_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Recommended'")
    rec_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM candidates WHERE status='Not Selected'")
    not_count = cursor.fetchone()[0]

    conn.close()


if __name__ == "__main__":
    insert_dummy_data()
    app.run(host="0.0.0.0", port=5000)

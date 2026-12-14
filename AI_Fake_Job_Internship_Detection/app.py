import os, re, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from document_utils import extract_text
from detector import analyze_text

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-development-secret")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
UPLOAD_DIR = os.path.join("uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED = {"pdf", "docx", "txt", "png", "jpg", "jpeg"}
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///fake_job_detection.db")
engine = create_engine(DATABASE_URL, future=True)

def init_db():
    with engine.begin() as conn:
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTO_INCREMENT,
          name VARCHAR(120) NOT NULL,
          email VARCHAR(190) UNIQUE NOT NULL,
          password_hash VARCHAR(255) NOT NULL,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """ if DATABASE_URL.startswith("mysql") else """
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """))
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS analyses (
          id INTEGER PRIMARY KEY AUTO_INCREMENT,
          user_id INTEGER NOT NULL,
          filename VARCHAR(255),
          input_type VARCHAR(30),
          risk_score INTEGER NOT NULL,
          verdict VARCHAR(40) NOT NULL,
          findings TEXT,
          created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """ if DATABASE_URL.startswith("mysql") else """
        CREATE TABLE IF NOT EXISTS analyses (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          user_id INTEGER NOT NULL, filename TEXT, input_type TEXT,
          risk_score INTEGER NOT NULL, verdict TEXT NOT NULL,
          findings TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """))

try:
    init_db()
except SQLAlchemyError as exc:
    print("Database initialization failed:", exc)

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

@app.route("/")
def home():
    return redirect(url_for("dashboard") if session.get("user_id") else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Enter your name, a valid email and a password of at least 8 characters.", "error")
            return render_template("register.html")
        try:
            with engine.begin() as conn:
                result = conn.execute(text(
                    "INSERT INTO users (name,email,password_hash) VALUES (:n,:e,:p)"
                ), {"n": name, "e": email, "p": generate_password_hash(password)})
                user_id = result.lastrowid
            session["user_id"], session["name"] = user_id, name
            return redirect(url_for("dashboard"))
        except SQLAlchemyError:
            flash("That email may already be registered, or the database is unavailable.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with engine.connect() as conn:
            user = conn.execute(text("SELECT * FROM users WHERE email=:e"), {"e": email}).mappings().first()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"], session["name"] = user["id"], user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", name=session.get("name"))

@app.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    if request.method == "GET":
        return render_template("upload.html")
    content = request.form.get("paragraph", "").strip()
    input_type, filename = "paragraph", None
    uploaded = request.files.get("document")
    if uploaded and uploaded.filename:
        filename = secure_filename(uploaded.filename)
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED:
            flash("Unsupported file. Upload PDF, DOCX, TXT, PNG or JPG.", "error")
            return redirect(url_for("analyze"))
        safe_name = secrets.token_hex(8) + "_" + filename
        path = os.path.join(UPLOAD_DIR, safe_name)
        uploaded.save(path)
        try:
            content = extract_text(path, ext)
            input_type = "image" if ext in {"png", "jpg", "jpeg"} else ext.upper()
        except Exception as exc:
            flash(f"Could not read this file: {exc}", "error")
            return redirect(url_for("analyze"))
    if not content:
        flash("Please paste text or upload a supported file.", "error")
        return redirect(url_for("analyze"))
    if len(content) < 30:
        flash("Please provide more text for a useful analysis (at least 30 characters).", "warning")
        return redirect(url_for("analyze"))
    result = analyze_text(content)
    with engine.begin() as conn:
        conn.execute(text("""
          INSERT INTO analyses (user_id,filename,input_type,risk_score,verdict,findings)
          VALUES (:u,:f,:t,:s,:v,:d)
        """), {"u": session["user_id"], "f": filename, "t": input_type,
               "s": result["score"], "v": result["verdict"], "d": " | ".join(result["findings"])})
    return render_template("result.html", result=result, filename=filename, input_type=input_type)

@app.route("/history")
@login_required
def history():
    with engine.connect() as conn:
        rows = conn.execute(text("""
          SELECT filename,input_type,risk_score,verdict,created_at
          FROM analyses WHERE user_id=:u ORDER BY id DESC LIMIT 50
        """), {"u": session["user_id"]}).mappings().all()
    return render_template("history.html", rows=rows)

if __name__ == "__main__":
    app.run(debug=True)

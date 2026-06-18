"""
models.py

Simple SQLite-backed models and helpers for users and evaluation storage.
Uses builtin `sqlite3` and `werkzeug.security` for password hashing.
"""
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), 'database.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create users and evaluations tables if they don't exist."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            skill TEXT,
            question TEXT,
            score INTEGER,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def create_user(full_name, email, password):
    conn = get_conn()
    cur = conn.cursor()
    password_hash = generate_password_hash(password)
    try:
        cur.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
            (full_name, email, password_hash),
        )
        conn.commit()
        user_id = cur.lastrowid
    except Exception:
        user_id = None
    conn.close()
    return user_id


def get_user_by_email(email):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email = ?", (email,))
    row = cur.fetchone()
    conn.close()
    return row


def get_user_by_id(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row


def verify_user(email, password):
    user = get_user_by_email(email)
    if not user:
        return None
    if check_password_hash(user['password_hash'], password):
        return user
    return None


def store_evaluation(user_id, skill, question, score):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO evaluations (user_id, skill, question, score) VALUES (?, ?, ?, ?)",
        (user_id, skill, question, score),
    )
    conn.commit()
    conn.close()


def get_user_evaluation_stats(user_id):
    """Return simple stats: total answers, average score, distinct skills."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) as total, AVG(score) as avg_score FROM evaluations WHERE user_id = ?", (user_id,))
    summary = cur.fetchone()
    cur.execute("SELECT DISTINCT skill FROM evaluations WHERE user_id = ?", (user_id,))
    skills = [r['skill'] for r in cur.fetchall()]
    conn.close()
    return {
        'total_answers': summary['total'] or 0,
        'avg_score': round(summary['avg_score'], 2) if summary['avg_score'] is not None else None,
        'skills': skills,
    }


import sqlite3

DB_NAME = "history.db"


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                games INTEGER DEFAULT 0,
                correct INTEGER DEFAULT 0,
                total INTEGER DEFAULT 0
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_year INTEGER,
                description TEXT,
                source TEXT
            )
        """)

        conn.commit()


def save_result(user_id, username, correct, total):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO users
            (user_id, username, games, correct, total)
            VALUES (?, ?, 1, ?, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                games = games + 1,
                correct = correct + excluded.correct,
                total = total + excluded.total
        """, (user_id, username, correct, total))

        conn.commit()


def get_stats(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("""
            SELECT games, correct, total
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()


def add_event(title, year, description, source=""):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO events
            (title, event_year, description, source)
            VALUES (?, ?, ?, ?)
        """, (title, year, description, source))

        conn.commit()


def get_events():
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("""
            SELECT title, event_year, description, source
            FROM events
            ORDER BY event_year
        """).fetchall()


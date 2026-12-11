"""Optional local SQLite history of demo run summaries."""
import sqlite3
from contextlib import contextmanager

from backend.config import DATABASE_PATH, DATA_DIR


def connect():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS simulation_run (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, location_label TEXT NOT NULL, selected_class TEXT NOT NULL, selected_mode TEXT NOT NULL, demo_score REAL NOT NULL, model_version TEXT NOT NULL)")
    db.commit()
    return db


@contextmanager
def session():
    db = connect()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def add_run(location, selected_class, selected_mode, score, model_version):
    with session() as db:
        cur = db.execute("INSERT INTO simulation_run (created_at, location_label, selected_class, selected_mode, demo_score, model_version) VALUES (datetime('now'), ?, ?, ?, ?, ?)",
                         (location, selected_class, selected_mode, score, model_version))
        return cur.lastrowid


def list_runs():
    with session() as db:
        return [dict(row) for row in db.execute("SELECT * FROM simulation_run ORDER BY id DESC LIMIT 50")]


def delete_run(run_id):
    with session() as db:
        cur = db.execute("DELETE FROM simulation_run WHERE id = ?", (run_id,))
        return cur.rowcount > 0


def clear_runs():
    with session() as db:
        db.execute("DELETE FROM simulation_run")

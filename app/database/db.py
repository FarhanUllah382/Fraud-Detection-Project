"""
Database Layer — SQLite via sqlite3 (no ORM dependency)
Stores every prediction with full metadata.
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

DB_PATH = Path("data/predictions.db")
DB_PATH.parent.mkdir(exist_ok=True)


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they do not exist."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                message         TEXT    NOT NULL,
                clean_text      TEXT,
                prediction      TEXT    NOT NULL,
                spam_conf       REAL,
                ham_conf        REAL,
                risk_score      INTEGER,
                model_used      TEXT,
                timestamp       TEXT    NOT NULL
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_timestamp
            ON predictions (timestamp)
        """)
        conn.commit()
    logger.info("Database initialised.")


def save_prediction(
    message: str,
    clean_text: str,
    prediction: str,
    spam_conf: float,
    ham_conf: float,
    risk_score: int,
    model_used: str,
) -> int:
    """Insert a prediction record. Returns the new row id."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_conn() as conn:
        cur = conn.execute("""
            INSERT INTO predictions
                (message, clean_text, prediction, spam_conf, ham_conf,
                 risk_score, model_used, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (message, clean_text, prediction, spam_conf, ham_conf,
              risk_score, model_used, ts))
        conn.commit()
        return cur.lastrowid


def get_history(limit: int = 100, offset: int = 0,
                search: Optional[str] = None) -> List[Dict]:
    """Fetch prediction history, newest first."""
    with _get_conn() as conn:
        if search:
            rows = conn.execute("""
                SELECT * FROM predictions
                WHERE message LIKE ?
                ORDER BY id DESC LIMIT ? OFFSET ?
            """, (f"%{search}%", limit, offset)).fetchall()
        else:
            rows = conn.execute("""
                SELECT * FROM predictions
                ORDER BY id DESC LIMIT ? OFFSET ?
            """, (limit, offset)).fetchall()
    return [dict(r) for r in rows]


def get_statistics() -> Dict:
    """Aggregate stats for the analytics dashboard."""
    with _get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        spam  = conn.execute(
            "SELECT COUNT(*) FROM predictions WHERE prediction='spam'"
        ).fetchone()[0]
        ham   = total - spam

        # Daily counts (last 7 days)
        daily = []
        for i in range(6, -1, -1):
            day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
            day_spam = conn.execute("""
                SELECT COUNT(*) FROM predictions
                WHERE prediction='spam' AND timestamp LIKE ?
            """, (f"{day}%",)).fetchone()[0]
            day_ham = conn.execute("""
                SELECT COUNT(*) FROM predictions
                WHERE prediction='ham' AND timestamp LIKE ?
            """, (f"{day}%",)).fetchone()[0]
            daily.append({"date": day, "spam": day_spam, "ham": day_ham})

        # Weekly (last 4 weeks)
        weekly = []
        for i in range(3, -1, -1):
            start = datetime.now() - timedelta(weeks=i+1)
            end   = datetime.now() - timedelta(weeks=i)
            w_spam = conn.execute("""
                SELECT COUNT(*) FROM predictions
                WHERE prediction='spam'
                  AND timestamp >= ? AND timestamp < ?
            """, (start.strftime("%Y-%m-%d"),
                  end.strftime("%Y-%m-%d"))).fetchone()[0]
            w_ham = conn.execute("""
                SELECT COUNT(*) FROM predictions
                WHERE prediction='ham'
                  AND timestamp >= ? AND timestamp < ?
            """, (start.strftime("%Y-%m-%d"),
                  end.strftime("%Y-%m-%d"))).fetchone()[0]
            weekly.append({
                "week": f"W{4-i}",
                "spam": w_spam,
                "ham":  w_ham,
            })

    spam_pct = round(spam / max(total, 1) * 100, 1)
    return {
        "total":    total,
        "spam":     spam,
        "ham":      ham,
        "spam_pct": spam_pct,
        "daily":    daily,
        "weekly":   weekly,
    }


def export_to_csv(path: str = "data/export.csv") -> str:
    """Export full history to CSV. Returns file path."""
    import csv
    rows = get_history(limit=100_000)
    if not rows:
        return ""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    logger.info(f"Exported {len(rows)} rows to {path}")
    return path

"""
database.py
Lightweight SQLite persistence for products and reviews.
No external DB server needed - just a local sentiscope.db file.
"""

import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "sentiscope.db")


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with _conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT UNIQUE NOT NULL,
                searched_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id  INTEGER NOT NULL,
                author      TEXT,
                title       TEXT,
                text        TEXT NOT NULL,
                rating      INTEGER,
                platform    TEXT,
                date        TEXT,
                sentiment   TEXT,
                score       REAL,
                keywords    TEXT,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)
        conn.commit()
    print(f"[DB] Initialized at {DB_PATH}")


def save_reviews(product_name, reviews):
    """Upsert product and replace its reviews."""
    with _conn() as conn:
        # Upsert product
        conn.execute(
            "INSERT OR REPLACE INTO products (name, searched_at) VALUES (?, CURRENT_TIMESTAMP)",
            (product_name,)
        )
        row = conn.execute("SELECT id FROM products WHERE name = ?", (product_name,)).fetchone()
        product_id = row["id"]

        # Clear old reviews for fresh results
        conn.execute("DELETE FROM reviews WHERE product_id = ?", (product_id,))

        # Insert new reviews
        for r in reviews:
            conn.execute("""
                INSERT INTO reviews
                    (product_id, author, title, text, rating, platform, date, sentiment, score, keywords)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                product_id,
                r.get("author", ""),
                r.get("title", ""),
                r.get("text", ""),
                r.get("rating", 3),
                r.get("platform", ""),
                r.get("date", ""),
                r.get("sentiment", "neutral"),
                r.get("score", 0.0),
                json.dumps(r.get("keywords", []))
            ))
        conn.commit()
    print(f"[DB] Saved {len(reviews)} reviews for '{product_name}'")


def get_reviews(product_name):
    """Return all stored reviews for a product."""
    with _conn() as conn:
        row = conn.execute("SELECT id FROM products WHERE name = ?", (product_name,)).fetchone()
        if not row:
            return []
        rows = conn.execute(
            "SELECT * FROM reviews WHERE product_id = ? ORDER BY date DESC",
            (row["id"],)
        ).fetchall()

        reviews = []
        for r in rows:
            reviews.append({
                "author":    r["author"],
                "title":     r["title"],
                "text":      r["text"],
                "rating":    r["rating"],
                "platform":  r["platform"],
                "date":      r["date"],
                "sentiment": r["sentiment"],
                "score":     r["score"],
                "keywords":  json.loads(r["keywords"] or "[]")
            })
        return reviews


def get_all_products():
    """Return list of all searched product names."""
    with _conn() as conn:
        rows = conn.execute(
            "SELECT name, searched_at FROM products ORDER BY searched_at DESC"
        ).fetchall()
        return [{"name": r["name"], "searched_at": r["searched_at"]} for r in rows]

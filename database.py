# database.py
import sqlite3
from datetime import datetime

DB_PATH = "scraping.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS reservas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha_scrape TEXT NOT NULL,
        nombre TEXT,
        pista TEXT,
        hora TEXT,
        precio REAL,
        url TEXT,
        UNIQUE(url, hora)
    );
    """)
    conn.commit()
    conn.close()

def save_rows(rows):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    sql = """
    INSERT INTO reservas (fecha_scrape, nombre, pista, hora, precio, url)
    VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT(url, hora)
    DO UPDATE SET
        nombre = excluded.nombre,
        pista = excluded.pista,
        precio = excluded.precio,
        fecha_scrape = excluded.fecha_scrape;
    """

    now = datetime.utcnow().isoformat()

    data = [
        (now, r["nombre"], r["pista"], r["hora"], r["precio"], r["url"])
        for r in rows
    ]

    c.executemany(sql, data)
    conn.commit()
    conn.close()
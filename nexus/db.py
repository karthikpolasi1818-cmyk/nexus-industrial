import sqlite3
from contextlib import contextmanager
from .config import DB

SCHEMA="""
CREATE TABLE IF NOT EXISTS equipment(
 id TEXT PRIMARY KEY, source TEXT NOT NULL CHECK(source IN ('demo','cmapss')),
 label TEXT NOT NULL, criticality INTEGER NOT NULL DEFAULT 3 CHECK(criticality BETWEEN 1 AND 5));
CREATE TABLE IF NOT EXISTS telemetry(
 event_id TEXT PRIMARY KEY, equipment_id TEXT NOT NULL REFERENCES equipment(id),
 cycle INTEGER NOT NULL CHECK(cycle>0), observed_at TEXT NOT NULL, signals TEXT NOT NULL,
 UNIQUE(equipment_id,cycle));
CREATE INDEX IF NOT EXISTS telemetry_equipment_cycle ON telemetry(equipment_id,cycle DESC);
CREATE TABLE IF NOT EXISTS predictions(
 event_id TEXT PRIMARY KEY REFERENCES telemetry(event_id),
 model_version TEXT NOT NULL, result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS maintenance(
 id INTEGER PRIMARY KEY AUTOINCREMENT, equipment_id TEXT NOT NULL REFERENCES equipment(id),
 created_at TEXT NOT NULL, priority TEXT NOT NULL, recommendation TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','approved','declined')),
 reviewer TEXT, reviewed_at TEXT);
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL, action TEXT NOT NULL, created_at TEXT NOT NULL);
"""

@contextmanager
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB,timeout=30)
    con.row_factory=sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback();raise
    finally: con.close()

def init():
    with connect() as con:
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(SCHEMA)

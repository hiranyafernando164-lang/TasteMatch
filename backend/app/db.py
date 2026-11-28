import os, sqlite3
from pathlib import Path

DB_PATH = os.environ.get("TASTEMATCH_DB", str(Path(__file__).resolve().parent.parent / "tastematch.db"))
SCHEMA = Path(__file__).with_name("schema.sql")

def connect(path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(path or DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def _cols(conn, table):
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}

def migrate(conn) -> None:
    """Upgrade databases created by older versions (adds custom foods and gram logging)."""
    if _cols(conn, "foods") and "owner_id" not in _cols(conn, "foods"):
        # The old table had UNIQUE(name); rebuild it so two users can have a food with the same name.
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.executescript("""
            CREATE TABLE foods_new (
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, cuisine TEXT NOT NULL,
              diet TEXT NOT NULL CHECK (diet IN ('vegan','vegetarian','non-veg')),
              calories INTEGER NOT NULL, protein REAL NOT NULL, carbs REAL NOT NULL, fat REAL NOT NULL,
              tags TEXT NOT NULL DEFAULT '', owner_id INTEGER REFERENCES users(id), serving_g REAL);
            INSERT INTO foods_new (id,name,cuisine,diet,calories,protein,carbs,fat,tags)
              SELECT id,name,cuisine,diet,calories,protein,carbs,fat,tags FROM foods;
            DROP TABLE foods;
            ALTER TABLE foods_new RENAME TO foods;
        """)
        conn.execute("PRAGMA foreign_keys = ON")
    if _cols(conn, "meal_log") and "grams" not in _cols(conn, "meal_log"):
        conn.execute("ALTER TABLE meal_log ADD COLUMN grams REAL")

def init_db(path: str | None = None) -> None:
    from .seed import seed_foods
    conn = connect(path)
    try:
        migrate(conn)
        conn.executescript(SCHEMA.read_text())
        seed_foods(conn)
        conn.commit()
    finally:
        conn.close()

def get_conn():
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()

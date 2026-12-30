"""SQLite persistence and transactional verification operations."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import secrets
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  id INTEGER PRIMARY KEY,
  sku TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS codes (
  id INTEGER PRIMARY KEY,
  product_id INTEGER NOT NULL REFERENCES products(id),
  digest TEXT NOT NULL UNIQUE,
  hint TEXT NOT NULL,
  batch TEXT NOT NULL,
  issued_at TEXT NOT NULL,
  revoked_at TEXT,
  scan_count INTEGER NOT NULL DEFAULT 0,
  last_verified_at TEXT
);
CREATE TABLE IF NOT EXISTS verification_events (
  id INTEGER PRIMARY KEY,
  code_id INTEGER NOT NULL REFERENCES codes(id),
  verified_at TEXT NOT NULL,
  result TEXT NOT NULL CHECK(result IN ('first_scan','repeat_scan','revoked'))
);
CREATE INDEX IF NOT EXISTS code_product_idx ON codes(product_id);
CREATE INDEX IF NOT EXISTS event_code_idx ON verification_events(code_id);
"""

def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

def digest(code):
    return hashlib.sha256(code.encode("ascii")).hexdigest()

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self):
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(SCHEMA)

    def create_product(self, sku, name):
        with self.connect() as conn:
            cur = conn.execute("INSERT INTO products(sku,name,created_at) VALUES(?,?,?)",
                               (sku, name, now()))
            return dict(conn.execute("SELECT * FROM products WHERE id=?", (cur.lastrowid,)).fetchone())

    def products(self):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(
                "SELECT p.*, COUNT(c.id) AS issued_codes FROM products p LEFT JOIN codes c ON p.id=c.product_id GROUP BY p.id ORDER BY p.id DESC")]

    def issue(self, product_id, batch, quantity):
        with self.connect() as conn:
            if not conn.execute("SELECT 1 FROM products WHERE id=?", (product_id,)).fetchone():
                return None
            output = []
            for _ in range(quantity):
                code = secrets.token_hex(16).upper()
                cur = conn.execute("INSERT INTO codes(product_id,digest,hint,batch,issued_at) VALUES(?,?,?,?,?)",
                                   (product_id, digest(code), code[-6:], batch, now()))
                output.append({"id": cur.lastrowid, "code": code, "batch": batch})
            return output

    def verify(self, code):
        with self.connect() as conn:
            # Serialize updates, so simultaneous first scans cannot both win.
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT c.*,p.name,p.sku FROM codes c JOIN products p ON c.product_id=p.id WHERE digest=?",
                (digest(code),)).fetchone()
            if row is None:
                return {"status": "unknown", "message": "Code not recognized. Contact the seller or manufacturer."}
            stamp = now()
            if row["revoked_at"]:
                status = "revoked"
                count = row["scan_count"]
                message = "This code has been revoked. Contact the seller or manufacturer."
            else:
                count = row["scan_count"] + 1
                status = "first_scan" if count == 1 else "repeat_scan"
                message = ("Registered code verified for the first time." if count == 1 else
                           "This registered code has been checked before. Inspect the packaging and contact the seller if concerned.")
                conn.execute("UPDATE codes SET scan_count=?,last_verified_at=? WHERE id=?", (count, stamp, row["id"]))
            conn.execute("INSERT INTO verification_events(code_id,verified_at,result) VALUES(?,?,?)",
                         (row["id"], stamp, status))
            return {"status": status, "message": message, "product": {"name": row["name"], "sku": row["sku"]},
                    "batch": row["batch"], "scan_count": count}

    def revoke(self, code_id):
        with self.connect() as conn:
            cur = conn.execute("UPDATE codes SET revoked_at=COALESCE(revoked_at,?) WHERE id=?", (now(), code_id))
            return cur.rowcount == 1

    def codes(self, limit, offset):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute(
                """SELECT c.id, c.product_id, p.sku, c.hint, c.batch, c.issued_at, c.revoked_at, c.scan_count,
                c.last_verified_at FROM codes c JOIN products p ON c.product_id=p.id
                ORDER BY c.id DESC LIMIT ? OFFSET ?""", (limit, offset))]

    def stats(self):
        with self.connect() as conn:
            return dict(conn.execute("""SELECT
              (SELECT COUNT(*) FROM products) AS products,
              (SELECT COUNT(*) FROM codes) AS issued,
              (SELECT COUNT(*) FROM codes WHERE scan_count > 0) AS verified,
              (SELECT COUNT(*) FROM codes WHERE revoked_at IS NOT NULL) AS revoked,
              (SELECT COUNT(*) FROM verification_events WHERE result='repeat_scan') AS repeat_scans
            """).fetchone())

"""Product verification domain service. Plaintext codes are never stored."""
import hashlib
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

CODE_RE = re.compile(r"^[A-F0-9]{32}$")

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def normalize(value):
    if not isinstance(value, str) or len(value) > 80:
        raise ValueError("Enter a valid verification code.")
    value = value.strip().replace("-", "").upper()
    if not CODE_RE.fullmatch(value):
        raise ValueError("Enter a 32-character hexadecimal code.")
    return value

def digest(code):
    return hashlib.sha256(code.encode("ascii")).hexdigest()

def display(code):
    return "-".join(code[i:i+8] for i in range(0, 32, 8))

class VerificationService:
    def __init__(self, db_path):
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS batches (
                id INTEGER PRIMARY KEY, product TEXT NOT NULL,
                reference TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS codes (
                digest TEXT PRIMARY KEY, batch_id INTEGER NOT NULL REFERENCES batches(id),
                checks INTEGER NOT NULL DEFAULT 0,
                first_checked TEXT, last_checked TEXT
            );
            CREATE INDEX IF NOT EXISTS code_batch ON codes(batch_id);
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return _Connection(db)

    def issue(self, product, reference, quantity):
        if not isinstance(product, str) or not 1 <= len(product.strip()) <= 120:
            raise ValueError("Product name must be 1–120 characters.")
        if not isinstance(reference, str) or not 1 <= len(reference.strip()) <= 80:
            raise ValueError("Batch reference must be 1–80 characters.")
        if type(quantity) is not int or not 1 <= quantity <= 500:
            raise ValueError("Quantity must be a whole number from 1 to 500.")
        product, reference = product.strip(), reference.strip()
        with self.connect() as db:
            batch = db.execute("INSERT INTO batches(product, reference, created_at) VALUES(?,?,?)",
                               (product, reference, now())).lastrowid
            codes = []
            for _ in range(quantity):
                while True:
                    raw = secrets.token_hex(16).upper()
                    cursor = db.execute("INSERT OR IGNORE INTO codes(digest,batch_id) VALUES(?,?)",
                                        (digest(raw), batch))
                    if cursor.rowcount:
                        codes.append(display(raw))
                        break
        return {"batch_id": batch, "product": product, "reference": reference, "codes": codes}

    def verify(self, code):
        key = digest(normalize(code))
        timestamp = now()
        with self.connect() as db:
            # Serialize concurrent first-check decisions.
            db.execute("BEGIN IMMEDIATE")
            record = db.execute("""SELECT codes.checks, batches.product, batches.reference
                FROM codes JOIN batches ON batches.id=codes.batch_id WHERE digest=?""", (key,)).fetchone()
            if record is None:
                return {"status": "not_found"}
            db.execute("""UPDATE codes SET checks=checks+1, first_checked=COALESCE(first_checked, ?),
                          last_checked=? WHERE digest=?""", (timestamp, timestamp, key))
            return {"status": "first_check" if record["checks"] == 0 else "repeat_check",
                    "product": record["product"], "reference": record["reference"],
                    "checks": record["checks"] + 1}

    def summary(self):
        with self.connect() as db:
            totals = db.execute("""SELECT COUNT(*) AS issued,
                      COALESCE(SUM(CASE WHEN checks>0 THEN 1 ELSE 0 END),0) AS checked,
                      COALESCE(SUM(checks),0) AS checks FROM codes""").fetchone()
            batches = db.execute("""SELECT b.id, b.product, b.reference, b.created_at,
                COUNT(c.digest) AS issued, SUM(CASE WHEN c.checks>0 THEN 1 ELSE 0 END) AS checked,
                COALESCE(SUM(c.checks),0) AS checks FROM batches b
                LEFT JOIN codes c ON c.batch_id=b.id GROUP BY b.id ORDER BY b.id DESC LIMIT 100""").fetchall()
            return {**dict(totals), "batches": [dict(row) for row in batches]}

class _Connection:
    """sqlite connection context that also closes the connection."""
    def __init__(self, db):
        self.db = db
    def __enter__(self):
        return self.db.__enter__()
    def __exit__(self, *args):
        try:
            return self.db.__exit__(*args)
        finally:
            self.db.close()

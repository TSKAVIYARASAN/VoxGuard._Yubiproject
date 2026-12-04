"""Storage for SQLite (local) and PostgreSQL (Docker). Only masked text is ever written."""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS calls (
        call_id TEXT PRIMARY KEY, agent_id TEXT NOT NULL, created_at TEXT NOT NULL,
        compliance_status TEXT NOT NULL, risk_level TEXT NOT NULL, risk_score INTEGER NOT NULL,
        payload_hash TEXT NOT NULL, audit TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS violations (
        call_id TEXT NOT NULL REFERENCES calls(call_id), seq INTEGER NOT NULL,
        category TEXT NOT NULL, severity TEXT NOT NULL, rule_id TEXT NOT NULL,
        PRIMARY KEY (call_id, seq))""",
    "CREATE INDEX IF NOT EXISTS idx_calls_created ON calls(created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_calls_status ON calls(compliance_status, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_calls_agent ON calls(agent_id)",
    "CREATE INDEX IF NOT EXISTS idx_violations_category ON violations(category)",
]


class DuplicateConflict(Exception):
    """The call_id already exists with different content."""


class Repository:
    def __init__(self, url: str) -> None:
        self.postgres = url.startswith(("postgres://", "postgresql://"))
        self.url = url
        self._local = threading.local()
        with self._tx() as cur:
            for statement in SCHEMA:
                cur.execute(statement)

    def _connect(self):
        if self.postgres:
            import psycopg  # only needed for PostgreSQL deployments
            return psycopg.connect(self.url)
        import sqlite3
        connection = sqlite3.connect(self.url.removeprefix("sqlite:///"), timeout=30)
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @contextmanager
    def _tx(self):
        """One transaction on this thread's connection; a broken connection is discarded."""
        connection = getattr(self._local, "connection", None)
        if connection is None or getattr(connection, "closed", False):
            connection = self._local.connection = self._connect()
        cursor = connection.cursor()
        try:
            yield cursor
            connection.commit()
        except Exception:
            try:
                connection.rollback()
            except Exception:
                self._local.connection = None
            raise
        finally:
            cursor.close()

    def _sql(self, statement: str) -> str:
        return statement.replace("?", "%s") if self.postgres else statement

    def _fetch(self, statement: str, args: tuple = ()) -> list[tuple]:
        with self._tx() as cur:
            cur.execute(self._sql(statement), args)
            return cur.fetchall()

    def find(self, call_id: str) -> tuple[str, dict] | None:
        rows = self._fetch("SELECT payload_hash, audit FROM calls WHERE call_id = ?", (call_id,))
        return (rows[0][0], json.loads(rows[0][1])) if rows else None

    def save(self, audit: dict, payload_hash: str) -> tuple[dict, bool]:
        """Atomically store a call and its violations. Returns (stored audit, created)."""
        with self._tx() as cur:
            cur.execute(self._sql(
                "INSERT INTO calls VALUES (?,?,?,?,?,?,?,?) ON CONFLICT (call_id) DO NOTHING"),
                (audit["call_id"], audit["agent_id"], audit["created_at"], audit["compliance_status"],
                 audit["risk_level"], audit["risk_score"], payload_hash, json.dumps(audit)))
            created = cur.rowcount == 1
            if created:
                for seq, v in enumerate(audit["violations"]):
                    cur.execute(self._sql("INSERT INTO violations VALUES (?,?,?,?,?)"),
                                (audit["call_id"], seq, v["category"], v["severity"], v["rule_id"]))
        if created:
            return audit, True
        stored_hash, stored = self.find(audit["call_id"])
        if stored_hash != payload_hash:
            raise DuplicateConflict(audit["call_id"])
        return stored, False

    def search(self, query: str = "", status: str = "", level: str = "",
               limit: int = 50, offset: int = 0) -> tuple[int, list[dict]]:
        clauses, args = [], []
        if query:
            escaped = query.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            clauses.append("(LOWER(call_id) LIKE ? ESCAPE '\\' OR LOWER(agent_id) LIKE ? ESCAPE '\\')")
            args += [f"%{escaped}%"] * 2
        if status:
            clauses.append("compliance_status = ?")
            args.append(status)
        if level:
            clauses.append("risk_level = ?")
            args.append(level)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        total = self._fetch(f"SELECT COUNT(*) FROM calls{where}", tuple(args))[0][0]
        rows = self._fetch(f"SELECT audit FROM calls{where} ORDER BY created_at DESC, call_id DESC "
                           "LIMIT ? OFFSET ?", (*args, limit, offset))
        return total, [json.loads(r[0]) for r in rows]

    def analytics(self) -> dict:
        statuses = dict(self._fetch("SELECT compliance_status, COUNT(*) FROM calls GROUP BY compliance_status"))
        critical = self._fetch("SELECT COUNT(*) FROM calls WHERE risk_level = 'CRITICAL'")[0][0]
        categories = self._fetch("SELECT category, COUNT(*) FROM violations GROUP BY category ORDER BY 2 DESC")
        agents = self._fetch(
            "SELECT agent_id, COUNT(*), SUM(CASE WHEN compliance_status = 'FAILED' THEN 1 ELSE 0 END), "
            "AVG(risk_score) FROM calls GROUP BY agent_id ORDER BY 3 DESC, 1 LIMIT 50")
        return {
            "total_calls": sum(statuses.values()),
            "safe_calls": statuses.get("PASSED", 0),
            "needs_review": statuses.get("NEEDS_REVIEW", 0),
            "failed_calls": statuses.get("FAILED", 0),
            "critical_alerts": critical,
            "violations": sum(c for _, c in categories),
            "by_category": [{"category": c, "count": n} for c, n in categories],
            "agents": [{"agent_id": a, "calls": n, "failed": int(f), "average_risk": round(float(r), 1)}
                       for a, n, f, r in agents],
        }

    def ping(self) -> bool:
        return self._fetch("SELECT 1")[0][0] == 1

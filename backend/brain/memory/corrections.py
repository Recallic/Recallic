"""
Corrections: what was believed, and when it was withdrawn.

"The meeting was Tuesday, not Monday" is not a new fact that replaces an old one; the old statement was wrong. An edit
with keep_previous moves the old version here instead of dropping it, linked to the memory that replaced it. The text is
kept only in this table: search, facts and answers never read it, so a withdrawn statement cannot answer a question.

Two clocks: `said_at` is when the message was said (a memory's `timestamp`), `recorded_at` when Recallic stored it.
Together with `withdrawn_at` they answer "what did we believe on 3 March?" (`known`). recorded_at is empty for memories
stored before it existed; nothing is guessed. What was deleted, or edited without keep_previous, is gone and not listed.
"""
import sqlite3
import time


class Corrections:
    def __init__(self, db_path):
        self.db_path = db_path  # the memories' own database
        with self._connect() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS withdrawn_memories (
                memory_id INTEGER PRIMARY KEY, user_id TEXT NOT NULL, agent_id TEXT, content TEXT NOT NULL, said_at REAL,
                recorded_at REAL, withdrawn_at REAL NOT NULL, withdrawn_by TEXT, reason TEXT, replaced_by INTEGER)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_withdrawn_user ON withdrawn_memories(user_id, withdrawn_at)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_withdrawn_by ON withdrawn_memories(user_id, replaced_by)")

    def _connect(self):
        return _Closing(self.db_path)

    def withdraw(self, user_id, memory_id, by=None, reason=None):
        """Copies a memory here (the caller then removes it from the live stores). True if it existed."""
        with self._connect() as c:
            return c.execute("""INSERT OR REPLACE INTO withdrawn_memories
                SELECT id, user_id, agent_id, content, timestamp, recorded_at, ?, ?, ?, NULL FROM episodic_events
                WHERE id = ? AND user_id = ?""", (time.time(), by, reason, int(memory_id), user_id)).rowcount > 0

    def replaced(self, user_id, memory_id, new_id):
        with self._connect() as c:
            c.execute("UPDATE withdrawn_memories SET replaced_by = ? WHERE user_id = ? AND memory_id = ?",
                      (new_id, user_id, int(memory_id)))

    def relink(self, user_id, old_id, new_id):
        """What pointed at old_id now points at new_id (old_id was edited or removed without being kept)."""
        with self._connect() as c:
            c.execute("UPDATE withdrawn_memories SET replaced_by = ? WHERE user_id = ? AND replaced_by = ?",
                      (new_id, user_id, int(old_id)))

    def chain(self, user_id, memory_id):
        """Ids of the withdrawn versions behind a memory, nearest first."""
        with self._connect() as c:
            out, todo = [], [int(memory_id)]
            while todo:
                rows = [r[0] for r in c.execute("SELECT memory_id FROM withdrawn_memories WHERE user_id = ? AND replaced_by = ?",
                                                (user_id, todo.pop(0)))]
                new = [r for r in rows if r not in out]
                out += new
                todo += new
            return out

    def get(self, user_id, memory_id):
        rows = self._rows("user_id = ? AND memory_id = ?", (user_id, int(memory_id)), 1)
        return rows[0] if rows else None

    def remove(self, user_id, memory_ids):
        ids = [int(i) for i in memory_ids]
        if not ids:
            return 0
        with self._connect() as c:
            return sum(c.execute("DELETE FROM withdrawn_memories WHERE user_id = ? AND memory_id = ?", (user_id, i)).rowcount
                       for i in ids)

    def history(self, user_id, memory_id=None, limit=100):
        """Withdrawn statements, latest withdrawal first; memory_id: only the versions behind that memory."""
        if memory_id is None:
            return self._rows("user_id = ?", (user_id,), limit)
        rows = [self.get(user_id, i) for i in self.chain(user_id, memory_id)]
        return sorted((r for r in rows if r), key=lambda r: -r["withdrawn_at"])[:int(limit)]

    def known(self, user_id, at, limit=1000):
        """
        What was on record at `at` (Unix seconds): {"at", "memories": [...], "unknown_recorded_time": n}, latest
        recorded first. A statement withdrawn later is included with withdrawn_at and replaced_by. n counts live
        memories stored before recorded_at existed, which cannot be placed in time.
        """
        with self._connect() as c:
            rows = c.execute("""
                SELECT id, agent_id, content, timestamp, recorded_at, NULL, NULL, NULL FROM episodic_events
                    WHERE user_id = ?1 AND recorded_at <= ?2
                UNION ALL
                SELECT memory_id, agent_id, content, said_at, recorded_at, withdrawn_at, reason, replaced_by
                    FROM withdrawn_memories WHERE user_id = ?1 AND recorded_at <= ?2 AND withdrawn_at > ?2
                ORDER BY recorded_at DESC LIMIT ?3""", (user_id, float(at), int(limit))).fetchall()
            unknown = c.execute("SELECT COUNT(*) FROM episodic_events WHERE user_id = ? AND recorded_at IS NULL",
                                (user_id,)).fetchone()[0]
        keys = ("memory_id", "agent_id", "content", "said_at", "recorded_at", "withdrawn_at", "reason", "replaced_by")
        return {"at": float(at), "memories": [dict(zip(keys, r)) for r in rows], "unknown_recorded_time": unknown}

    def recorded_at(self, memory_ids):
        ids = [int(i) for i in memory_ids]
        if not ids:
            return {}
        with self._connect() as c:
            return dict(c.execute(f"SELECT id, recorded_at FROM episodic_events WHERE id IN ({','.join('?' * len(ids))})", ids))

    def clear_user(self, user_id):
        with self._connect() as c:
            c.execute("DELETE FROM withdrawn_memories WHERE user_id = ?", (user_id,))

    def clear_all(self):
        with self._connect() as c:
            c.execute("DELETE FROM withdrawn_memories")

    _COLS = ("memory_id", "agent_id", "content", "said_at", "recorded_at", "withdrawn_at", "withdrawn_by", "reason",
             "replaced_by")

    def _rows(self, where, args, limit):
        with self._connect() as c:
            rows = c.execute(f"SELECT {', '.join(self._COLS)} FROM withdrawn_memories WHERE {where} "
                             "ORDER BY withdrawn_at DESC, memory_id DESC LIMIT ?", (*args, int(limit))).fetchall()
        return [dict(zip(self._COLS, r)) for r in rows]


class _Closing:
    """A connection that commits (or rolls back) and closes at the end of the block."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.conn = sqlite3.connect(self.path, timeout=30)
        return self.conn

    def __exit__(self, kind, *_):
        try:
            self.conn.rollback() if kind else self.conn.commit()
        finally:
            self.conn.close()

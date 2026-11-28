"""Veritabanı erişimi. SQL yalnız bu dosyada yazılır."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db.models import SCHEMA

RUN_FIELDS = {
    "finished_at", "produced", "rejected", "llm_calls", "input_tokens",
    "output_tokens", "cost_usd", "est_cost_usd", "status", "error",
}


def iso(dt: datetime) -> str:
    """Tüm zaman damgaları aynı biçimde (UTC, saniye) saklanır; böylece metin karşılaştırması doğru çalışır."""
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def now_iso() -> str:
    return iso(datetime.now(timezone.utc))


class Repo:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    # --- koşular ----------------------------------------------------------
    def start_run(self, *, mode: str, agent: str, model: str | None,
                  params: dict[str, Any], requested: int) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO agent_runs (started_at, mode, agent, model, params_json, requested) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (now_iso(), mode, agent, model, json.dumps(params, ensure_ascii=False), requested),
            )
        return int(cur.lastrowid)

    def update_run(self, run_id: int, **fields: Any) -> None:
        bad = set(fields) - RUN_FIELDS
        if bad:
            raise ValueError(f"bilinmeyen alan(lar): {sorted(bad)}")
        if not fields:
            return
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self.conn:
            self.conn.execute(f"UPDATE agent_runs SET {sets} WHERE id = ?", [*fields.values(), run_id])

    def finish_run(self, run_id: int, status: str, error: str | None = None) -> None:
        self.update_run(run_id, finished_at=now_iso(), status=status, error=error)

    def get_run(self, run_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM agent_runs WHERE id = ?", (run_id,)).fetchone()

    def spent_since(self, since_iso: str) -> float:
        """Bu andan beri gerçek (kuru olmayan) koşuların toplam harcaması."""
        row = self.conn.execute(
            "SELECT COALESCE(SUM(cost_usd), 0) FROM agent_runs WHERE mode = 'gercek' AND started_at >= ?",
            (since_iso,),
        ).fetchone()
        return float(row[0])

    # --- model çağrıları ---------------------------------------------------
    def add_llm_call(self, *, run_id: int, draft_index: int, attempt: int, fmt: str | None,
                     input_tokens: int, output_tokens: int, cost_usd: float,
                     stop_reason: str | None, ok: bool, error: str | None = None,
                     raw: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO llm_calls (run_id, draft_index, attempt, created_at, format, input_tokens, "
                "output_tokens, cost_usd, stop_reason, ok, error, raw) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, draft_index, attempt, now_iso(), fmt, input_tokens, output_tokens, cost_usd,
                 stop_reason, int(ok), error, None if ok else raw),
            )
        return int(cur.lastrowid)

    def list_llm_calls(self, run_id: int | None = None, only_failed: bool = False,
                       limit: int = 50) -> list[sqlite3.Row]:
        where, args = [], []
        if run_id is not None:
            where.append("run_id = ?")
            args.append(run_id)
        if only_failed:
            where.append("ok = 0")
        sql = "SELECT * FROM llm_calls"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY id DESC LIMIT ?"
        return self.conn.execute(sql, [*args, limit]).fetchall()

    def last_run_id(self) -> int | None:
        row = self.conn.execute("SELECT MAX(id) FROM agent_runs").fetchone()
        return row[0]

    # --- gönderiler -------------------------------------------------------
    def add_post(self, *, run_id: int, status: str, pillar: str | None, fmt: str | None,
                 hook: str | None, payload_json: str, reject_reason: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO posts (run_id, created_at, status, pillar, format, hook, payload_json, reject_reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, now_iso(), status, pillar, fmt, hook, payload_json, reject_reason),
            )
        return int(cur.lastrowid)

    def recent_hooks(self, since_iso: str, limit: int = 20) -> list[str]:
        rows = self.conn.execute(
            "SELECT hook FROM posts WHERE hook IS NOT NULL AND status != 'reddedildi' "
            "AND created_at >= ? ORDER BY id DESC LIMIT ?",
            (since_iso, limit),
        ).fetchall()
        return [r["hook"] for r in rows]

    def list_posts(self, limit: int = 10, status: str | None = None) -> list[sqlite3.Row]:
        if status:
            return self.conn.execute(
                "SELECT * FROM posts WHERE status = ? ORDER BY id DESC LIMIT ?", (status, limit)
            ).fetchall()
        return self.conn.execute("SELECT * FROM posts ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

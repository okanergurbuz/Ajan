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
POST_FIELDS = {"status", "payload_json"}
SCHEDULE_FIELDS = {"finished_at", "status", "drafts", "cost_usd", "backup", "note"}
NEWS_FIELDS = {
    "status", "drop_reason", "pillar", "score", "suspicious", "class_reason",
    "research_json", "post_id",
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
                 hook: str | None, payload_json: str, reject_reason: str | None = None,
                 note: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO posts (run_id, created_at, status, pillar, format, hook, payload_json, "
                "reject_reason, note) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, now_iso(), status, pillar, fmt, hook, payload_json, reject_reason, note),
            )
        return int(cur.lastrowid)

    def search_posts(self, query: str, since_iso: str, limit: int = 5) -> list[sqlite3.Row]:
        like = f"%{query}%"
        return self.conn.execute(
            "SELECT id, hook, created_at FROM posts WHERE status != 'reddedildi' AND created_at >= ? "
            "AND (hook LIKE ? OR payload_json LIKE ?) ORDER BY id DESC LIMIT ?",
            (since_iso, like, like, limit),
        ).fetchall()

    # --- haberler (v1) ------------------------------------------------------
    def news_exists(self, url: str) -> bool:
        return self.conn.execute("SELECT 1 FROM news WHERE url = ?", (url,)).fetchone() is not None

    def recent_news_titles(self, since_iso: str) -> list[tuple[int, str]]:
        rows = self.conn.execute(
            "SELECT id, title FROM news WHERE fetched_at >= ? ORDER BY id", (since_iso,)
        ).fetchall()
        return [(r["id"], r["title"]) for r in rows]

    def add_news(self, *, url: str, source: str, source_type: str, lang: str | None, title: str,
                 summary: str | None, published_at: str | None, status: str = "yeni",
                 drop_reason: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO news (url, source, source_type, lang, title, summary, published_at, "
                "fetched_at, status, drop_reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (url, source, source_type, lang, title, summary, published_at, now_iso(), status, drop_reason),
            )
        return int(cur.lastrowid)

    def update_news(self, news_id: int, **fields: Any) -> None:
        bad = set(fields) - NEWS_FIELDS
        if bad:
            raise ValueError(f"bilinmeyen alan(lar): {sorted(bad)}")
        if not fields:
            return
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self.conn:
            self.conn.execute(f"UPDATE news SET {sets} WHERE id = ?", [*fields.values(), news_id])

    def get_news(self, news_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM news WHERE id = ?", (news_id,)).fetchone()

    def news_by_status(self, status: str, limit: int = 100, since_iso: str | None = None,
                       by_score: bool = False) -> list[sqlite3.Row]:
        sql, args = "SELECT * FROM news WHERE status = ?", [status]
        if since_iso:
            sql += " AND published_at >= ?"
            args.append(since_iso)
        sql += (" ORDER BY score DESC, published_at DESC" if by_score else " ORDER BY published_at DESC")
        sql += " LIMIT ?"
        return self.conn.execute(sql, [*args, limit]).fetchall()

    def list_news(self, limit: int = 30, status: str | None = None) -> list[sqlite3.Row]:
        if status:
            return self.conn.execute(
                "SELECT * FROM news WHERE status = ? ORDER BY id DESC LIMIT ?", (status, limit)).fetchall()
        return self.conn.execute("SELECT * FROM news ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    # --- sayfalar ve ajan adımları -----------------------------------------
    def save_page(self, url: str, news_id: int | None, text: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO pages (url, news_id, fetched_at, text) VALUES (?, ?, ?, ?)",
                (url, news_id, now_iso(), text),
            )

    def get_page(self, url: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM pages WHERE url = ?", (url,)).fetchone()

    def add_agent_step(self, *, run_id: int, news_id: int | None, step: int, kind: str,
                       ok: bool, tool: str | None = None, tool_input: str | None = None,
                       result_excerpt: str | None = None, input_tokens: int = 0,
                       output_tokens: int = 0, cost_usd: float = 0.0,
                       stop_reason: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO agent_steps (run_id, news_id, step, created_at, kind, tool, tool_input, ok, "
                "result_excerpt, input_tokens, output_tokens, cost_usd, stop_reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, news_id, step, now_iso(), kind, tool, tool_input, int(ok), result_excerpt,
                 input_tokens, output_tokens, cost_usd, stop_reason),
            )
        return int(cur.lastrowid)

    def list_pages(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM pages ORDER BY fetched_at").fetchall()

    def pages_for_news(self, news_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM pages WHERE news_id = ? ORDER BY fetched_at", (news_id,)).fetchall()

    def get_post(self, post_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()

    def news_for_post(self, post_id: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM news WHERE post_id = ?", (post_id,)).fetchone()

    # --- bekçi denetimleri ---------------------------------------------------
    def add_audit(self, *, run_id: int | None, news_id: int | None, post_id: int | None, round: int,
                  model: str | None, same_family: bool, layer: int, verdict: str,
                  findings_json: str | None, cost_usd: float) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO audits (run_id, news_id, post_id, round, created_at, model, same_family, "
                "layer, verdict, findings_json, cost_usd) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, news_id, post_id, round, now_iso(), model, int(same_family), layer, verdict,
                 findings_json, cost_usd),
            )
        return int(cur.lastrowid)

    def link_audits(self, audit_ids: list[int], post_id: int) -> None:
        if not audit_ids:
            return
        with self.conn:
            self.conn.executemany("UPDATE audits SET post_id = ? WHERE id = ?",
                                  [(post_id, a) for a in audit_ids])

    def audits_for_post(self, post_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM audits WHERE post_id = ? ORDER BY id", (post_id,)).fetchall()

    # --- insan kararları (hub) ------------------------------------------------
    def update_post(self, post_id: int, **fields: Any) -> None:
        bad = set(fields) - POST_FIELDS
        if bad:
            raise ValueError(f"bilinmeyen alan(lar): {sorted(bad)}")
        sets = ", ".join(f"{k} = ?" for k in fields)
        with self.conn:
            self.conn.execute(f"UPDATE posts SET {sets} WHERE id = ?", [*fields.values(), post_id])

    def add_review(self, *, post_id: int, action: str, reason: str | None = None, note: str | None = None,
                   before_json: str | None = None, after_json: str | None = None,
                   edit_ratio: float | None = None, link: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO reviews (post_id, created_at, action, reason, note, before_json, after_json, "
                "edit_ratio, link) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (post_id, now_iso(), action, reason, note, before_json, after_json, edit_ratio, link),
            )
        return int(cur.lastrowid)

    def reviews_for_post(self, post_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM reviews WHERE post_id = ? ORDER BY id", (post_id,)).fetchall()

    def review_counts(self) -> dict[str, int]:
        """İnsanın son kararına göre taslak sayıları (her taslağın en son onay/ret/paylaşım kaydı)."""
        rows = self.conn.execute(
            "SELECT action, COUNT(*) FROM reviews r WHERE action != 'duzenleme' AND id = ("
            "  SELECT MAX(id) FROM reviews WHERE post_id = r.post_id AND action != 'duzenleme') "
            "GROUP BY action").fetchall()
        return {r[0]: r[1] for r in rows}

    def reject_reasons(self) -> list[tuple[str, int]]:
        rows = self.conn.execute(
            "SELECT reason, COUNT(*) FROM reviews WHERE action = 'ret' GROUP BY reason ORDER BY 2 DESC").fetchall()
        return [(r[0], r[1]) for r in rows]

    def approval_edit_ratios(self) -> list[float]:
        rows = self.conn.execute(
            "SELECT edit_ratio FROM reviews WHERE action = 'onay' AND edit_ratio IS NOT NULL").fetchall()
        return [r[0] for r in rows]

    # --- maliyet ve koşu özetleri ------------------------------------------
    def cost_by_agent(self, since_iso: str) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT agent, COUNT(*) AS kosu, SUM(llm_calls) AS cagri, SUM(cost_usd) AS maliyet "
            "FROM agent_runs WHERE mode = 'gercek' AND started_at >= ? GROUP BY agent ORDER BY maliyet DESC",
            (since_iso,)).fetchall()

    def list_runs(self, limit: int = 20) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM agent_runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    def audit_verdicts(self, first_round_only: bool = False) -> dict[str, int]:
        sql = "SELECT verdict, COUNT(*) FROM audits WHERE round " + ("= 1" if first_round_only else ">= 1")
        return {r[0]: r[1] for r in self.conn.execute(sql + " GROUP BY verdict").fetchall()}

    def list_agent_steps(self, run_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM agent_steps WHERE run_id = ? ORDER BY id", (run_id,)).fetchall()

    def recent_hooks(self, since_iso: str, limit: int = 20) -> list[str]:
        rows = self.conn.execute(
            "SELECT hook FROM posts WHERE hook IS NOT NULL AND status != 'reddedildi' "
            "AND created_at >= ? ORDER BY id DESC LIMIT ?",
            (since_iso, limit),
        ).fetchall()
        return [r["hook"] for r in rows]

    # --- zamanlanmış koşular ---------------------------------------------------
    def start_schedule_run(self) -> int:
        with self.conn:
            cur = self.conn.execute("INSERT INTO schedule_runs (started_at) VALUES (?)", (now_iso(),))
        return int(cur.lastrowid)

    def update_schedule_run(self, sid: int, **fields: Any) -> None:
        bad = set(fields) - SCHEDULE_FIELDS
        if bad:
            raise ValueError(f"bilinmeyen alan(lar): {sorted(bad)}")
        if fields:
            sets = ", ".join(f"{k} = ?" for k in fields)
            with self.conn:
                self.conn.execute(f"UPDATE schedule_runs SET {sets} WHERE id = ?", [*fields.values(), sid])

    def get_schedule_run(self, sid: int) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM schedule_runs WHERE id = ?", (sid,)).fetchone()

    def last_schedule_run(self) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM schedule_runs ORDER BY id DESC LIMIT 1").fetchone()

    def last_run_started(self, *, agent: str, mode: str) -> str | None:
        row = self.conn.execute("SELECT MAX(started_at) FROM agent_runs WHERE agent = ? AND mode = ?",
                                (agent, mode)).fetchone()
        return row[0]

    def totals_since(self, since_iso: str, mode: str) -> tuple[float, int]:
        """(maliyet, insana giden taslak) — bu andan beri başlayan koşular; kuru modda tahmini maliyet."""
        alan = "cost_usd" if mode == "gercek" else "est_cost_usd"
        maliyet = self.conn.execute(f"SELECT COALESCE(SUM({alan}), 0) FROM agent_runs "
                                    "WHERE mode = ? AND started_at >= ?", (mode, since_iso)).fetchone()[0]
        taslak = self.conn.execute("SELECT COUNT(*) FROM posts WHERE status = 'taslak' AND created_at >= ?",
                                   (since_iso,)).fetchone()[0]
        return float(maliyet), int(taslak)

    # --- arşiv ve gönderi istatistikleri ------------------------------------
    def add_post_stat(self, *, post_id: int, measured_on: str, likes: int | None, saves: int | None,
                      reach: int | None, note: str | None = None) -> int:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO post_stats (post_id, created_at, measured_on, likes, saves, reach, note) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)", (post_id, now_iso(), measured_on, likes, saves, reach, note))
        return int(cur.lastrowid)

    def stats_for_post(self, post_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM post_stats WHERE post_id = ? ORDER BY measured_on, id", (post_id,)).fetchall()

    def archive_rows(self, statuses: tuple[str, ...]) -> list[sqlite3.Row]:
        """Onaylanan/paylaşılan gönderiler; onay ve paylaşım zamanı, link, en son istatistik ve kaynak haberle."""
        if not statuses:
            return []
        yer = ", ".join("?" for _ in statuses)
        son_review = ("(SELECT {alan} FROM reviews WHERE post_id = p.id AND action = '{islem}' "
                      "ORDER BY id DESC LIMIT 1)")
        return self.conn.execute(
            f"SELECT p.id, p.status, p.pillar, p.format, p.hook, p.created_at, p.payload_json, "
            f"{son_review.format(alan='created_at', islem='onay')} AS approved_at, "
            f"{son_review.format(alan='created_at', islem='paylasildi')} AS shared_at, "
            f"{son_review.format(alan='link', islem='paylasildi')} AS link, "
            f"s.measured_on, s.likes, s.saves, s.reach, n.source AS news_source, n.url AS news_url "
            f"FROM posts p "
            f"LEFT JOIN post_stats s ON s.id = (SELECT id FROM post_stats WHERE post_id = p.id "
            f"                                  ORDER BY measured_on DESC, id DESC LIMIT 1) "
            f"LEFT JOIN news n ON n.id = (SELECT id FROM news WHERE post_id = p.id ORDER BY id LIMIT 1) "
            f"WHERE p.status IN ({yer}) "
            f"ORDER BY COALESCE(shared_at, approved_at, p.created_at) DESC, p.id DESC",
            statuses).fetchall()

    def list_posts(self, limit: int = 10, status: str | None = None,
                   include_set_aside: bool = False) -> list[sqlite3.Row]:
        """Ayrılan (eski deneme) taslaklar varsayılan olarak listede yok; bkz. list_set_aside."""
        kosul, deger = [], []
        if status:
            kosul.append("status = ?")
            deger.append(status)
        if not include_set_aside:
            kosul.append("id NOT IN (SELECT post_id FROM set_aside_posts)")
        where = f"WHERE {' AND '.join(kosul)} " if kosul else ""
        return self.conn.execute(f"SELECT * FROM posts {where}ORDER BY id DESC LIMIT ?", (*deger, limit)).fetchall()

    # --- slayt tasarımları ---------------------------------------------------
    def save_design(self, name: str, design_json: str) -> None:
        """Adlı tasarımı kaydeder; aynı ad varsa günceller."""
        with self.conn:
            self.conn.execute(
                "INSERT INTO slide_designs (name, created_at, updated_at, design_json) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(name) DO UPDATE SET design_json = excluded.design_json, updated_at = excluded.updated_at",
                (name, now_iso(), now_iso(), design_json))

    def list_designs(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM slide_designs ORDER BY updated_at DESC, id DESC").fetchall()

    def get_design(self, name: str) -> sqlite3.Row | None:
        return self.conn.execute("SELECT * FROM slide_designs WHERE name = ?", (name,)).fetchone()

    def add_post_design(self, post_id: int, design_json: str) -> None:
        with self.conn:
            self.conn.execute("INSERT INTO post_designs (post_id, created_at, design_json) VALUES (?, ?, ?)",
                              (post_id, now_iso(), design_json))

    def designs_for_post(self, post_id: int) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM post_designs WHERE post_id = ? ORDER BY id",
                                 (post_id,)).fetchall()

    def last_used_design(self) -> str | None:
        """Son indirilen slaytların tasarımı; yoksa son kaydedilen tasarım."""
        row = self.conn.execute("SELECT design_json FROM post_designs ORDER BY id DESC LIMIT 1").fetchone()
        if row is None:
            row = self.conn.execute("SELECT design_json FROM slide_designs "
                                    "ORDER BY updated_at DESC, id DESC LIMIT 1").fetchone()
        return row[0] if row else None

    # --- ayrılan (eski deneme) taslaklar ------------------------------------
    def set_aside(self, post_ids: list[int], reason: str | None) -> list[int]:
        """Yalnız 'taslak' durumundakileri ayırır; zaten ayrılmış olan değişmez. Dönüş: bu çağrıda ayrılanlar."""
        yeni = []
        with self.conn:
            for pid in post_ids:
                row = self.conn.execute("SELECT status FROM posts WHERE id = ?", (pid,)).fetchone()
                if row is None or row["status"] != "taslak":
                    continue
                cur = self.conn.execute("INSERT OR IGNORE INTO set_aside_posts (post_id, created_at, reason) "
                                        "VALUES (?, ?, ?)", (pid, now_iso(), reason))
                if cur.rowcount:
                    yeni.append(pid)
        return yeni

    def restore_set_aside(self, post_ids: list[int] | None = None) -> int:
        """Ayırmayı geri alır (taslak İncelenecek'e döner). post_ids None ise hepsi. Dönüş: geri alınan sayı."""
        with self.conn:
            if post_ids is None:
                return self.conn.execute("DELETE FROM set_aside_posts").rowcount
            return sum(self.conn.execute("DELETE FROM set_aside_posts WHERE post_id = ?", (pid,)).rowcount
                       for pid in post_ids)

    def list_set_aside(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT p.*, s.created_at AS set_aside_at, s.reason AS set_aside_reason "
            "FROM posts p JOIN set_aside_posts s ON s.post_id = p.id ORDER BY p.id DESC").fetchall()

    def count_set_aside(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM set_aside_posts").fetchone()[0]

    def drafts_created_before(self, before_iso: str) -> list[sqlite3.Row]:
        """Bu andan önce üretilmiş, henüz karar verilmemiş ve ayrılmamış taslaklar."""
        return self.conn.execute(
            "SELECT * FROM posts WHERE status = 'taslak' AND created_at < ? "
            "AND id NOT IN (SELECT post_id FROM set_aside_posts) ORDER BY id", (before_iso,)).fetchall()

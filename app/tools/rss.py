"""Basamak 0: RSS'ten haber toplama ve tekrar eleme. Model kullanmaz (0 token).

Haber başlığı ve özeti dış metindir: burada yalnız temizlenir ve saklanır,
hiçbir zaman talimat olarak yorumlanmaz.
"""
from __future__ import annotations

import html
import re
import tomllib
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import feedparser

from app.db.repo import Repo, iso

USER_AGENT = "Mozilla/5.0 (compatible; content-hub/0.1; +rss-okuyucu)"
SUMMARY_MAX = 600
TITLE_MAX = 300


@dataclass(frozen=True)
class Kaynak:
    ad: str
    url: str
    dil: str
    tur: str  # 'haber' | 'resmi'


def load_sources(path: Path | str) -> list[Kaynak]:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    kaynaklar = []
    for k in data.get("kaynak", []):
        tur = k.get("tur", "haber")
        if tur not in ("haber", "resmi"):
            raise ValueError(f"{k.get('ad')}: tur 'haber' ya da 'resmi' olmalı, '{tur}' geldi")
        if k.get("aktif", True):
            kaynaklar.append(Kaynak(k["ad"], k["url"], k.get("dil", "en"), tur))
    return kaynaklar


def http_get(url: str, timeout: float = 15, max_bytes: int = 3_000_000) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(max_bytes)


_TRACKING = re.compile(r"^(utm_.*|fbclid|gclid|mc_.*|ref|ref_src)$", re.IGNORECASE)


def normalize_url(url: str) -> str:
    """İzleme parametrelerini, #parçayı ve sondaki '/'yi atar; aynı haber tek adres olsun."""
    p = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
                       if not _TRACKING.match(k)])
    path = p.path.rstrip("/") or "/"
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), path, query, ""))


_TAG = re.compile(r"<[^>]+>")


def clean_text(s: str | None, limit: int) -> str:
    text = html.unescape(_TAG.sub(" ", s or ""))
    return " ".join(text.split())[:limit]


def normalize_title(title: str) -> str:
    t = re.sub(r"[^\w\s]", " ", title.casefold())
    return " ".join(t.split())


def is_similar(a: str, b: str, threshold: float) -> bool:
    return SequenceMatcher(None, a, b).ratio() >= threshold


def parse_feed(raw: bytes) -> list[dict]:
    feed = feedparser.parse(raw)
    items = []
    for e in feed.entries:
        link, title = e.get("link"), e.get("title")
        if not link or not title:
            continue
        t = e.get("published_parsed") or e.get("updated_parsed")
        items.append({
            "url": normalize_url(link),
            "title": clean_text(title, TITLE_MAX),
            "summary": clean_text(e.get("summary", ""), SUMMARY_MAX),
            "published": datetime(*t[:6], tzinfo=timezone.utc) if t else None,
        })
    return items


@dataclass
class ToplamaRaporu:
    kaynak: int = 0
    okunan: int = 0
    yeni: int = 0
    eski_ya_da_tarihsiz: int = 0
    ayni_adres: int = 0
    benzer_baslik: int = 0
    hatali_kaynaklar: list[str] = field(default_factory=list)


def collect(*, repo: Repo, sources: list[Kaynak], fetch: Callable[[str], bytes] = http_get,
            max_age_days: int, dedupe_days: int, similarity: float,
            now: datetime | None = None, log: Callable[[str], None] = print) -> ToplamaRaporu:
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=max_age_days)
    titles = [(nid, normalize_title(t))
              for nid, t in repo.recent_news_titles(iso(now - timedelta(days=dedupe_days)))]
    rep = ToplamaRaporu(kaynak=len(sources))

    for k in sources:
        try:
            items = parse_feed(fetch(k.url))
        except Exception as e:  # bir kaynağın bozulması koşuyu durdurmaz
            rep.hatali_kaynaklar.append(f"{k.ad}: {type(e).__name__}")
            log(f"   ⚠ {k.ad} okunamadı: {type(e).__name__}: {str(e)[:80]}")
            continue
        for it in items:
            rep.okunan += 1
            if it["published"] is None or it["published"] < cutoff:
                rep.eski_ya_da_tarihsiz += 1
                continue
            if repo.news_exists(it["url"]):
                rep.ayni_adres += 1
                continue
            nt = normalize_title(it["title"])
            benzer = next((nid for nid, t in titles if is_similar(nt, t, similarity)), None)
            nid = repo.add_news(
                url=it["url"], source=k.ad, source_type=k.tur, lang=k.dil, title=it["title"],
                summary=it["summary"], published_at=iso(it["published"]),
                status="elendi" if benzer else "yeni",
                drop_reason=f"benzer başlık: haber #{benzer}" if benzer else None,
            )
            titles.append((nid, nt))
            if benzer:
                rep.benzer_baslik += 1
            else:
                rep.yeni += 1
    return rep

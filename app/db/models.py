"""SQLite şeması (v0). metrics ve style_rules tabloları v1'de eklenecek."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at    TEXT    NOT NULL,             -- UTC ISO-8601
    finished_at   TEXT,
    mode          TEXT    NOT NULL CHECK (mode IN ('kuru', 'gercek')),
    agent         TEXT    NOT NULL,
    model         TEXT,
    params_json   TEXT,
    requested     INTEGER NOT NULL DEFAULT 0,
    produced      INTEGER NOT NULL DEFAULT 0,
    rejected      INTEGER NOT NULL DEFAULT 0,
    llm_calls     INTEGER NOT NULL DEFAULT 0,
    input_tokens  INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cost_usd      REAL    NOT NULL DEFAULT 0,   -- gerçek harcama
    est_cost_usd  REAL    NOT NULL DEFAULT 0,   -- kuru moddaki tahmin
    status        TEXT    NOT NULL DEFAULT 'calisiyor'
                  CHECK (status IN ('calisiyor', 'tamam', 'kismi', 'tavan', 'hata')),
    error         TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER REFERENCES agent_runs(id),
    created_at    TEXT    NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'taslak'
                  CHECK (status IN ('taslak', 'onaylandi', 'reddedildi', 'paylasildi')),
    pillar        TEXT,
    format        TEXT,
    hook          TEXT,
    payload_json  TEXT    NOT NULL,
    reject_reason TEXT,
    note          TEXT
);

-- Her model çağrısı (düzeltme turları dahil). Neden çağrı boşa gitti, buradan görülür.
CREATE TABLE IF NOT EXISTS llm_calls (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER NOT NULL REFERENCES agent_runs(id),
    draft_index   INTEGER NOT NULL,             -- koşudaki kaçıncı taslak (1'den)
    attempt       INTEGER NOT NULL,             -- 1 = ilk deneme, 2 = düzeltme turu
    created_at    TEXT    NOT NULL,
    format        TEXT,
    input_tokens  INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cost_usd      REAL    NOT NULL DEFAULT 0,
    stop_reason   TEXT,
    ok            INTEGER NOT NULL CHECK (ok IN (0, 1)),
    error         TEXT,                         -- şema/kural hatası (ok = 0 ise)
    raw           TEXT                          -- ham yanıt, yalnız ok = 0 ise saklanır
);

-- v1: RSS'ten toplanan haberler ve pipeline'daki durumları
CREATE TABLE IF NOT EXISTS news (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    url           TEXT    NOT NULL UNIQUE,      -- normalize edilmiş
    source        TEXT    NOT NULL,
    source_type   TEXT    NOT NULL CHECK (source_type IN ('haber', 'resmi')),
    lang          TEXT,
    title         TEXT    NOT NULL,
    summary       TEXT,
    published_at  TEXT,
    fetched_at    TEXT    NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'yeni'
                  CHECK (status IN ('yeni', 'elendi', 'siniflandi', 'secildi',
                                    'arastirildi', 'yazildi', 'reddedildi')),
    drop_reason   TEXT,
    pillar        TEXT,
    score         REAL,
    suspicious    INTEGER,
    class_reason  TEXT,
    research_json TEXT,
    post_id       INTEGER REFERENCES posts(id)
);

-- Araştırma ajanının okuduğu sayfaların metni (alıntı kontrolü buradan yapılır)
CREATE TABLE IF NOT EXISTS pages (
    url        TEXT PRIMARY KEY,
    news_id    INTEGER REFERENCES news(id),
    fetched_at TEXT NOT NULL,
    text       TEXT NOT NULL
);

-- Ajan döngüsünün her adımı: model çağrıları ve araç çağrıları
CREATE TABLE IF NOT EXISTS agent_steps (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id         INTEGER NOT NULL REFERENCES agent_runs(id),
    news_id        INTEGER REFERENCES news(id),
    step           INTEGER NOT NULL,
    created_at     TEXT    NOT NULL,
    kind           TEXT    NOT NULL CHECK (kind IN ('model', 'arac')),
    tool           TEXT,
    tool_input     TEXT,
    ok             INTEGER NOT NULL CHECK (ok IN (0, 1)),
    result_excerpt TEXT,
    input_tokens   INTEGER NOT NULL DEFAULT 0,
    output_tokens  INTEGER NOT NULL DEFAULT 0,
    cost_usd       REAL    NOT NULL DEFAULT 0,
    stop_reason    TEXT
);

-- v2a: bekçi denetimleri. Her tur ayrı satır; ölçüm (bekçi kaç hatayı yakaladı) buradan yapılır.
CREATE TABLE IF NOT EXISTS audits (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER REFERENCES agent_runs(id),
    news_id       INTEGER REFERENCES news(id),
    post_id       INTEGER REFERENCES posts(id),
    round         INTEGER NOT NULL,            -- 1 = ilk taslak, 2+ = düzeltme turu, 0 = sonradan denetim
    created_at    TEXT    NOT NULL,
    model         TEXT,
    same_family   INTEGER,                     -- 1: üreten ve denetleyen aynı model ailesinden
    layer         INTEGER NOT NULL,            -- kararın verildiği katman: 1 betik, 2 model
    verdict       TEXT    NOT NULL CHECK (verdict IN ('kabul', 'red', 'atlandi')),
    findings_json TEXT,
    cost_usd      REAL    NOT NULL DEFAULT 0
);

-- İnsanın kararları (hub). Onay oranı, düzenleme miktarı ve ret nedenleri buradan ölçülür.
CREATE TABLE IF NOT EXISTS reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL REFERENCES posts(id),
    created_at  TEXT    NOT NULL,
    action      TEXT    NOT NULL CHECK (action IN ('onay', 'ret', 'duzenleme', 'paylasildi')),
    reason      TEXT,                          -- ret kategorisi
    note        TEXT,
    before_json TEXT,                          -- düzenleme öncesi
    after_json  TEXT,                          -- düzenleme sonrası
    edit_ratio  REAL,                          -- 0 = değişmedi, 1 = tamamen değişti
    link        TEXT                           -- paylaşılan gönderinin adresi (insan girer)
);

-- Paylaşılan gönderinin istatistikleri: insan Instagram'da bakar, hub'dan elle girer.
-- Bir gönderiye birden çok ölçüm girilebilir (ör. 1. ve 7. gün); arşiv en sonuncusunu gösterir.
CREATE TABLE IF NOT EXISTS post_stats (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL REFERENCES posts(id),
    created_at  TEXT    NOT NULL,              -- kaydın girildiği an (UTC)
    measured_on TEXT    NOT NULL,              -- ölçüm günü, yerel (YYYY-MM-DD)
    likes       INTEGER CHECK (likes IS NULL OR likes >= 0),
    saves       INTEGER CHECK (saves IS NULL OR saves >= 0),
    reach       INTEGER CHECK (reach IS NULL OR reach >= 0),
    note        TEXT
);

-- Slayt tasarımları (app/slayt.py): insanın adlandırıp sakladığı denemeler ve gönderide kullanılan tasarım.
-- post_designs: slaytlar indirildiğinde o anki tasarım; ileride istatistikle karşılaştırmak için.
CREATE TABLE IF NOT EXISTS slide_designs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL UNIQUE,
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL,
    design_json TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS post_designs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id     INTEGER NOT NULL REFERENCES posts(id),
    created_at  TEXT    NOT NULL,
    design_json TEXT    NOT NULL
);

-- Ayrılan taslaklar: gerçek kullanımdan önceki denemeler. Taslak silinmez, durumu değişmez; yalnız
-- İncelenecek listesinden çıkar ve hub'ın "Eski denemeler" ekranında görünür. Satırı kaldırmak geri almaktır.
CREATE TABLE IF NOT EXISTS set_aside_posts (
    post_id     INTEGER PRIMARY KEY REFERENCES posts(id),
    created_at  TEXT    NOT NULL,              -- ayrıldığı an (UTC)
    reason      TEXT
);

-- Zamanlanmış koşular (Windows Görev Zamanlayıcı → python -m app.zamanla). Taslak ve maliyet yalnız özettir:
-- asıl harcama agent_runs'ta kayıtlı; bütçe hesabı bu tabloyu saymaz.
CREATE TABLE IF NOT EXISTS schedule_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT    NOT NULL,              -- UTC ISO-8601
    finished_at TEXT,
    status      TEXT    NOT NULL DEFAULT 'calisiyor'
                CHECK (status IN ('calisiyor', 'tamam', 'atlandi', 'tavan', 'hata')),
    drafts      INTEGER NOT NULL DEFAULT 0,    -- insana giden taslak
    cost_usd    REAL    NOT NULL DEFAULT 0,    -- gerçek modda harcama, kuru modda tahmin
    backup      TEXT,                          -- alınan yedeğin yolu; alınamadıysa NULL
    note        TEXT
);

CREATE INDEX IF NOT EXISTS idx_posts_created ON posts (created_at);
CREATE INDEX IF NOT EXISTS idx_reviews_post  ON reviews (post_id);
CREATE INDEX IF NOT EXISTS idx_stats_post    ON post_stats (post_id);
CREATE INDEX IF NOT EXISTS idx_audits_post   ON audits (post_id);
CREATE INDEX IF NOT EXISTS idx_news_status   ON news (status, published_at);
CREATE INDEX IF NOT EXISTS idx_steps_run     ON agent_steps (run_id);
CREATE INDEX IF NOT EXISTS idx_calls_run     ON llm_calls (run_id);
CREATE INDEX IF NOT EXISTS idx_runs_started  ON agent_runs (started_at);
"""

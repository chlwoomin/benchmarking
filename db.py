import sqlite3
import json
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).parent / 'data' / 'posts.db'


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)
    with _conn() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS posts (
                id           TEXT PRIMARY KEY,
                source       TEXT NOT NULL,
                title        TEXT NOT NULL,
                title_ko     TEXT,
                description  TEXT,
                description_ko TEXT,
                url          TEXT NOT NULL,
                votes        INTEGER DEFAULT 0,
                thumbnail_url TEXT,
                tags         TEXT,
                author       TEXT,
                created_at   TEXT,
                fetched_at   TEXT,
                translated   INTEGER DEFAULT 0
            )
        ''')


@contextmanager
def _conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def upsert_post(post: dict):
    tags = json.dumps(post.get('tags', []), ensure_ascii=False)
    with _conn() as conn:
        conn.execute('''
            INSERT INTO posts
                (id, source, title, title_ko, description, description_ko,
                 url, votes, thumbnail_url, tags, author, created_at, fetched_at, translated)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
                title         = excluded.title,
                title_ko      = COALESCE(excluded.title_ko, title_ko),
                description   = excluded.description,
                description_ko= COALESCE(excluded.description_ko, description_ko),
                votes         = excluded.votes,
                thumbnail_url = COALESCE(excluded.thumbnail_url, thumbnail_url),
                tags          = excluded.tags,
                fetched_at    = excluded.fetched_at,
                translated    = CASE WHEN excluded.translated = 1 THEN 1 ELSE translated END
        ''', (
            post['id'], post['source'], post['title'],
            post.get('title_ko'), post.get('description'), post.get('description_ko'),
            post['url'], post.get('votes', 0), post.get('thumbnail_url'),
            tags, post.get('author'), post.get('created_at'), post.get('fetched_at'),
            1 if post.get('translated') else 0,
        ))


def get_posts(source=None, limit=50, offset=0) -> list[dict]:
    with _conn() as conn:
        if source:
            rows = conn.execute(
                'SELECT * FROM posts WHERE source=? ORDER BY votes DESC, fetched_at DESC LIMIT ? OFFSET ?',
                (source, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                'SELECT * FROM posts ORDER BY votes DESC, fetched_at DESC LIMIT ? OFFSET ?',
                (limit, offset),
            ).fetchall()

    result = []
    for row in rows:
        d = dict(row)
        d['tags'] = json.loads(d['tags'] or '[]')
        d['translated'] = bool(d['translated'])
        result.append(d)
    return result


def get_untranslated(limit=50) -> list[dict]:
    with _conn() as conn:
        rows = conn.execute(
            'SELECT * FROM posts WHERE translated=0 ORDER BY fetched_at DESC LIMIT ?', (limit,)
        ).fetchall()
    result = []
    for row in rows:
        d = dict(row)
        d['tags'] = json.loads(d['tags'] or '[]')
        result.append(d)
    return result

"""Local knowledge store backed by SQLite FTS5 for fast full-text search.

Stores articles from Wikipedia, Britannica, and custom sources.
Provides a unified search interface used by the RAG system.
"""

import sqlite3
import threading
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass
from datetime import datetime


@dataclass
class KnowledgeArticle:
    """A single knowledge base article."""
    title: str
    content: str
    source: str  # "wikipedia", "britannica", "custom", "encyclopedia"
    category: str = ""
    url: str = ""


_DEFAULT_DB_PATH = Path.home() / ".writer_platform" / "knowledge.db"


#: Words too common to say what an article is about (X.2). A question's
#: own words ("how", "what", "did") are among them.
STOP_WORDS = frozenset("""
a about above after again against all am an and any are as at be because been
before being below between both but by can could did do does doing done down
during each either else ever few for from further get gets got had has have
having he her here hers him his how i if in into is it its itself just let
like made make many may me might more most much must my no nor not now of off
on once only or other our out over own per please same shall she should so
some such tell than that the their them then there these they this those
through to too under until up upon us use used very was we were what when
where whether which while who whom whose why will with within without would
yes yet you your
""".split())


def distinctive_words(query: str) -> List[str]:
    """The query's words worth searching for: letters and digits only
    (an apostrophe's tail, as in "keeper's", dropped), lower case, stop
    words and single letters out, each once, in order."""
    import re
    out: List[str] = []
    for w in re.findall(r"[^\W_]+", (query or "").lower()):
        if len(w) < 2 or w in STOP_WORDS or w in out:
            continue
        out.append(w)
    return out


class KnowledgeStore:
    """SQLite FTS5-backed knowledge store for external reference material.

    Uses per-thread connections to avoid SQLite's threading restrictions.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or _DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._ensure_schema()

    def _get_conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, 'conn', None)
        if conn is None:
            conn = sqlite3.connect(str(self.db_path))
            conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn = conn
        return conn

    def _ensure_schema(self):
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'custom',
                category TEXT DEFAULT '',
                url TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5(
                title, content, category,
                content='articles',
                content_rowid='id'
            );

            CREATE TRIGGER IF NOT EXISTS articles_ai AFTER INSERT ON articles BEGIN
                INSERT INTO articles_fts(rowid, title, content, category)
                VALUES (new.id, new.title, new.content, new.category);
            END;

            CREATE TRIGGER IF NOT EXISTS articles_ad AFTER DELETE ON articles BEGIN
                INSERT INTO articles_fts(articles_fts, rowid, title, content, category)
                VALUES ('delete', old.id, old.title, old.content, old.category);
            END;

            CREATE TABLE IF NOT EXISTS sources (
                name TEXT PRIMARY KEY,
                status TEXT DEFAULT 'not_installed',
                article_count INTEGER DEFAULT 0,
                installed_at TEXT,
                size_mb REAL DEFAULT 0
            );
        """)
        conn.commit()

    def add_articles_batch(self, articles: List[KnowledgeArticle], batch_size: int = 500):
        """Add articles in batches for performance."""
        conn = self._get_conn()
        rows = [
            (a.title, a.content, a.source, a.category, a.url)
            for a in articles
        ]
        for i in range(0, len(rows), batch_size):
            conn.executemany(
                "INSERT INTO articles (title, content, source, category, url) VALUES (?, ?, ?, ?, ?)",
                rows[i:i + batch_size]
            )
            conn.commit()

    def search(self, query: str, source: Optional[str] = None,
               max_results: int = 10) -> List[KnowledgeArticle]:
        """Search articles using FTS5 full-text search.

        X.2 (finding S2): the query is *any of* its distinctive words,
        each quoted (so a question mark, an apostrophe or a hyphen
        cannot break it), stop words dropped, best first by FTS5's own
        BM25. Before, every word had to be in the article, and any
        punctuation sent the search to the phrase fallback, so a question
        written as a sentence found nothing. The phrase fallback (the
        whole query matched as written) stays, last.
        """
        conn = self._get_conn()
        words = distinctive_words(query)
        if not words:
            return []
        match = " OR ".join(f'"{w}"' for w in words)
        where_source = " AND a.source = ?" if source else ""
        args = (match, source, max_results) if source else (match, max_results)
        rows: list = []
        try:
            rows = conn.execute(f"""
                SELECT a.title, a.content, a.source, a.category, a.url
                FROM articles_fts f
                JOIN articles a ON a.id = f.rowid
                WHERE articles_fts MATCH ?{where_source}
                ORDER BY bm25(articles_fts)
                LIMIT ?
            """, args).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if not rows:
            # The phrase fallback: the query as written, anywhere.
            phrase = " ".join(query.split())
            like = f"%{phrase}%"
            if source:
                rows = conn.execute("""
                    SELECT title, content, source, category, url
                    FROM articles
                    WHERE (title LIKE ? OR content LIKE ?) AND source = ?
                    ORDER BY title
                    LIMIT ?
                """, (like, like, source, max_results)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT title, content, source, category, url
                    FROM articles
                    WHERE title LIKE ? OR content LIKE ?
                    ORDER BY title
                    LIMIT ?
                """, (like, like, max_results)).fetchall()

        return [
            KnowledgeArticle(
                title=r[0], content=r[1], source=r[2],
                category=r[3], url=r[4]
            )
            for r in rows
        ]

    def get_source_status(self) -> Dict[str, dict]:
        """Get status of all knowledge sources."""
        conn = self._get_conn()
        rows = conn.execute("SELECT name, status, article_count, installed_at, size_mb FROM sources").fetchall()
        result = {}
        for r in rows:
            result[r[0]] = {
                "status": r[1], "article_count": r[2],
                "installed_at": r[3], "size_mb": r[4]
            }
        return result

    def set_source_status(self, name: str, status: str,
                          article_count: int = 0, size_mb: float = 0):
        """Update source status."""
        conn = self._get_conn()
        conn.execute("""
            INSERT OR REPLACE INTO sources (name, status, article_count, installed_at, size_mb)
            VALUES (?, ?, ?, ?, ?)
        """, (name, status, article_count,
              datetime.now().isoformat() if status == "installed" else None, size_mb))
        conn.commit()

    def remove_source(self, source_name: str):
        """Remove all articles from a source."""
        conn = self._get_conn()
        conn.execute("DELETE FROM articles WHERE source = ?", (source_name,))
        conn.execute("DELETE FROM sources WHERE name = ?", (source_name,))
        conn.commit()
        # Rebuild FTS index
        conn.execute("INSERT INTO articles_fts(articles_fts) VALUES('rebuild')")
        conn.commit()

    def get_article_count(self, source: Optional[str] = None) -> int:
        """Get total article count, optionally filtered by source."""
        conn = self._get_conn()
        if source:
            return conn.execute(
                "SELECT COUNT(*) FROM articles WHERE source = ?", (source,)
            ).fetchone()[0]
        return conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]

    def close(self):
        conn = getattr(self._local, 'conn', None)
        if conn:
            conn.close()
            self._local.conn = None


# Global instance
_store: Optional[KnowledgeStore] = None


def get_knowledge_store() -> KnowledgeStore:
    """Get the global knowledge store instance."""
    global _store
    if _store is None:
        _store = KnowledgeStore()
    return _store

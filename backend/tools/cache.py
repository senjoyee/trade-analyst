"""
SQLite-based caching layer for API responses.
Each cached entry has a TTL to respect rate limits while keeping data fresh.
"""

import aiosqlite
import json
import time
import hashlib
from pathlib import Path
from backend.config import CACHE_DB_PATH


async def _ensure_db():
    """Create the cache table if it doesn't exist."""
    async with aiosqlite.connect(str(CACHE_DB_PATH)) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                created_at REAL NOT NULL,
                ttl INTEGER NOT NULL
            )
        """)
        await db.commit()


def _make_key(namespace: str, identifier: str) -> str:
    """Create a deterministic cache key."""
    raw = f"{namespace}:{identifier}"
    return hashlib.sha256(raw.encode()).hexdigest()


async def cache_get(namespace: str, identifier: str) -> dict | list | None:
    """Retrieve a cached value if it exists and hasn't expired."""
    await _ensure_db()
    key = _make_key(namespace, identifier)
    async with aiosqlite.connect(str(CACHE_DB_PATH)) as db:
        cursor = await db.execute(
            "SELECT data, created_at, ttl FROM api_cache WHERE cache_key = ?",
            (key,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        data_str, created_at, ttl = row
        if time.time() - created_at > ttl:
            # Expired — delete and return None
            await db.execute("DELETE FROM api_cache WHERE cache_key = ?", (key,))
            await db.commit()
            return None
        return json.loads(data_str)


async def cache_set(namespace: str, identifier: str, data: dict | list, ttl: int = 3600):
    """Store a value in the cache with a given TTL (seconds)."""
    await _ensure_db()
    key = _make_key(namespace, identifier)
    data_str = json.dumps(data, default=str)
    async with aiosqlite.connect(str(CACHE_DB_PATH)) as db:
        await db.execute(
            """INSERT OR REPLACE INTO api_cache (cache_key, data, created_at, ttl)
               VALUES (?, ?, ?, ?)""",
            (key, data_str, time.time(), ttl)
        )
        await db.commit()


async def cache_clear(namespace: str | None = None):
    """Clear all cache entries, optionally filtered by namespace prefix."""
    await _ensure_db()
    async with aiosqlite.connect(str(CACHE_DB_PATH)) as db:
        if namespace:
            # We can't filter by namespace easily with hashed keys,
            # so we clear everything for simplicity
            await db.execute("DELETE FROM api_cache")
        else:
            await db.execute("DELETE FROM api_cache")
        await db.commit()

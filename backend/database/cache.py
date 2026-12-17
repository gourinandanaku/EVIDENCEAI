"""Caching service for Evidence AI.

Handles stable cache key generation, deduplication, and persistence via DatabaseManager.
Minimizes expensive Claude and Tavily API invocations.
"""

import hashlib
import re
from typing import Any, Dict, List, Optional
from database.db import get_db


class CacheService:
    """Manages search query and analysis result caching."""

    PROMPT_VERSION = "2026-v1"

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """Normalize string to produce stable hash keys regardless of trivial whitespace/casing."""
        if not text:
            return ""
        # Lowercase, replace multiple spaces/newlines with single space, strip
        cleaned = re.sub(r"\s+", " ", text.strip().lower())
        return cleaned

    @classmethod
    def make_key(cls, prefix: str, content: str, model: str = "", extra: str = "") -> str:
        """Create deterministic SHA-256 key from normalized elements."""
        normalized = cls.normalize_text(content)
        raw_key = f"{prefix}:{normalized}:{model}:{cls.PROMPT_VERSION}:{extra}"
        hashed = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        return f"{prefix}_{hashed[:32]}"

    @classmethod
    def get_search_results(cls, query: str) -> Optional[List[Dict[str, Any]]]:
        """Retrieve cached Tavily search results if valid."""
        key = cls.make_key("tavily_search", query)
        db = get_db()
        return db.get_cached_item(key)

    @classmethod
    def set_search_results(cls, query: str, results: List[Dict[str, Any]], ttl_hours: int = 24):
        """Save Tavily search results in cache with expiration."""
        key = cls.make_key("tavily_search", query)
        db = get_db()
        db.set_cached_item(key, results, ttl_seconds=ttl_hours * 3600)

    @classmethod
    def get_analysis_id(cls, input_type: str, content: str, model: str) -> Optional[str]:
        """Find cached completed analysis ID matching identical input and model."""
        key = cls.make_key(f"analysis_{input_type}", content, model=model)
        db = get_db()
        cached = db.get_cached_item(key)
        if cached and isinstance(cached, dict):
            return cached.get("analysis_id")
        return None

    @classmethod
    def set_analysis_id(cls, input_type: str, content: str, model: str, analysis_id: str, ttl_hours: int = 24):
        """Cache an analysis ID for identical repeat requests."""
        key = cls.make_key(f"analysis_{input_type}", content, model=model)
        db = get_db()
        db.set_cached_item(key, {"analysis_id": analysis_id}, ttl_seconds=ttl_hours * 3600)

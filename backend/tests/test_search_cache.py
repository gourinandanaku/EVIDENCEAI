"""Tests for search deduplication, cache key hashing, and persistence."""

from database.cache import CacheService
from services.search_service import SearchService


def test_normalized_cache_key():
    """Verify whitespace and casing differences produce identical deterministic cache keys."""
    key1 = CacheService.make_key("tavily_search", "NASA Webb Telescope Exoplanet")
    key2 = CacheService.make_key("tavily_search", "   nasa webb  telescope exoplanet  \n")
    assert key1 == key2


def test_search_cache_storage_and_retrieval():
    """Verify search results are cached and retrieved properly."""
    query = "James Webb Telescope test query"
    fake_results = [
        {"title": "JWST News", "url": "https://nasa.gov/news", "content": "Evidence summary"}
    ]

    # Store in cache
    CacheService.set_search_results(query, fake_results, ttl_hours=1)

    # Retrieve from cache
    cached = CacheService.get_search_results(query)
    assert cached is not None
    assert len(cached) == 1
    assert cached[0]["url"] == "https://nasa.gov/news"


def test_search_query_generation():
    """Verify search service generates multiple diverse query angles."""
    claim = "Moderate alcohol consumption improves heart health."
    queries = SearchService.generate_search_queries(claim)

    assert len(queries) >= 2
    # At least one counter/fact-check query
    assert any("fact check" in q.lower() or "false" in q.lower() or "controversy" in q.lower() for q in queries)


import logging
import random
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus, urlparse, urljoin

import requests

from config import Config
from database.cache import CacheService

logger = logging.getLogger("evidence_ai.search_service")

try:
    from tavily import TavilyClient
    TAVILY_SDK_AVAILABLE = True
except ImportError:
    TAVILY_SDK_AVAILABLE = False


class SearchService:
    """Retrieves evidence using Tavily with caching and retry handling."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = (
            api_key if api_key is not None else Config.TAVILY_API_KEY
        )

        self.client: Optional[Any] = None

        if (
            self.api_key
            and not self.api_key.startswith("your_")
            and TAVILY_SDK_AVAILABLE
        ):
            try:
                self.client = TavilyClient(api_key=self.api_key)
                logger.info("Tavily Search client initialized.")
            except Exception as e:
                logger.warning("Could not initialize Tavily: %s", e)

    def is_live(self) -> bool:
        """
        Checks whether a Tavily client is configured.
        This does not guarantee that an API request will succeed.
        """
        return self.client is not None

    @staticmethod
    def extract_domain(url: str) -> str:
        try:
            return urlparse(url).netloc.lower().replace("www.", "")
        except Exception:
            return "unknown-source"

    @staticmethod
    def normalize_and_validate_url(url: str) -> Optional[str]:
        if not url or not isinstance(url, str):
            return None

        clean_url = url.strip()

        try:
            parsed = urlparse(clean_url)

            if parsed.scheme.lower() not in ("http", "https"):
                return None

            if not parsed.netloc:
                return None

            return clean_url

        except Exception:
            return None

    @classmethod
    def check_url_accessibility(
        cls,
        url: str,
        timeout: float = 3.0,
        max_redirects: int = 4
    ) -> str:
        """
        Checks whether a source URL is accessible.

        Returns:
            accessible
            inaccessible
            unverified
        """

        current_url = cls.normalize_and_validate_url(url)

        if not current_url:
            return "inaccessible"

        from services.article_service import ArticleService

        session = requests.Session()

        session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 Chrome/124.0.0.0 "
                "Safari/537.36 EvidenceAI-Checker/1.0"
            ),
            "Accept": "text/html,application/xhtml+xml,*/*"
        })

        try:
            for _ in range(max_redirects + 1):

                # Validate every redirect destination.
                try:
                    ArticleService.validate_url(current_url)
                except Exception as e:
                    logger.debug(
                        "URL validation failed for %s: %s",
                        current_url,
                        e
                    )
                    return "unverified"

                try:
                    response = session.head(
                        current_url,
                        timeout=timeout,
                        allow_redirects=False
                    )

                    if response.status_code == 405:
                        response.close()

                        response = session.get(
                            current_url,
                            timeout=timeout,
                            allow_redirects=False,
                            stream=True
                        )

                except requests.exceptions.Timeout:
                    return "unverified"

                except requests.exceptions.RequestException as e:
                    logger.debug(
                        "Accessibility request failed: %s",
                        e
                    )
                    return "inaccessible"

                try:
                    if response.status_code in (
                        301, 302, 303, 307, 308
                    ):
                        location = response.headers.get("Location")

                        if not location:
                            return "inaccessible"

                        current_url = urljoin(
                            current_url,
                            location
                        )
                        continue

                    if 200 <= response.status_code < 400:
                        return "accessible"

                    if response.status_code in (403, 429, 503):
                        return "unverified"

                    if response.status_code in (404, 410):
                        return "inaccessible"

                    return "unverified"

                finally:
                    response.close()

            return "unverified"

        finally:
            session.close()

    @staticmethod
    def generate_search_queries(claim_text: str) -> List[str]:

        clean = claim_text.strip().rstrip(".!?")

        base_query = clean

        counter_query = (
            f'"{clean}" fact check OR false OR debunked OR controversy'
        )

        investigation_query = (
            f"{clean} evidence source report findings"
        )

        return [
            base_query,
            counter_query,
            investigation_query
        ]

    def _execute_tavily_query_with_retry(
        self,
        query: str,
        max_results: int
    ) -> List[Dict[str, Any]]:

        retries = 0
        backoff = Config.INITIAL_BACKOFF_SECONDS

        while retries <= Config.MAX_RETRIES:

            try:
                if not self.client:
                    return []

                response = self.client.search(
                    query=query,
                    search_depth="advanced",
                    max_results=max_results,
                    include_answer=False,
                    include_raw_content=False
                )

                return response.get("results", [])

            except Exception as e:

                error_str = str(e).lower()

                if (
                    "unauthorized" in error_str
                    or "invalid api key" in error_str
                    or "billing" in error_str
                ):
                    logger.error("Permanent Tavily API error: %s", e)
                    raise

                is_transient = any(
                    error in error_str
                    for error in (
                        "429",
                        "rate limit",
                        "500",
                        "502",
                        "503",
                        "504",
                        "timeout"
                    )
                )

                if is_transient and retries < Config.MAX_RETRIES:

                    jitter = random.uniform(0.2, 0.8)

                    wait_time = (
                        backoff *
                        (Config.BACKOFF_FACTOR ** retries)
                    ) + jitter

                    logger.warning(
                        "Tavily error. Retrying in %.2f seconds.",
                        wait_time
                    )

                    time.sleep(wait_time)
                    retries += 1

                else:
                    logger.error(
                        "Tavily search failed for '%s': %s",
                        query,
                        e
                    )
                    return []

        return []

    def _get_mock_search_results(
        self,
        query: str,
        max_results: int
    ) -> List[Dict[str, Any]]:
        """
        Returns clearly labelled demonstration data.
        These results must never be treated as live evidence.
        """

        logger.info("Using mock search provider.")

        q_lower = query.lower()

        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        if "moon" in q_lower or "apollo" in q_lower:

            results = [
                {
                    "title": "NASA Apollo 11 Mission Overview",
                    "url": "https://www.nasa.gov/mission/apollo-11/",
                    "content": (
                        "NASA's Apollo 11 mission overview "
                        "describes the historic lunar landing."
                    ),
                    "published_date": "2023-07-20",
                    "is_mock": True,
                    "source_type": "curated_reference",
                    "accessibility_status": "accessible"
                },
                {
                    "title": "Apollo 11 Mission Records - Wikipedia",
                    "url": "https://en.wikipedia.org/wiki/Apollo_11",
                    "content": (
                        "A reference summary of the Apollo 11 mission."
                    ),
                    "published_date": "2024-01-15",
                    "is_mock": True,
                    "source_type": "curated_reference",
                    "accessibility_status": "accessible"
                }
            ]

            return results[:max_results]

        clean_query = query.strip()
        encoded_query = quote_plus(clean_query[:60])

        return [
            {
                "title": (
                    f"[DEMO SIMULATION] Evidence for: "
                    f"{clean_query[:40]}"
                ),
                "url": (
                    "https://example.com/evidence-ai-demo"
                    f"?query={encoded_query}"
                ),
                "content": (
                    "[DEMO DATA - NOT LIVE VERIFIED EVIDENCE] "
                    "This is synthetic demonstration data. "
                    "Configure TAVILY_API_KEY for live search."
                ),
                "published_date": now,
                "is_mock": True,
                "source_type": "synthetic_simulation",
                "accessibility_status": "unverified"
            },
            {
                "title": (
                    f"[DEMO SIMULATION] Counter-context for: "
                    f"{clean_query[:40]}"
                ),
                "url": (
                    "https://example.com/evidence-ai-demo"
                    f"?counter={encoded_query}"
                ),
                "content": (
                    "[DEMO DATA - NOT LIVE VERIFIED EVIDENCE] "
                    "This is synthetic counter-context."
                ),
                "published_date": now,
                "is_mock": True,
                "source_type": "synthetic_simulation",
                "accessibility_status": "unverified"
            }
        ][:max_results]

    def search_for_claim(
        self,
        claim_text: str,
        max_results: Optional[int] = None,
        bypass_cache: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Retrieves evidence using multiple search angles.

        Avoids mixing cached mock results with live Tavily results.
        Returns balanced, deduplicated results.
        """

        limit = (
            max_results
            if max_results is not None
            else Config.MAX_SEARCH_RESULTS_PER_CLAIM
        )

        limit = max(1, int(limit))

        queries = self.generate_search_queries(claim_text)

        all_results: List[List[Dict[str, Any]]] = []

        seen_urls = set()

        is_live_search = self.is_live()

        expected_mock = not is_live_search

        for query in queries:

            formatted_items = []

            # ---------------------------------
            # 1. Check cache
            # ---------------------------------

            if not bypass_cache:

                cached = CacheService.get_search_results(query)

                if cached is not None:

                    valid_cached = []

                    for item in cached:

                        # Only accept cached data from the
                        # same search mode (live or mock).
                        if item.get("is_mock") is not expected_mock:
                            continue

                        source_url = item.get("source_url", "")

                        normalized_url = (
                            self.normalize_and_validate_url(source_url)
                        )

                        if not normalized_url:
                            continue

                        url_key = normalized_url.lower()

                        if url_key in seen_urls:
                            continue

                        seen_urls.add(url_key)

                        item = dict(item)
                        item["source_url"] = normalized_url

                        valid_cached.append(item)

                    if valid_cached:

                        logger.info(
                            "Valid search cache hit: %s",
                            query
                        )

                        all_results.append(valid_cached)
                        continue

                    logger.info(
                        "Cache miss or outdated cache: %s",
                        query
                    )

            # ---------------------------------
            # 2. Perform search
            # ---------------------------------

            if is_live_search:

                raw_items = self._execute_tavily_query_with_retry(
                    query,
                    max_results=limit
                )

            else:

                raw_items = self._get_mock_search_results(
                    query,
                    max_results=limit
                )

            # ---------------------------------
            # 3. Normalize results
            # ---------------------------------

            now_iso = datetime.now(timezone.utc).isoformat()

            for item in raw_items:

                raw_url = item.get("url", "")

                normalized_url = (
                    self.normalize_and_validate_url(raw_url)
                )

                if not normalized_url:
                    continue

                url_key = normalized_url.lower()

                if url_key in seen_urls:
                    continue

                seen_urls.add(url_key)

                title = str(
                    item.get("title") or "Untitled Source"
                )

                snippet = str(
                    item.get("content")
                    or item.get("snippet")
                    or ""
                )

                published_date = (
                    item.get("published_date")
                    or item.get("published_at")
                )

                # Check accessibility.
                if is_live_search:

                    access_status = self.check_url_accessibility(
                        normalized_url
                    )

                else:

                    access_status = item.get(
                        "accessibility_status",
                        "unverified"
                    )

                # ---------------------------------
                # 4. Standard result structure
                # ---------------------------------

                formatted = {
                    "source_url": normalized_url,

                    "source_domain": self.extract_domain(
                        normalized_url
                    ),

                    "source_title": title.strip(),

                    "excerpt": snippet.strip(),

                    "published_at": published_date,

                    "retrieved_at": now_iso,

                    "query_used": query,

                    "is_mock": not is_live_search,

                    "source_type": item.get(
                        "source_type",
                        (
                            "web_search_result"
                            if is_live_search
                            else "synthetic_simulation"
                        )
                    ),

                    "accessibility_status": access_status
                }

                formatted_items.append(formatted)

            # ---------------------------------
            # 5. Save fresh results in cache
            # ---------------------------------

            if formatted_items:

                CacheService.set_search_results(
                    query,
                    formatted_items,
                    ttl_hours=Config.CACHE_TTL_HOURS
                )

            all_results.append(formatted_items)

        # ---------------------------------
        # 6. Balance results across queries
        # ---------------------------------

        final_results = []

        max_group_size = max(
            (len(group) for group in all_results),
            default=0
        )

        for index in range(max_group_size):

            for group in all_results:

                if index < len(group):

                    final_results.append(group[index])

                    if len(final_results) >= limit:
                        return final_results

        return final_results

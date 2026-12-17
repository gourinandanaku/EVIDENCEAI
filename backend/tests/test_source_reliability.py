"""Regression tests for source URL handling, citation reliability, SSRF protection, and mock mode integrity."""

import pytest
from unittest.mock import MagicMock, patch
from services.search_service import SearchService
from services.citation_service import CitationService
from services.verification_service import VerificationService


def test_url_normalization_preserves_path_and_query():
    """Verify that URL normalization preserves exact paths and query parameters without corruption."""
    raw = "   https://science.nasa.gov/missions/webb/k2-18-b/?year=2023&lang=en#abstract   "
    normalized = SearchService.normalize_and_validate_url(raw)
    assert normalized == "https://science.nasa.gov/missions/webb/k2-18-b/?year=2023&lang=en#abstract"


def test_malformed_and_unsupported_urls_rejected():
    """Verify non-HTTP protocols, javascript schemes, and malformed strings are rejected."""
    assert SearchService.normalize_and_validate_url("javascript:alert(1)") is None
    assert SearchService.normalize_and_validate_url("file:///etc/passwd") is None
    assert SearchService.normalize_and_validate_url("ftp://ftp.example.com/data") is None
    assert SearchService.normalize_and_validate_url("not a url at all") is None
    assert SearchService.normalize_and_validate_url("") is None
    assert SearchService.normalize_and_validate_url("http://") is None


def test_mock_mode_never_generates_fake_news_urls():
    """CRITICAL REGRESSION TEST: Verify mock mode NEVER creates fictional paths on real news domains."""
    search_service = SearchService(api_key="")

    # Test diverse queries
    test_queries = [
        "NASA Apollo 11 Moon landing",
        "Webb Telescope exoplanet K2-18 b",
        "vaccines and autism controversy",
        "red wine cardiovascular health benefits",
        "Random unexpected assertion about regional politics",
        "Quantum computing breakthrough at university lab",
    ]

    for q in test_queries:
        results = search_service._get_mock_search_results(q, max_results=4)
        assert len(results) > 0

        for item in results:
            url = item["url"]
            # Must NOT generate non-existent paths on reuters.com or apnews.com
            assert "reuters.com/fact-check" not in url
            assert "apnews.com/article" not in url
            # Must be valid HTTP or HTTPS
            assert url.startswith("http://") or url.startswith("https://")
            # Must have is_mock flag
            assert item.get("is_mock") is True
            # Curated items must point to official permanent pages
            if "apollo" in q.lower():
                assert "nasa.gov" in url or "wikipedia.org" in url
            elif "k2-18" in q.lower():
                assert "nasa.gov" in url or "wikipedia.org" in url


def test_accessibility_blocks_redirect_to_private_ip():
    """Verify that URL accessibility check blocks redirects to loopback or private addresses (SSRF)."""
    # Mock a response that redirects to 127.0.0.1
    with patch("requests.Session.head") as mock_head:
        mock_resp = MagicMock()
        mock_resp.is_redirect = True
        mock_resp.status_code = 302
        mock_resp.headers = {"Location": "http://127.0.0.1/secret"}
        mock_head.return_value = mock_resp

        # Should be stopped by SSRF validation and classified as unverified (not accessible)
        status = SearchService.check_url_accessibility("https://example.com/redirect-to-private")
        assert status == "unverified"


def test_accessibility_status_classification():
    """Verify distinct classification of 200, 404, and bot-blocked 403 responses."""
    with patch("requests.Session.head") as mock_head:
        # Accessible 200
        mock_head.return_value = MagicMock(is_redirect=False, status_code=200)
        assert SearchService.check_url_accessibility("https://example.com/page") == "accessible"

        # Inaccessible 404
        mock_head.return_value = MagicMock(is_redirect=False, status_code=404)
        assert SearchService.check_url_accessibility("https://example.com/broken") == "inaccessible"

        # Bot protection 403 / 503
        mock_head.return_value = MagicMock(is_redirect=False, status_code=403)
        assert SearchService.check_url_accessibility("https://example.com/protected") == "unverified"


def test_citation_integrity_metadata_mismatch():
    """Verify that citations missing valid source_url or source_domain are rejected."""
    evidence_registry = {
        "s1": {"source_id": "s1", "source_title": "Valid Source", "source_url": "https://example.com", "source_domain": "example.com"},
        "s2": {"source_id": "s2", "source_title": "Missing URL", "source_url": "", "source_domain": ""},
    }

    raw_claims = [
        {
            "claim_id": "c1",
            "assessment": "Supported",
            "supporting_source_ids": ["s1", "s2", "s999"],  # s2 has empty URL, s999 is fabricated
            "contradicting_source_ids": [],
            "limitations": [],
        }
    ]

    validated, audit = CitationService.validate_and_link_citations(raw_claims, evidence_registry)

    assert validated[0]["supporting_source_ids"] == ["s1"]
    assert "s2" in validated[0]["flagged_source_ids"]
    assert "s999" in validated[0]["flagged_source_ids"]
    assert audit["hallucinated_citations_rejected"] == 2


def test_url_accessibility_does_not_dictate_factual_veracity():
    """Verify that an accessible URL alone does not grant 'Supported' status without valid citations."""
    evidence_registry = {}  # Empty retrieved registry

    raw_claims = [
        {
            "claim_id": "c1",
            "assessment": "Supported",
            "supporting_source_ids": ["s1"],  # Cites s1 which is not in registry
            "contradicting_source_ids": [],
            "limitations": [],
        }
    ]

    validated, _ = CitationService.validate_and_link_citations(raw_claims, evidence_registry)
    # Must be safely downgraded to Insufficient Evidence
    assert validated[0]["assessment"] == "Insufficient Evidence"


def test_verification_pipeline_tags_mock_mode():
    """Verify that analysis, claims, and evidence are explicitly tagged as mock in offline mode."""
    verifier = VerificationService()

    res = verifier.process_analysis_request(
        input_type="claim",
        claim="The Moon revolves around the Earth.",
        refresh_cache=True,
    )

    # In mock mode, is_mock must be true
    assert res["is_mock"] is True
    assert "DEMO DATA" in res["summary"]

    for claim in res["claims"]:
        assert claim.get("is_mock") is True
        assert any("DEMO MODE" in lim for lim in claim.get("limitations", []))

    for ev in res["evidence"]:
        assert ev.get("is_mock") is True
        assert ev.get("accessibility_status") in ("accessible", "inaccessible", "unverified")

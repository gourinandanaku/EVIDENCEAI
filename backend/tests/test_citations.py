"""Tests for citation verification, hallucination rejection, and certainty downgrade."""

from services.citation_service import CitationService


def test_valid_citations_linked():
    """Verify legitimate retrieved citations are retained and linked."""
    evidence_registry = {
        "s1": {"source_id": "s1", "source_title": "NASA Press", "source_url": "https://nasa.gov/1"},
        "s2": {"source_id": "s2", "source_title": "ESA Report", "source_url": "https://esa.int/2"},
    }

    raw_claims = [
        {
            "claim_id": "c1",
            "assessment": "Supported",
            "supporting_source_ids": ["s1", "s2"],
            "contradicting_source_ids": [],
            "limitations": [],
        }
    ]

    validated, audit = CitationService.validate_and_link_citations(raw_claims, evidence_registry)

    assert len(validated) == 1
    assert validated[0]["assessment"] == "Supported"
    assert validated[0]["supporting_source_ids"] == ["s1", "s2"]
    assert len(validated[0]["supporting_evidence"]) == 2
    assert audit["citation_precision"] == 1.0
    assert audit["hallucinated_citations_rejected"] == 0


def test_hallucinated_citations_rejected():
    """Verify fabricated source IDs are purged and flagged."""
    evidence_registry = {
        "s1": {"source_id": "s1", "source_title": "NASA Press", "source_url": "https://nasa.gov/1"}
    }

    # Model fabricates s99 and s100
    raw_claims = [
        {
            "claim_id": "c1",
            "assessment": "Supported",
            "supporting_source_ids": ["s1", "s99"],
            "contradicting_source_ids": ["s100"],
            "limitations": [],
        }
    ]

    validated, audit = CitationService.validate_and_link_citations(raw_claims, evidence_registry)

    assert validated[0]["supporting_source_ids"] == ["s1"]
    assert validated[0]["contradicting_source_ids"] == []
    assert "s99" in validated[0]["flagged_source_ids"]
    assert "s100" in validated[0]["flagged_source_ids"]
    assert audit["hallucinated_citations_rejected"] == 2
    # 1 valid out of 3 total asserted
    assert round(audit["citation_precision"], 2) == 0.33


def test_downgrade_unsupported_certainty():
    """Verify that if all supporting citations are invalid, Supported is downgraded to Insufficient Evidence."""
    evidence_registry = {
        "s1": {"source_id": "s1", "source_title": "NASA Press", "source_url": "https://nasa.gov/1"}
    }

    # Model claims Supported but cites only non-existent s42
    raw_claims = [
        {
            "claim_id": "c1",
            "assessment": "Supported",
            "supporting_source_ids": ["s42"],
            "contradicting_source_ids": [],
            "limitations": [],
        }
    ]

    validated, audit = CitationService.validate_and_link_citations(raw_claims, evidence_registry)

    # Must be downgraded
    assert validated[0]["assessment"] == "Insufficient Evidence"
    assert any("survived citation validation" in lim for lim in validated[0]["limitations"])

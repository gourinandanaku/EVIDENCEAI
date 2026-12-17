"""Tests for end-to-end verification pipeline."""

from services.verification_service import VerificationService


def test_verification_pipeline_claim():
    """Verify processing of a single claim."""
    verifier = VerificationService()

    result = verifier.process_analysis_request(
        input_type="claim",
        claim="The Apollo 11 mission successfully landed humans on the Moon in July 1969.",
        refresh_cache=True,
    )

    assert result["status"] == "completed"
    assert result["input_type"] == "claim"
    assert len(result["claims"]) >= 1

    claim = result["claims"][0]
    assert claim["assessment"] in ("Supported", "Contradicted", "Mixed Evidence", "Insufficient Evidence")
    assert "explanation" in claim
    assert "supporting_evidence" in claim
    assert "citation_audit" in result
    assert result["citation_audit"]["citation_precision"] >= 0.0


def test_verification_pipeline_invalid_input():
    """Verify appropriate error on empty claim."""
    verifier = VerificationService()
    try:
        verifier.process_analysis_request(input_type="claim", claim="")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "must be provided" in str(e)

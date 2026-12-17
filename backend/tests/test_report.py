"""Tests for ReportLab PDF generation."""

from services.report_service import ReportService


def test_pdf_report_generation():
    """Verify that ReportLab compiles a valid, non-empty binary PDF stream."""
    sample_analysis = {
        "_id": "test_analysis_12345",
        "input_type": "claim",
        "original_input": "NASA discovered water vapor on exoplanet K2-18 b.",
        "article_title": "Exoplanet K2-18 b Verification",
        "created_at": "2026-10-25T06:00:00Z",
        "completed_at": "2026-10-25T06:00:05Z",
        "summary": "Verification completed with 1 verified claim supported by peer-reviewed literature.",
    }

    sample_claims = [
        {
            "claim_id": "c1",
            "claim_text": "NASA discovered water vapor and carbon-bearing molecules on exoplanet K2-18 b.",
            "assessment": "Supported",
            "explanation": "Spectroscopic measurements confirmed atmospheric carbon molecules.",
            "supporting_evidence": [
                {
                    "source_title": "NASA Goddard Space Flight Center",
                    "source_domain": "nasa.gov",
                    "source_url": "https://www.nasa.gov/universe/exoplanets/k2-18b",
                    "excerpt": "JWST transmission spectra revealed methane and carbon dioxide absorption peaks.",
                    "published_at": "2023-09-11",
                }
            ],
            "contradicting_evidence": [],
            "limitations": ["Requires further high-precision NIRISS spectroscopy."],
        }
    ]

    pdf_bytes = ReportService.generate_pdf_report(sample_analysis, sample_claims)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    # PDF magic bytes standard header
    assert pdf_bytes.startswith(b"%PDF")

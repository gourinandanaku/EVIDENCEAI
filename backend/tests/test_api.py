"""Integration tests for Flask REST API endpoints."""

import json
import pytest
from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_health_endpoint(client):
    """Verify /api/health returns 200 with system state."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert "storage_engine" in data
    assert "claude_model" in data


def test_analyze_endpoint_and_history(client):
    """Verify /api/analyze creates an analysis that can be fetched, reported, and deleted."""
    # 1. Trigger analysis
    payload = {
        "input_type": "claim",
        "claim": "NASA James Webb Space Telescope detected carbon molecules on exoplanet K2-18 b.",
        "refresh_cache": True,
    }
    post_res = client.post("/api/analyze", json=payload)
    assert post_res.status_code == 200
    data = post_res.get_json()
    assert "analysis_id" in data
    analysis_id = data["analysis_id"]

    # 2. Get history list
    list_res = client.get("/api/analyses")
    assert list_res.status_code == 200
    list_data = list_res.get_json()
    assert list_data["total"] >= 1

    # 3. Get analysis detail
    detail_res = client.get(f"/api/analyses/{analysis_id}")
    assert detail_res.status_code == 200
    detail_data = detail_res.get_json()
    assert detail_data["id"] == analysis_id
    assert len(detail_data["claims"]) >= 1

    # 4. Download PDF report
    report_res = client.get(f"/api/analyses/{analysis_id}/report")
    assert report_res.status_code == 200
    assert report_res.mimetype == "application/pdf"
    assert report_res.data.startswith(b"%PDF")

    # 5. Delete analysis
    del_res = client.delete(f"/api/analyses/{analysis_id}")
    assert del_res.status_code == 200

    # 6. Verify deleted
    get_again = client.get(f"/api/analyses/{analysis_id}")
    assert get_again.status_code == 404

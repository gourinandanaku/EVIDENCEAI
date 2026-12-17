
"""Evidence AI - Flask REST API Application.

Provides endpoints for claim verification, article analysis, PDF reports,
and analysis history.
"""

import io
import logging

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS

from config import Config
from database.db import get_db
from services.article_service import SSRFValidationError
from services.report_service import ReportService
from services.verification_service import VerificationService


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("evidence_ai.api")


def create_app() -> Flask:
    """Initialize and configure Flask application instance."""

    app = Flask(__name__)
    app.config["SECRET_KEY"] = Config.SECRET_KEY

    # Enable CORS for frontend integration
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize database
    db = get_db()

    logger.info(
        "Storage subsystem active: %s",
        db.get_storage_type()
    )

    # Initialize verification pipeline
    verifier = VerificationService()

    # ---------------------------------------------------------
    # Health and Diagnostics Endpoint
    # ---------------------------------------------------------

    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Return health and system capabilities."""

        groq_available = Config.has_groq_key()
        tavily_available = Config.has_tavily_key()

        return jsonify({
            "status": "healthy",
            "service": "Evidence AI Backend",

            "ai_provider": "Groq",
            "groq_model": Config.GROQ_MODEL,
            "has_groq_key": groq_available,

            "storage_engine": db.get_storage_type(),
            "mongodb_connected": db.is_mongodb(),

            "has_tavily_key": tavily_available,

            "mock_mode_active": not (
                groq_available and tavily_available
            ),

            "limits": {
                "max_claims_per_article": Config.MAX_CLAIMS_PER_ARTICLE,
                "max_search_results_per_claim": Config.MAX_SEARCH_RESULTS_PER_CLAIM,
                "max_output_tokens": Config.MAX_OUTPUT_TOKENS,
            },
        }), 200

    # ---------------------------------------------------------
    # Analysis Trigger Endpoint
    # ---------------------------------------------------------

    @app.route("/api/analyze", methods=["POST"])
    def analyze_content():
        """Trigger claim or article verification."""

        data = request.get_json(silent=True) or {}

        input_type = data.get("input_type", "claim")
        claim = data.get("claim")
        article_url = data.get("article_url")
        article_text = data.get("article_text")
        refresh_cache = bool(data.get("refresh_cache", False))

        # Basic input validation
        if input_type == "claim" and not claim:
            return jsonify({
                "error": "Field 'claim' is required when input_type is 'claim'."
            }), 400

        if input_type == "url" and not article_url:
            return jsonify({
                "error": "Field 'article_url' is required when input_type is 'url'."
            }), 400

        if input_type == "text" and not article_text:
            return jsonify({
                "error": "Field 'article_text' is required when input_type is 'text'."
            }), 400

        if input_type not in ("claim", "url", "text"):
            return jsonify({
                "error": "Invalid input_type. Use claim, url, or text."
            }), 400

        try:
            result = verifier.process_analysis_request(
                input_type=input_type,
                claim=claim,
                article_url=article_url,
                article_text=article_text,
                refresh_cache=refresh_cache,
            )

            return jsonify(result), 200

        except SSRFValidationError as e:
            logger.warning("SSRF Security Violation: %s", e)

            return jsonify({
                "error": f"Security restriction: {str(e)}"
            }), 400

        except ValueError as e:
            logger.warning(
                "Validation error in analyze endpoint: %s",
                e
            )

            return jsonify({"error": str(e)}), 400

        except Exception:
            logger.exception("Unexpected error during analysis")

            return jsonify({
                "error": (
                    "An internal error occurred during evidence analysis. "
                    "Please check input and retry."
                )
            }), 500

    # ---------------------------------------------------------
    # History and Analysis Retrieval Endpoints
    # ---------------------------------------------------------

    @app.route("/api/analyses", methods=["GET"])
    def list_analyses():
        """List recently executed verification analyses."""

        try:
            limit = min(
                max(int(request.args.get("limit", 20)), 1),
                100
            )

            skip = max(
                int(request.args.get("skip", 0)),
                0
            )

        except ValueError:
            return jsonify({
                "error": "limit and skip must be valid integers."
            }), 400

        analyses = db.list_analyses(
            limit=limit,
            skip=skip
        )

        return jsonify({
            "total": len(analyses),
            "analyses": analyses,
        }), 200

    @app.route("/api/analyses/<analysis_id>", methods=["GET"])
    def get_analysis_detail(analysis_id: str):
        """Fetch a complete analysis record."""

        analysis = db.get_analysis(analysis_id)

        if not analysis:
            return jsonify({
                "error": "Analysis not found."
            }), 404

        claims = db.get_claims_by_analysis(analysis_id)
        evidence = db.get_evidence_by_analysis(analysis_id)

        response = verifier._assemble_analysis_response(
            analysis,
            claims,
            evidence
        )

        return jsonify(response), 200

    @app.route("/api/analyses/<analysis_id>", methods=["DELETE"])
    def delete_analysis(analysis_id: str):
        """Delete an analysis and associated records."""

        success = db.delete_analysis(analysis_id)

        if not success:
            return jsonify({
                "error": "Analysis not found or could not be deleted."
            }), 404

        return jsonify({
            "message": "Analysis deleted successfully.",
            "analysis_id": analysis_id,
        }), 200

    # ---------------------------------------------------------
    # Downloadable PDF Report Endpoint
    # ---------------------------------------------------------

    @app.route("/api/analyses/<analysis_id>/report", methods=["GET"])
    def download_report(analysis_id: str):
        """Generate and download a PDF verification report."""

        analysis = db.get_analysis(analysis_id)

        if not analysis:
            return jsonify({
                "error": "Analysis not found."
            }), 404

        claims = db.get_claims_by_analysis(analysis_id)
        evidence = db.get_evidence_by_analysis(analysis_id)

        assembled = verifier._assemble_analysis_response(
            analysis,
            claims,
            evidence
        )

        try:
            pdf_bytes = ReportService.generate_pdf_report(
                assembled,
                assembled.get("claims", [])
            )

            filename = f"EvidenceAI_Report_{analysis_id[:8]}.pdf"

            return send_file(
                io.BytesIO(pdf_bytes),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=filename,
            )

        except Exception as e:
            logger.exception(
                "Failed to generate PDF report: %s",
                e
            )

            return jsonify({
                "error": "Failed to generate PDF report."
            }), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=Config.PORT,
        debug=Config.DEBUG
    )

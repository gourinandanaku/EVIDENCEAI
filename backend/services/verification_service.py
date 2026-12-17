
"""Core verification orchestration pipeline for Evidence AI.

Coordinates article extraction, web search, Groq AI analysis,
citation validation, and persistence.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from config import Config
from database.cache import CacheService
from database.db import generate_id, get_db
from services.article_service import ArticleService
from services.citation_service import CitationService
from services.claude_service import ClaudeService
from services.search_service import SearchService

logger = logging.getLogger("evidence_ai.verification_service")


class VerificationService:
    """Orchestrates evidence gathering, factual verification, and citation audits."""

    def __init__(
        self,
        claude_service: Optional[ClaudeService] = None,
        search_service: Optional[SearchService] = None,
    ):
        # ClaudeService is retained as the class name for compatibility.
        # Its implementation now connects to Groq.
        self.claude = claude_service or ClaudeService()
        self.search = search_service or SearchService()
        self.db = get_db()

    def process_analysis_request(
        self,
        input_type: str,
        claim: Optional[str] = None,
        article_url: Optional[str] = None,
        article_text: Optional[str] = None,
        refresh_cache: bool = False,
    ) -> Dict[str, Any]:

        input_type = (input_type or "claim").strip().lower()

        # Step 1: Normalize input and extract target content
        article_title = ""
        resolved_url = ""
        target_content = ""

        if input_type == "claim":
            if not claim or not claim.strip():
                raise ValueError(
                    "A claim string must be provided for input_type 'claim'."
                )

            target_content = claim.strip()
            article_title = f"Claim: {target_content[:80]}"

        elif input_type == "url":
            if not article_url or not article_url.strip():
                raise ValueError(
                    "A valid article_url must be provided for input_type 'url'."
                )

            extracted = ArticleService.extract_article(article_url.strip())

            article_title = extracted["title"] or "Analyzed Article"
            resolved_url = extracted["final_url"]
            target_content = extracted["text"]

            if not target_content:
                raise ValueError(
                    f"Could not extract readable text from URL: {article_url}"
                )

        elif input_type == "text":
            if not article_text or not article_text.strip():
                raise ValueError(
                    "Article text must be provided for input_type 'text'."
                )

            target_content = article_text.strip()

            first_line = (
                target_content.splitlines()[0]
                if target_content.splitlines()
                else "Pasted Article"
            )

            article_title = first_line[:80].strip()

        else:
            raise ValueError(
                f"Invalid input_type '{input_type}'. Must be 'claim', 'url', or 'text'."
            )

        # Step 2: Check cache
        model_name = self.claude.model

        if not refresh_cache:
            cached_id = CacheService.get_analysis_id(
                input_type,
                target_content,
                model=model_name
            )

            if cached_id:
                existing = self.db.get_analysis(cached_id)

                if existing:
                    logger.info(
                        "Cache hit: Returning completed analysis ID %s",
                        cached_id
                    )

                    existing_claims = self.db.get_claims_by_analysis(cached_id)
                    existing_evidence = self.db.get_evidence_by_analysis(cached_id)

                    return self._assemble_analysis_response(
                        existing,
                        existing_claims,
                        existing_evidence,
                        from_cache=True
                    )

        analysis_id = generate_id()
        now_iso = datetime.now(timezone.utc).isoformat()

        total_tokens = 0
        total_cost = 0.0

        # Step 3: Extract claims
        initial_claims: List[Dict[str, Any]] = []

        if input_type == "claim":
            # Direct claims do not need an extraction API call.
            initial_claims.append({
                "claim_id": "c1",
                "claim_text": target_content,
                "claim_type": "factual",
                "key_entities": [],
            })

        else:
            claims_extracted, extraction_usage = self.claude.extract_claims(
                target_content,
                max_claims=Config.MAX_CLAIMS_PER_ARTICLE
            )

            initial_claims = claims_extracted

            total_tokens += extraction_usage.get("total_tokens", 0) or 0
            total_cost += (
                extraction_usage.get("estimated_cost_usd") or 0.0
            )

        if not initial_claims:
            raise ValueError(
                "No verifiable factual assertions could be identified in the provided content."
            )

        # Step 4: Retrieve web evidence
        evidence_by_claim: Dict[str, List[Dict[str, Any]]] = {}
        all_evidence_records: List[Dict[str, Any]] = []
        master_evidence_registry: Dict[str, Dict[str, Any]] = {}

        global_source_counter = 1

        is_mock_pipeline = not (
            self.claude.is_live() and self.search.is_live()
        )

        for claim_obj in initial_claims:

            cid = claim_obj["claim_id"]
            claim_text = claim_obj["claim_text"]

            raw_search_results = self.search.search_for_claim(
                claim_text,
                max_results=Config.MAX_SEARCH_RESULTS_PER_CLAIM,
                bypass_cache=refresh_cache,
            )

            claim_sources = []

            for item in raw_search_results:

                source_id = f"s{global_source_counter}"
                global_source_counter += 1

                evidence_record = {
                    "id": generate_id(),
                    "_id": generate_id(),
                    "source_id": source_id,
                    "analysis_id": analysis_id,
                    "claim_id": cid,
                    "source_url": item.get("source_url", ""),
                    "source_domain": item.get("source_domain", ""),
                    "source_title": item.get(
                        "source_title",
                        "Untitled Source"
                    ),
                    "excerpt": item.get("excerpt", ""),
                    "published_at": item.get("published_at"),
                    "retrieved_at": item.get("retrieved_at", now_iso),
                    "relation": "unverified",
                    "is_mock": item.get("is_mock", is_mock_pipeline),
                    "source_type": item.get(
                        "source_type",
                        "synthetic_simulation"
                        if is_mock_pipeline
                        else "retrieved_web"
                    ),
                    "accessibility_status": item.get(
                        "accessibility_status",
                        "accessible"
                        if is_mock_pipeline
                        else "unverified"
                    ),
                }

                claim_sources.append(evidence_record)

                master_evidence_registry[source_id] = evidence_record
                all_evidence_records.append(evidence_record)

            evidence_by_claim[cid] = claim_sources

        # Step 5: Analyze claims using Groq AI
        analyzed_claims, analysis_usage = (
            self.claude.analyze_claims_against_evidence(
                initial_claims,
                evidence_by_claim
            )
        )

        total_tokens += analysis_usage.get("total_tokens", 0) or 0
        total_cost += (
            analysis_usage.get("estimated_cost_usd") or 0.0
        )

        # Step 6: Merge extracted metadata with AI results
        claim_map = {
            c["claim_id"]: c for c in initial_claims
        }

        merged_claims = []

        for ac in analyzed_claims:

            cid = ac.get("claim_id")

            base = dict(claim_map.get(cid, {}))
            base.update(ac)

            base["analysis_id"] = analysis_id

            merged_claims.append(base)

        # Step 7: Validate citations
        validated_claims, citation_audit = (
            CitationService.validate_and_link_citations(
                merged_claims,
                master_evidence_registry
            )
        )

        # Update evidence relationships and mock flags
        for claim in validated_claims:

            claim["is_mock"] = is_mock_pipeline

            if is_mock_pipeline:
                limitations = list(
                    claim.get("limitations", [])
                )

                limitations.append(
                    "DEMO MODE: Evaluated without all required live API credentials. "
                    "This is not live verified proof."
                )

                claim["limitations"] = limitations

            for evidence in claim.get("supporting_evidence", []):
                evidence["relation"] = "supporting"

            for evidence in claim.get("contradicting_evidence", []):
                evidence["relation"] = "contradicting"

        # Step 8: Generate executive summary
        counts = {
            "Supported": 0,
            "Contradicted": 0,
            "Mixed Evidence": 0,
            "Insufficient Evidence": 0,
        }

        for claim in validated_claims:

            assessment = claim.get(
                "assessment",
                "Insufficient Evidence"
            )

            counts[assessment] = counts.get(assessment, 0) + 1

        summary_parts = []

        if counts["Supported"]:
            summary_parts.append(
                f"{counts['Supported']} claim(s) supported by reliable evidence"
            )

        if counts["Contradicted"]:
            summary_parts.append(
                f"{counts['Contradicted']} claim(s) contradicted by credible sources"
            )

        if counts["Mixed Evidence"]:
            summary_parts.append(
                f"{counts['Mixed Evidence']} claim(s) exhibit mixed or disputed findings"
            )

        if counts["Insufficient Evidence"]:
            summary_parts.append(
                f"{counts['Insufficient Evidence']} claim(s) lack sufficient verifiable evidence"
            )

        summary_text = (
            f"Evidence analysis concluded with {len(validated_claims)} "
            f"verified claim(s): "
            + ", ".join(summary_parts)
            + "."
        )

        if is_mock_pipeline:
            summary_text = (
                "[DEMO DATA — NOT LIVE VERIFIED EVIDENCE] "
                + summary_text
                + " Simulated because all required live services are not available."
            )

        completed_iso = datetime.now(timezone.utc).isoformat()

        # Step 9: Save analysis to database
        analysis_record = {
            "_id": analysis_id,
            "id": analysis_id,
            "input_type": input_type,
            "original_input": target_content[:5000],
            "article_title": article_title,
            "article_url": resolved_url or article_url or "",
            "status": "completed",
            "created_at": now_iso,
            "completed_at": completed_iso,
            "summary": summary_text,
            "model_used": self.claude.model,
            "total_tokens": total_tokens,
            "estimated_cost_usd": round(total_cost, 6),
            "citation_audit": citation_audit,
            "counts": counts,
            "is_mock": is_mock_pipeline,
        }

        self.db.save_analysis(analysis_record)
        self.db.save_claims(validated_claims)
        self.db.save_evidence(all_evidence_records)

        # Step 10: Cache completed analysis
        CacheService.set_analysis_id(
            input_type,
            target_content,
            model=model_name,
            analysis_id=analysis_id,
            ttl_hours=Config.CACHE_TTL_HOURS
        )

        return self._assemble_analysis_response(
            analysis_record,
            validated_claims,
            all_evidence_records,
            from_cache=False
        )

    def _assemble_analysis_response(
        self,
        analysis_record: Dict[str, Any],
        claims: List[Dict[str, Any]],
        evidence: List[Dict[str, Any]],
        from_cache: bool = False,
    ) -> Dict[str, Any]:
        """Format the unified response sent to the API consumer."""

        evidence_dict = {
            e.get("source_id") or str(e.get("_id")): e
            for e in evidence
        }

        for claim in claims:

            if (
                "supporting_evidence" not in claim
                or not claim["supporting_evidence"]
            ):
                claim["supporting_evidence"] = [
                    evidence_dict[sid]
                    for sid in claim.get("supporting_source_ids", [])
                    if sid in evidence_dict
                ]

            if (
                "contradicting_evidence" not in claim
                or not claim["contradicting_evidence"]
            ):
                claim["contradicting_evidence"] = [
                    evidence_dict[sid]
                    for sid in claim.get("contradicting_source_ids", [])
                    if sid in evidence_dict
                ]

        is_mock_val = bool(
            analysis_record.get("is_mock", False)
            or not (
                self.claude.is_live()
                and self.search.is_live()
            )
        )

        return {
            "analysis_id": str(analysis_record.get("_id")),
            "id": str(analysis_record.get("_id")),
            "status": analysis_record.get("status", "completed"),
            "input_type": analysis_record.get("input_type"),
            "article_title": analysis_record.get("article_title"),
            "article_url": analysis_record.get("article_url"),
            "summary": analysis_record.get("summary"),
            "created_at": analysis_record.get("created_at"),
            "completed_at": analysis_record.get("completed_at"),
            "from_cache": from_cache,
            "is_mock": is_mock_val,
            "model_used": analysis_record.get("model_used"),
            "total_tokens": analysis_record.get("total_tokens", 0),
            "estimated_cost_usd": analysis_record.get(
                "estimated_cost_usd",
                0.0
            ),
            "citation_audit": analysis_record.get(
                "citation_audit",
                {}
            ),
            "claims": claims,
            "evidence": evidence,
        }

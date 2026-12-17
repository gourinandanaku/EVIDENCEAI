"""Deterministic citation validation and hallucination elimination service.

Guarantees that all citations reference verified evidence retrieved by the backend.
"""

import logging
from typing import Any, Dict, List, Set, Tuple

logger = logging.getLogger("evidence_ai.citation_service")


class CitationService:
    """Enforces zero-hallucination citation integrity across claim assessments."""

    @classmethod
    def validate_and_link_citations(
        cls,
        claims: List[Dict[str, Any]],
        evidence_registry: Dict[str, Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Validate all source references and link verified evidence metadata directly into claims.

        Args:
            claims: List of claim dictionaries produced by Claude analysis.
            evidence_registry: Dictionary mapping source_id -> evidence item dict.

        Returns:
            Tuple of (validated_claims, citation_audit_metrics)
        """
        valid_source_ids: Set[str] = set(evidence_registry.keys())
        total_cited = 0
        valid_cited = 0
        hallucinated_citations = []

        validated_claims = []

        for claim in claims:
            c = dict(claim)
            raw_sup = c.get("supporting_source_ids", [])
            raw_con = c.get("contradicting_source_ids", [])

            valid_sup = []
            valid_con = []
            flagged = []

            from urllib.parse import urlparse

            # Check supporting citations with metadata integrity validation
            for sid in raw_sup:
                total_cited += 1
                ev_item = evidence_registry.get(sid)
                if ev_item and ev_item.get("source_url"):
                    domain = ev_item.get("source_domain") or urlparse(ev_item.get("source_url", "")).netloc
                    if domain:
                        if not ev_item.get("source_domain"):
                            ev_item["source_domain"] = domain.lower().replace("www.", "")
                        valid_sup.append(sid)
                        valid_cited += 1
                        continue

                hallucinated_citations.append({"claim_id": c.get("claim_id"), "invalid_id": sid, "type": "supporting"})
                flagged.append(sid)

            # Check contradicting citations with metadata integrity validation
            for sid in raw_con:
                total_cited += 1
                ev_item = evidence_registry.get(sid)
                if ev_item and ev_item.get("source_url"):
                    domain = ev_item.get("source_domain") or urlparse(ev_item.get("source_url", "")).netloc
                    if domain:
                        if not ev_item.get("source_domain"):
                            ev_item["source_domain"] = domain.lower().replace("www.", "")
                        valid_con.append(sid)
                        valid_cited += 1
                        continue

                hallucinated_citations.append({"claim_id": c.get("claim_id"), "invalid_id": sid, "type": "contradicting"})
                flagged.append(sid)

            c["supporting_source_ids"] = valid_sup
            c["contradicting_source_ids"] = valid_con
            c["flagged_source_ids"] = flagged

            # Build enriched references with full source metadata
            c["supporting_evidence"] = [evidence_registry[sid] for sid in valid_sup if sid in evidence_registry]
            c["contradicting_evidence"] = [evidence_registry[sid] for sid in valid_con if sid in evidence_registry]

            # Integrity Enforcement: Downgrade unsupported certainty
            limitations = list(c.get("limitations", []))
            assessment = c.get("assessment", "Insufficient Evidence")

            # Note: Technical URL accessibility is strictly separated from factual veracity.
            # A valid/accessible URL does not prove truth, and lack of valid cited passages prevents certainty.
            if assessment == "Supported" and len(valid_sup) == 0:
                logger.warning(
                    "Claim '%s' was labeled 'Supported' by model but has 0 valid supporting citations. Downgrading to 'Insufficient Evidence'.",
                    c.get("claim_id"),
                )
                c["assessment"] = "Insufficient Evidence"
                limitations.append("Initial assessment adjusted: No verified supporting source passages survived citation validation.")

            elif assessment == "Contradicted" and len(valid_con) == 0:
                logger.warning(
                    "Claim '%s' was labeled 'Contradicted' by model but has 0 valid contradicting citations. Downgrading to 'Insufficient Evidence'.",
                    c.get("claim_id"),
                )
                c["assessment"] = "Insufficient Evidence"
                limitations.append("Initial assessment adjusted: No verified refuting source passages survived citation validation.")

            elif assessment == "Mixed Evidence" and len(valid_sup) == 0 and len(valid_con) == 0:
                c["assessment"] = "Insufficient Evidence"
                limitations.append("Initial assessment adjusted: Insufficient valid citations to substantiate mixed claims.")

            if flagged:
                limitations.append(f"Model referenced {len(flagged)} unverified source reference(s) which were purged during integrity verification.")

            c["limitations"] = limitations
            validated_claims.append(c)

        precision = (valid_cited / total_cited) if total_cited > 0 else 1.0
        audit_metrics = {
            "total_citations_asserted": total_cited,
            "valid_citations_verified": valid_cited,
            "hallucinated_citations_rejected": len(hallucinated_citations),
            "citation_precision": round(precision, 4),
            "hallucinated_details": hallucinated_citations,
        }

        return validated_claims, audit_metrics

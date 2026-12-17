"""PDF report generation service using ReportLab for Evidence AI verification dossiers."""

import io
import logging
from datetime import datetime
from typing import Any, Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger("evidence_ai.report_service")


class ReportService:
    """Generates professional, publication-quality fact-verification PDF reports."""

    @classmethod
    def generate_pdf_report(cls, analysis_data: Dict[str, Any], claims: List[Dict[str, Any]]) -> bytes:
        """Create a complete PDF verification report from analysis and claims data."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=40,
            leftMargin=40,
            topMargin=40,
            bottomMargin=40,
        )

        styles = getSampleStyleSheet()

        # Custom typography styles
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=4,
        )

        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#64748b"),
            spaceAfter=12,
        )

        heading2_style = ParagraphStyle(
            "Heading2Custom",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=12,
            spaceAfter=6,
        )

        body_style = ParagraphStyle(
            "BodyCustom",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#334155"),
            spaceAfter=6,
        )

        claim_header_style = ParagraphStyle(
            "ClaimHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=4,
        )

        meta_label_style = ParagraphStyle(
            "MetaLabel",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#475569"),
        )

        meta_val_style = ParagraphStyle(
            "MetaVal",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#1e293b"),
        )

        excerpt_style = ParagraphStyle(
            "ExcerptStyle",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#475569"),
            spaceAfter=4,
        )

        disclaimer_style = ParagraphStyle(
            "DisclaimerStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#64748b"),
        )

        story = []

        # Header Section
        story.append(Paragraph("EVIDENCE AI — FACT VERIFICATION DOSSIER", title_style))
        timestamp = analysis_data.get("completed_at") or analysis_data.get("created_at") or datetime.utcnow().isoformat()
        story.append(Paragraph(f"Autonomous News Verification & Evidence Synthesis • Generated: {timestamp}", subtitle_style))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"), spaceAfter=14))

        # Target Overview Metadata Table
        input_type = analysis_data.get("input_type", "claim").capitalize()
        target_title = analysis_data.get("article_title") or analysis_data.get("original_input", "")[:90]
        target_url = analysis_data.get("article_url", "N/A")

        overview_data = [
            [Paragraph("Target Input Type:", meta_label_style), Paragraph(input_type, meta_val_style)],
            [Paragraph("Subject / Headline:", meta_label_style), Paragraph(target_title or "Direct Claim Submission", meta_val_style)],
            [Paragraph("Original URL:", meta_label_style), Paragraph(f'<link href="{target_url}">{target_url}</link>' if target_url != "N/A" else "N/A", meta_val_style)],
            [Paragraph("Analysis ID:", meta_label_style), Paragraph(str(analysis_data.get("_id", "N/A")), meta_val_style)],
        ]
        overview_table = Table(overview_data, colWidths=[1.4 * inch, 5.8 * inch])
        overview_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("PADDING", (0, 0), (-1, -1), 4),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f1f5f9")),
        ]))
        story.append(overview_table)
        story.append(Spacer(1, 8))

        # Prominent Demo Mode Banner if simulated
        if analysis_data.get("is_mock"):
            demo_box = [
                [Paragraph(
                    "<b>DEMO DATA — NOT LIVE VERIFIED EVIDENCE:</b> This verification report was generated under offline simulation mode without live API credentials. Findings and passages are synthetic demonstration fixtures and must not be treated as real-world proof.",
                    ParagraphStyle(
                        "DemoAlertPDF",
                        parent=styles["Normal"],
                        fontName="Helvetica-Bold",
                        fontSize=8.5,
                        leading=12,
                        textColor=colors.HexColor("#92400e"),
                    )
                )]
            ]
            demo_table = Table(demo_box, colWidths=[7.2 * inch])
            demo_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fef3c7")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#f59e0b")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(demo_table)
            story.append(Spacer(1, 10))

        # Executive Summary & Statistics
        story.append(Paragraph("Executive Summary", heading2_style))
        summary_text = analysis_data.get("summary", "Complete automated verification across retrieved web evidence.")
        story.append(Paragraph(summary_text, body_style))

        # Count distribution
        counts = {"Supported": 0, "Contradicted": 0, "Mixed Evidence": 0, "Insufficient Evidence": 0}
        for c in claims:
            asm = c.get("assessment", "Insufficient Evidence")
            counts[asm] = counts.get(asm, 0) + 1

        summary_metrics = [
            [
                Paragraph("<b>Total Claims</b>", meta_label_style),
                Paragraph("<b>Supported [✓]</b>", meta_label_style),
                Paragraph("<b>Contradicted [✕]</b>", meta_label_style),
                Paragraph("<b>Mixed Evidence [⚖]</b>", meta_label_style),
                Paragraph("<b>Insufficient [?]</b>", meta_label_style),
            ],
            [
                Paragraph(str(len(claims)), meta_val_style),
                Paragraph(f"<font color='#16a34a'><b>{counts['Supported']}</b></font>", meta_val_style),
                Paragraph(f"<font color='#dc2626'><b>{counts['Contradicted']}</b></font>", meta_val_style),
                Paragraph(f"<font color='#d97706'><b>{counts['Mixed Evidence']}</b></font>", meta_val_style),
                Paragraph(f"<font color='#64748b'><b>{counts['Insufficient Evidence']}</b></font>", meta_val_style),
            ],
        ]
        metrics_table = Table(summary_metrics, colWidths=[1.44 * inch] * 5)
        metrics_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("BACKGROUND", (0, 1), (-1, 1), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 14))

        # Extracted Claims Breakdown
        story.append(Paragraph("Claim Verification Details", heading2_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=10))

        color_map = {
            "Supported": ("#15803d", "#f0fdf4"),        # Green
            "Contradicted": ("#b91c1c", "#fef2f2"),     # Red
            "Mixed Evidence": ("#b45309", "#fffbeb"),   # Amber
            "Insufficient Evidence": ("#475569", "#f8fafc"), # Slate
        }

        for idx, claim in enumerate(claims):
            claim_elements = []
            cid = claim.get("claim_id", f"C{idx+1}")
            claim_text = claim.get("claim_text", "")
            assessment = claim.get("assessment", "Insufficient Evidence")
            explanation = claim.get("explanation", "")
            fg_color, bg_color = color_map.get(assessment, ("#475569", "#f8fafc"))

            # Header row with badge
            badge_text = f"<b>[{cid.upper()}] Assessment: {assessment}</b>"
            if claim.get("is_mock"):
                badge_text += " <font color='#b45309'>[DEMO DATA]</font>"

            claim_badge_style = ParagraphStyle(
                f"Badge_{idx}",
                parent=styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=10,
                leading=13,
                textColor=colors.HexColor(fg_color),
            )

            claim_box_data = [
                [Paragraph(badge_text, claim_badge_style)],
                [Paragraph(f"<b>Claim:</b> \"{claim_text}\"", claim_header_style)],
                [Paragraph(f"<b>Findings & Analysis:</b> {explanation}", body_style)],
            ]

            # Evidence lists
            sup_evidence = claim.get("supporting_evidence", [])
            con_evidence = claim.get("contradicting_evidence", [])

            if sup_evidence:
                ev_lines = ["<b>Supporting Sources & Passages:</b>"]
                for s in sup_evidence:
                    title = s.get("source_title", "Source")
                    url = s.get("source_url", "")
                    domain = s.get("source_domain", "")
                    date = s.get("published_at", "")
                    access = s.get("accessibility_status", "unverified")
                    mock_tag = " [DEMO SIMULATION]" if s.get("is_mock") else ""
                    access_tag = f" [Link: {access.capitalize()}]"
                    excerpt = s.get("excerpt", "")[:280]
                    date_str = f" ({date})" if date else ""
                    ev_lines.append(
                        f"• <b>{title}</b> — <i>{domain}{date_str}</i>{mock_tag}{access_tag}<br/>"
                        f"  <font color='#2563eb'><link href='{url}'>{url}</link></font><br/>"
                        f"  \"{excerpt}...\""
                    )
                claim_box_data.append([Paragraph("<br/>".join(ev_lines), body_style)])

            if con_evidence:
                ev_lines = ["<b>Contradicting Sources & Passages:</b>"]
                for s in con_evidence:
                    title = s.get("source_title", "Source")
                    url = s.get("source_url", "")
                    domain = s.get("source_domain", "")
                    date = s.get("published_at", "")
                    access = s.get("accessibility_status", "unverified")
                    mock_tag = " [DEMO SIMULATION]" if s.get("is_mock") else ""
                    access_tag = f" [Link: {access.capitalize()}]"
                    excerpt = s.get("excerpt", "")[:280]
                    date_str = f" ({date})" if date else ""
                    ev_lines.append(
                        f"• <b>{title}</b> — <i>{domain}{date_str}</i>{mock_tag}{access_tag}<br/>"
                        f"  <font color='#dc2626'><link href='{url}'>{url}</link></font><br/>"
                        f"  \"{excerpt}...\""
                    )
                claim_box_data.append([Paragraph("<br/>".join(ev_lines), body_style)])

            # Limitations
            limitations = claim.get("limitations", [])
            if limitations:
                lim_text = "<b>Known Limitations & Caveats:</b> " + " | ".join(limitations)
                claim_box_data.append([Paragraph(lim_text, excerpt_style)])

            claim_table = Table(claim_box_data, colWidths=[7.2 * inch])
            claim_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(bg_color)),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor(fg_color)),
                ("PADDING", (0, 0), (-1, -1), 7),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ]))

            claim_elements.append(claim_table)
            claim_elements.append(Spacer(1, 10))
            story.append(KeepTogether(claim_elements))

        # Methodology & Disclaimer Section
        story.append(Spacer(1, 10))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#94a3b8"), spaceAfter=8))
        disclaimer_text = (
            "<b>Methodology & Academic Verification Disclaimer:</b><br/>"
            "Evidence AI conducts factual verification by programmatically extracting assertions, querying live web search indices, "
            "and cross-examining passages against claims using Anthropic Claude models. "
            "This system enforces strict citation integrity: all sources cited correspond to verifiable retrieved records. "
            "AI assessments reflect currently indexed public information and do not substitute for definitive legal, medical, or investigative determinations. "
            "Users are encouraged to inspect the original source URLs provided in each citation."
        )
        story.append(Paragraph(disclaimer_text, disclaimer_style))

        # Build document
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()

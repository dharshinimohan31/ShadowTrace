"""Clean, readable PDF investigation & case report generator using ReportLab."""

from datetime import datetime, timezone
import io
import uuid
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.auth import User
from app.engine.investigation.agent import get_investigation_detail
from app.services.audit import record_audit_event
from app.services.cases import get_case_detail


def _build_styles():
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle(
            "Brand",
            parent=base["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#9E0B48"),
            spaceAfter=4,
        ),
        "title": ParagraphStyle(
            "DocTitle",
            parent=base["Heading2"],
            fontSize=14,
            textColor=colors.HexColor("#111827"),
            spaceAfter=8,
        ),
        "section": ParagraphStyle(
            "Section",
            parent=base["Heading3"],
            fontSize=11,
            textColor=colors.HexColor("#9E0B48"),
            spaceBefore=12,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body",
            parent=base["Normal"],
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#1F2937"),
            spaceAfter=4,
        ),
        "meta": ParagraphStyle(
            "Meta",
            parent=base["Normal"],
            fontSize=8.5,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=8,
        ),
    }


def _safe(text: object) -> str:
    return escape(str(text if text is not None else ""))


def _table(rows: list[list[str]], col_widths: list[float]) -> Table:
    tbl = Table(rows, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tbl


async def generate_investigation_pdf(
    db: AsyncSession,
    *,
    investigation_id: uuid.UUID,
    actor: User,
    ip_address: str | None = None,
) -> tuple[bytes, str]:
    """Generate a clean, printable PDF incident report for an investigation."""
    inv = await get_investigation_detail(db, investigation_id=investigation_id)
    styles = _build_styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"ShadowTrace Report - {inv.username}",
    )

    story = [
        Paragraph("SHADOWTRACE // CYBERSECURITY INVESTIGATION REPORT", styles["brand"]),
        Paragraph(_safe(inv.title), styles["title"]),
        Paragraph(
            f"Report Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
            f"Investigation ID: {_safe(inv.id)} | Status: {_safe(inv.status.upper())}",
            styles["meta"],
        ),
        Paragraph("Executive Summary & Risk Assessment", styles["section"]),
        Paragraph(
            f"<b>Target Account:</b> {_safe(inv.username)} ({_safe(inv.privilege_tier)}) &nbsp;|&nbsp; "
            f"<b>Deterministic Risk Score:</b> {inv.risk_score}/100 &nbsp;|&nbsp; "
            f"<b>Evidence Confidence:</b> {int(inv.evidence_confidence * 100)}% &nbsp;|&nbsp; "
            f"<b>Analyst Verdict:</b> {_safe(inv.analyst_verdict.upper())}",
            styles["body"],
        ),
        Paragraph(_safe(inv.summary), styles["body"]),
    ]

    # Section 1: Observed Facts & Timeline
    story.append(Paragraph("1. Observed Facts (Entities & Event Timeline)", styles["section"]))
    devices_str = ", ".join(str(d.get("fingerprint", "?")) for d in inv.associated_devices) or "None"
    ips_str = ", ".join(
        f"{ip.get('ip')} ({ip.get('country') or '?'})" for ip in inv.associated_ips
    ) or "None"
    story.append(Paragraph(f"<b>Associated Devices:</b> {_safe(devices_str)}", styles["body"]))
    story.append(Paragraph(f"<b>Associated IPs:</b> {_safe(ips_str)}", styles["body"]))

    if inv.event_timeline:
        tl_rows = [["Timestamp (UTC)", "Event Type", "Outcome", "IP", "Resource"]]
        for ev in inv.event_timeline[:25]:
            tl_rows.append(
                [
                    str(ev.get("timestamp", ""))[:19].replace("T", " "),
                    str(ev.get("event_type", "")),
                    str(ev.get("outcome", "")),
                    str(ev.get("ip") or "-"),
                    str(ev.get("resource") or "-"),
                ]
            )
        story.append(_table(tl_rows, [1.45 * inch, 1.3 * inch, 0.85 * inch, 1.3 * inch, 2.2 * inch]))
    else:
        story.append(Paragraph("No normalized timeline events recorded.", styles["body"]))

    # Section 2: Deterministic Detection Results
    story.append(Paragraph("2. Deterministic Detection Results", styles["section"]))
    if inv.triggered_alerts:
        al_rows = [["Rule", "Severity", "Risk", "Confidence", "Reason"]]
        for al in inv.triggered_alerts:
            al_rows.append(
                [
                    str(al.get("rule_id", "")),
                    str(al.get("severity", "")).upper(),
                    str(al.get("risk_score", "")),
                    f"{int(float(al.get('evidence_confidence', 0)) * 100)}%",
                    str(al.get("reason", ""))[:160],
                ]
            )
        story.append(_table(al_rows, [1.4 * inch, 0.75 * inch, 0.55 * inch, 0.75 * inch, 3.65 * inch]))
    else:
        story.append(Paragraph("No deterministic detection rules triggered.", styles["body"]))

    # Section 3: Historical Relationships & Hindsight Memory References
    story.append(
        Paragraph("3. Historical Relationships & Hindsight Memory References", styles["section"])
    )
    if inv.related_incidents:
        for rel in inv.related_incidents:
            story.append(
                Paragraph(
                    f"• [{_safe(rel.get('relationship_type'))} / {_safe(rel.get('evidence_type'))}] "
                    f"{_safe(rel.get('description'))}",
                    styles["body"],
                )
            )
    else:
        story.append(Paragraph("No cross-incident relationships recorded.", styles["body"]))

    if inv.recalled_memories:
        for mem in inv.recalled_memories:
            story.append(
                Paragraph(
                    f"• Memory ({_safe(mem.get('hindsight_bank_id'))} / "
                    f"{_safe(mem.get('memory_category'))} / {_safe(mem.get('direction'))}): "
                    f"{_safe(mem.get('content_text'))}",
                    styles["body"],
                )
            )
    else:
        story.append(Paragraph("No Hindsight memory references attached.", styles["body"]))

    # Section 4: AI-Generated Hypotheses & Recommendations
    story.append(Paragraph("4. AI-Generated Hypotheses & Recommendations", styles["section"]))
    ai_finding = next((f for f in inv.findings if f.finding_type == "ai_hypothesis"), None)
    if ai_finding:
        c = ai_finding.content
        explanations = c.get("possible_explanations") or []
        next_steps = c.get("recommended_next_steps") or []
        uncertainty = c.get("uncertainty") or []
        story.append(
            Paragraph(
                f"<b>Hypotheses:</b> {_safe('; '.join(str(x) for x in explanations) or 'None')}",
                styles["body"],
            )
        )
        story.append(
            Paragraph(
                f"<b>Recommended Next Steps:</b> {_safe('; '.join(str(x) for x in next_steps) or 'None')}",
                styles["body"],
            )
        )
        story.append(
            Paragraph(
                f"<b>Uncertainty:</b> {_safe('; '.join(str(x) for x in uncertainty) or 'None')}",
                styles["body"],
            )
        )
    else:
        story.append(
            Paragraph(
                "Cyber LLM analysis was not executed or was unavailable; report relies on deterministic detection and verified telemetry.",
                styles["body"],
            )
        )

    # Section 5: Analyst-Confirmed Findings & Resolution
    story.append(Paragraph("5. Analyst-Confirmed Findings & Resolution", styles["section"]))
    story.append(
        Paragraph(
            f"<b>Analyst Verdict:</b> {_safe(inv.analyst_verdict)} &nbsp;|&nbsp; "
            f"<b>Notes:</b> {_safe(inv.analyst_notes or 'None')}",
            styles["body"],
        )
    )
    if inv.feedback_entries:
        for fb in inv.feedback_entries:
            story.append(
                Paragraph(
                    f"• Verdict={_safe(fb.verdict)} (Hindsight: {_safe(fb.retention_status)}) — "
                    f"{_safe(fb.correction_notes)}",
                    styles["body"],
                )
            )
    story.append(Spacer(1, 0.15 * inch))

    doc.build(story)
    pdf_bytes = buf.getvalue()
    filename = f"shadowtrace_investigation_{inv.username}_{str(inv.id)[:8]}.pdf"

    await record_audit_event(
        db,
        action="reports.export_investigation_pdf",
        target_type="investigation",
        target_id=str(inv.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={"filename": filename},
    )
    await db.commit()
    return pdf_bytes, filename


async def generate_case_pdf(
    db: AsyncSession,
    *,
    case_id: uuid.UUID,
    actor: User,
    ip_address: str | None = None,
) -> tuple[bytes, str]:
    """Generate a clean, printable PDF case report."""
    case = await get_case_detail(db, case_id=case_id)
    styles = _build_styles()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"ShadowTrace Case {case.case_number}",
    )

    story = [
        Paragraph("SHADOWTRACE // SOC CASE REPORT", styles["brand"]),
        Paragraph(f"{_safe(case.case_number)}: {_safe(case.title)}", styles["title"]),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
            f"Status: {_safe(case.status.upper())} | Severity: {_safe(case.severity.upper())} | "
            f"Priority: {_safe(case.priority.upper())} | Assigned: {_safe(case.assigned_username or 'Unassigned')}",
            styles["meta"],
        ),
        Paragraph("Case Overview", styles["section"]),
        Paragraph(_safe(case.description or "No case description provided."), styles["body"]),
        Paragraph("Attached Investigations", styles["section"]),
    ]

    if case.attached_investigations:
        inv_rows = [["Username", "Title", "Status", "Risk", "Verdict"]]
        for inv in case.attached_investigations:
            inv_rows.append(
                [
                    str(inv.get("username", "")),
                    str(inv.get("title", ""))[:60],
                    str(inv.get("status", "")),
                    str(inv.get("risk_score", "")),
                    str(inv.get("analyst_verdict", "")),
                ]
            )
        story.append(_table(inv_rows, [1.2 * inch, 2.5 * inch, 1.0 * inch, 0.7 * inch, 1.7 * inch]))
    else:
        story.append(Paragraph("No investigations attached.", styles["body"]))

    story.append(Paragraph("Evidence Items", styles["section"]))
    if case.evidence_items:
        for ev in case.evidence_items:
            story.append(
                Paragraph(
                    f"• [{_safe(ev.evidence_type)}] {_safe(ev.summary)}",
                    styles["body"],
                )
            )
    else:
        story.append(Paragraph("No manual evidence items attached.", styles["body"]))

    story.append(Paragraph("Analyst Findings, Remediation & Resolution", styles["section"]))
    story.append(
        Paragraph(
            f"<b>Hypotheses:</b> {_safe('; '.join(case.hypotheses) or 'None')}",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            f"<b>Analyst Findings:</b> {_safe('; '.join(case.analyst_findings) or 'None')}",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            f"<b>Remediation:</b> {_safe(case.remediation_notes or 'None')}",
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            f"<b>Resolution:</b> {_safe(case.resolution_summary or 'Pending')}",
            styles["body"],
        )
    )

    doc.build(story)
    pdf_bytes = buf.getvalue()
    filename = f"shadowtrace_{case.case_number.lower()}.pdf"

    await record_audit_event(
        db,
        action="reports.export_case_pdf",
        target_type="case",
        target_id=str(case.id),
        actor_user_id=actor.id,
        actor_username=actor.username,
        ip_address=ip_address,
        details={"filename": filename, "case_number": case.case_number},
    )
    await db.commit()
    return pdf_bytes, filename

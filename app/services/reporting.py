"""Campaign analytics and PDF/CSV report generation.

Reports contain only aggregate awareness metrics and non-sensitive interaction
data. No credentials, OTPs, cookies or session tokens are ever included.
"""
from __future__ import annotations

import datetime as dt
import io


def _rate(num: int, den: int) -> float:
    return round((num / den) * 100.0, 1) if den else 0.0


def campaign_metrics(campaign) -> dict:
    enr = campaign.enrollments
    total = len(enr)
    sent = sum(1 for e in enr if e.email_status == "sent")
    failed = sum(1 for e in enr if e.email_status == "failed")
    opened = sum(1 for e in enr if e.opened_at)
    completed = sum(1 for e in enr if e.training_completed_at)
    return {
        "participants": total,
        "sent": sent,
        "failed": failed,
        "opened": opened,
        "completed": completed,
        "delivery_rate": _rate(sent, sent + failed),
        "open_rate": _rate(opened, sent),
        "completion_rate": _rate(completed, sent),
        "not_opened": max(0, sent - opened),
    }


def recommendations(m: dict) -> list[str]:
    recs: list[str] = []
    if m["sent"] == 0:
        recs.append("No emails were sent yet — send the campaign to gather results.")
        return recs
    if m["open_rate"] >= 50:
        recs.append("A high share of participants opened the simulation link. Reinforce "
                    "'pause before you click' training and repeat with a varied template.")
    else:
        recs.append("Open rate is relatively low — good awareness, but continue periodic drills.")
    if m["completion_rate"] < 100 and m["opened"] > 0:
        recs.append("Not everyone who opened the link completed the awareness page. Follow up "
                    "with those participants and consider a short mandatory module.")
    if m["failed"] > 0:
        recs.append(f"{m['failed']} email(s) failed to send — review the sender configuration "
                    "and recipient addresses.")
    recs.append("Schedule the next exercise 4–8 weeks out to measure improvement over time.")
    return recs


def build_pdf(campaign) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    )

    m = campaign_metrics(campaign)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"CyberPhish Lab — {campaign.name}",
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("Small", parent=styles["Normal"], fontSize=8, textColor=colors.grey))
    h1 = ParagraphStyle("H1x", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#0f8a5f"))
    story = []

    story.append(Paragraph("CyberPhish Lab — Awareness Report", h1))
    story.append(Paragraph("Cyber Secret Society · Authorized security-awareness training", styles["Small"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"<b>Campaign:</b> {campaign.name}", styles["Normal"]))
    if campaign.description:
        story.append(Paragraph(campaign.description, styles["Normal"]))
    story.append(Paragraph(f"<b>Status:</b> {campaign.status}", styles["Normal"]))
    story.append(Paragraph(
        f"<b>Generated:</b> {dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC", styles["Normal"]))
    story.append(Spacer(1, 8))

    auth = [
        ["Authorization reference", campaign.authorization_reference or "—"],
        ["Authorized by", campaign.authorized_by or "—"],
        ["Scope", campaign.authorized_scope or "—"],
        ["Template", campaign.template.name if campaign.template else "—"],
    ]
    t = Table(auth, colWidths=[55 * mm, 110 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#eef6ff")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6ea")),
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(Paragraph("<b>Authorization</b>", styles["Heading3"]))
    story.append(t)
    story.append(Spacer(1, 10))

    metrics_rows = [
        ["Metric", "Value"],
        ["Participants", str(m["participants"])],
        ["Emails sent", str(m["sent"])],
        ["Delivery failures", str(m["failed"])],
        ["Delivery rate", f"{m['delivery_rate']}%"],
        ["Simulation links opened", str(m["opened"])],
        ["Open rate", f"{m['open_rate']}%"],
        ["Training completed", str(m["completed"])],
        ["Completion rate", f"{m['completion_rate']}%"],
    ]
    mt = Table(metrics_rows, colWidths=[90 * mm, 75 * mm])
    mt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f8a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9d6ea")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f7fb")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(Paragraph("<b>Awareness metrics</b>", styles["Heading3"]))
    story.append(mt)
    story.append(Spacer(1, 10))

    story.append(Paragraph("<b>Recommendations</b>", styles["Heading3"]))
    for r in recommendations(m):
        story.append(Paragraph(f"• {r}", styles["Normal"]))
    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "This report contains only awareness metrics and non-sensitive interaction data. "
        "No passwords, one-time codes, cookies or session tokens are collected or stored by "
        "CyberPhish Lab.", styles["Small"]))

    doc.build(story)
    return buf.getvalue()

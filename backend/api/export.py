"""
Export API - PDF reports and ICS calendar downloads
"""
import json
import logging
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, PlainTextResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.deps import get_current_user
from db.database import get_db
from db.models import User, Roadmap, Schedule, Resume

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/calendar.ics")
async def export_calendar(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Download learning schedule as .ics"""
    result = await db.execute(
        select(Schedule)
        .where(Schedule.user_id == current_user.id)
        .order_by(Schedule.created_at.desc())
        .limit(1)
    )
    schedule = result.scalars().first()

    if not schedule or not schedule.ics_content:
        raise HTTPException(status_code=404, detail="No schedule found. Run the Scheduler Agent first.")

    return PlainTextResponse(
        content=schedule.ics_content,
        headers={
            "Content-Disposition": "attachment; filename=career_schedule.ics",
            "Content-Type": "text/calendar; charset=utf-8",
        },
    )


@router.get("/roadmap/pdf")
async def export_roadmap_pdf(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export roadmap as PDF"""
    rd_result = await db.execute(
        select(Roadmap)
        .where(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.created_at.desc())
        .limit(1)
    )
    roadmap = rd_result.scalars().first()

    if not roadmap:
        raise HTTPException(status_code=404, detail="No roadmap found")

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
        from reportlab.lib.enums import TA_CENTER

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.75*inch, bottomMargin=0.75*inch)
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle('T', parent=styles['Heading1'], fontSize=22,
            textColor=colors.HexColor('#6366f1'), alignment=TA_CENTER, spaceAfter=16)
        h2_style = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=15,
            textColor=colors.HexColor('#4f46e5'), spaceBefore=14, spaceAfter=6)
        h3_style = ParagraphStyle('H3', parent=styles['Heading3'], fontSize=12,
            textColor=colors.HexColor('#6366f1'), spaceBefore=10, spaceAfter=4)
        body_style = styles['Normal']
        body_style.fontSize = 11
        body_style.leading = 16
        list_style = ParagraphStyle('List', parent=body_style, leftIndent=12, spaceBefore=2, spaceAfter=2)

        def _clean_list(items):
            cleaned = []
            if isinstance(items, str):
                items = [items]
            for item in items or []:
                if item is None:
                    continue
                text = item.strip() if isinstance(item, str) else str(item).strip()
                if text:
                    cleaned.append(text)
            return cleaned

        content_data = json.loads(roadmap.content_json)
        roadmap_data = content_data.get("roadmap", {})

        story = []
        story.append(Paragraph("Career Learning Roadmap", title_style))
        story.append(Paragraph(f"For: {current_user.name}", styles['Normal']))
        story.append(Paragraph(f"Target: {roadmap.target_role} · {roadmap.weeks} weeks", styles['Normal']))
        story.append(Spacer(1, 16))
        story.append(HRFlowable(width="100%", color=colors.HexColor('#6366f1')))
        story.append(Spacer(1, 12))

        if roadmap_data.get("overview"):
            story.append(Paragraph("Overview", h2_style))
            story.append(Paragraph(roadmap_data["overview"], body_style))

        for phase in roadmap_data.get("phases", []):
            story.append(Paragraph(f"Phase {phase.get('phase')}: {phase.get('title')}", h2_style))
            story.append(Paragraph(f"Weeks: {phase.get('weeks')} | {phase.get('focus', '')}", body_style))
            goals = _clean_list(phase.get("goals", []))
            if goals:
                story.append(Paragraph("Goals", h3_style))
                for goal in goals:
                    story.append(Paragraph(f"• {goal}", list_style))

            weekly_tasks = phase.get("weekly_tasks", []) or []
            if weekly_tasks:
                story.append(Paragraph("Weekly Tasks", h3_style))
                for week in weekly_tasks:
                    week_num = week.get("week")
                    theme = week.get("theme") or ""
                    title = f"Week {week_num}" if week_num is not None else "Week"
                    if theme:
                        title += f": {theme}"
                    story.append(Paragraph(title, body_style))
                    tasks = _clean_list(week.get("tasks", []))
                    for task in tasks:
                        story.append(Paragraph(f"- {task}", list_style))
                    resources = week.get("resources", []) or []
                    res_items = []
                    for res in resources:
                        if not res:
                            continue
                        if isinstance(res, str):
                            text = res.strip()
                        else:
                            title = (res.get("title") or res.get("name") or "").strip()
                            url = (res.get("url") or res.get("link") or "").strip()
                            text = f"{title} — {url}" if title and url else title or url
                        if text:
                            res_items.append(text)
                    if res_items:
                        story.append(Paragraph("Resources", h3_style))
                        for res in res_items:
                            story.append(Paragraph(f"• {res}", list_style))
            story.append(Spacer(1, 8))

        doc.build(story)
        buffer.seek(0)
        return StreamingResponse(
            buffer, media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=roadmap_{current_user.name}.pdf"},
        )

    except ImportError:
        return PlainTextResponse(
            content=json.dumps(json.loads(roadmap.content_json), indent=2),
            headers={"Content-Disposition": "attachment; filename=roadmap.json"},
        )

"""
SCHEDULER AGENT
- Creates weekly study schedules with .ics export
- Full static fallback when LLM unavailable
"""
import logging
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _build_static_schedule(
    skill_gaps: List[str],
    hours_per_week: int,
    weeks: int,
) -> Dict[str, Any]:
    """Template schedule when LLM is unavailable"""
    gaps = skill_gaps[:4] if skill_gaps else ["Core Skills", "Project Building", "Interview Prep", "Portfolio"]
    daily_mins = int((hours_per_week / 6) * 60)  # spread over 6 days

    daily_breakdown = {
        "Monday":    {"topic": gaps[0] if gaps else "Core Skills", "duration_minutes": daily_mins, "activity": "video"},
        "Tuesday":   {"topic": gaps[0] if gaps else "Core Skills", "duration_minutes": daily_mins, "activity": "coding"},
        "Wednesday": {"topic": gaps[1] if len(gaps) > 1 else "Practice", "duration_minutes": daily_mins, "activity": "coding"},
        "Thursday":  {"topic": gaps[1] if len(gaps) > 1 else "Practice", "duration_minutes": daily_mins, "activity": "project"},
        "Friday":    {"topic": gaps[2] if len(gaps) > 2 else "Review", "duration_minutes": int(daily_mins * 0.75), "activity": "reading"},
        "Saturday":  {"topic": "Project Work", "duration_minutes": daily_mins * 2, "activity": "project"},
        "Sunday":    {"topic": "Weekly Review & Rest", "duration_minutes": 30, "activity": "review"},
    }

    weekly_themes = []
    for w in range(1, weeks + 1):
        phase = ((w - 1) * 3) // weeks  # 0, 1, or 2
        themes = ["Foundation", "Intermediate", "Advanced & Interview Prep"]
        focus_idx = (w - 1) % len(gaps)
        weekly_themes.append({
            "week": w,
            "theme": f"{themes[phase]}: {gaps[focus_idx]}",
            "focus_skill": gaps[focus_idx],
            "deliverable": f"Week {w} mini-project or exercise",
        })

    return {
        "schedule_title": f"{weeks}-Week Learning Schedule ({hours_per_week}h/week)",
        "total_weeks": weeks,
        "hours_per_week": hours_per_week,
        "daily_breakdown": daily_breakdown,
        "weekly_themes": weekly_themes,
        "weekly_daily_breakdown": {},
        "all_day": False,
        "study_tips": [
            "Use the Pomodoro technique: 25 min focus, 5 min break",
            "Code every single day, even if just for 20 minutes",
            "Build projects as early as possible — don't just watch tutorials",
            "Join communities: Discord servers, Reddit r/learnprogramming",
            "Track your progress in a learning journal",
        ],
        "accountability_checkpoints": [
            {"week": max(1, weeks // 3), "checkpoint": "Review progress and adjust pace if needed"},
            {"week": max(2, (weeks * 2) // 3), "checkpoint": "At least one project should be in progress"},
            {"week": weeks, "checkpoint": "Portfolio complete and job applications started"},
        ],
        "source": "template_fallback",
    }


def _build_weekly_daily_breakdown(
    week_map: Dict[int, Dict[str, Any]],
    hours_per_week: int,
    weeks: int,
) -> Dict[int, Dict[str, Dict[str, Any]]]:
    daily_mins = int((hours_per_week / 6) * 60)
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekly_breakdown: Dict[int, Dict[str, Dict[str, Any]]] = {}

    for week_num in range(1, weeks + 1):
        wk = week_map.get(week_num, {})
        theme = wk.get("theme") or wk.get("focus_skill") or f"Week {week_num}"
        tasks = [t for t in (wk.get("tasks") or []) if isinstance(t, str) and t.strip()]
        if not tasks:
            tasks = [theme]

        topics = tasks[:6]
        while len(topics) < 6:
            topics.append(f"Practice: {theme}")

        breakdown: Dict[str, Dict[str, Any]] = {}
        for i, day in enumerate(day_names):
            if day == "Sunday":
                breakdown[day] = {
                    "topic": "Review & plan",
                    "duration_minutes": 30,
                    "activity": "review",
                }
                continue
            activity = "study"
            if day == "Saturday" and wk.get("project"):
                activity = "project"
            breakdown[day] = {
                "topic": topics[i] if i < len(topics) else theme,
                "duration_minutes": daily_mins,
                "activity": activity,
            }

        weekly_breakdown[week_num] = breakdown

    return weekly_breakdown


def generate_ics_calendar(schedule: Dict[str, Any], start_date: Optional[datetime] = None) -> str:
    """Generate .ics calendar file compatible with Google Calendar, Outlook, Apple Calendar"""
    if not start_date:
        start_date = datetime.now()
        days_until_monday = (7 - start_date.weekday()) % 7
        start_date = start_date + timedelta(days=days_until_monday)
        start_date = start_date.replace(hour=8, minute=0, second=0, microsecond=0)

    day_offsets = {
        "Monday": 0, "Tuesday": 1, "Wednesday": 2,
        "Thursday": 3, "Friday": 4, "Saturday": 5, "Sunday": 6,
    }

    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Career Ecosystem//Schedule//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]

    daily_breakdown = schedule.get("daily_breakdown", {})
    weekly_daily = schedule.get("weekly_daily_breakdown", {})
    total_weeks = schedule.get("total_weeks", 12)
    weekly_themes = {w["week"]: w for w in schedule.get("weekly_themes", [])}
    all_day = bool(schedule.get("all_day"))

    for week_num in range(1, total_weeks + 1):
        week_start = start_date + timedelta(weeks=week_num - 1)
        theme = weekly_themes.get(week_num, {}).get("theme", f"Week {week_num}")

        week_breakdown = weekly_daily.get(week_num) or daily_breakdown
        for day_name, day_info in week_breakdown.items():
            offset = day_offsets.get(day_name, 0)
            event_date = week_start + timedelta(days=offset)
            duration_mins = day_info.get("duration_minutes", 60)
            topic = day_info.get("topic", "Study Session")
            activity = day_info.get("activity", "study")

            if all_day:
                dtstart = event_date.strftime("%Y%m%d")
                dtend = (event_date + timedelta(days=1)).strftime("%Y%m%d")
            else:
                dtstart = event_date.strftime("%Y%m%dT090000")
                end_time = event_date + timedelta(minutes=duration_mins)
                dtend = end_time.strftime("%Y%m%dT%H%M%S")
            uid = str(uuid.uuid4())
            now_str = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

            ics_lines += [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{now_str}",
                f"DTSTART{';VALUE=DATE' if all_day else ''}:{dtstart}",
                f"DTEND{';VALUE=DATE' if all_day else ''}:{dtend}",
                f"SUMMARY:Study: {topic}",
                f"DESCRIPTION:Week {week_num} - {theme}\\nActivity: {activity}\\nDuration: {duration_mins} mins",
                "CATEGORIES:Career Learning",
                "END:VEVENT",
            ]

    ics_lines.append("END:VCALENDAR")
    return "\r\n".join(ics_lines)


async def run_scheduler_agent(
    skill_gaps: List[str],
    hours_per_week: int = 10,
    weeks: int = 12,
    roadmap_phases: Optional[List[Dict]] = None,
) -> Dict[str, Any]:
    """Main scheduler entrypoint — LLM with full static fallback"""
    logger.info("Scheduler agent starting...")

    schedule = None

    try:
        from services.llm_service import chat_completion_json
        schedule = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Expert productivity coach. Respond with valid JSON only."},
                {"role": "user", "content": f"""Create a {weeks}-week study schedule.
SKILLS TO LEARN: {', '.join(skill_gaps[:10])}
AVAILABLE TIME: {hours_per_week} hours per week

Return JSON with keys:
- schedule_title (string)
- total_weeks (int)
- hours_per_week (int)
- daily_breakdown (object with day names as keys, each has topic, duration_minutes, activity)
- weekly_themes (array of {{week, theme, focus_skill, deliverable}})
- study_tips (array of strings)
- accountability_checkpoints (array of {{week, checkpoint}})"""},
            ],
            temperature=0.4,
        )
        if not (schedule and schedule.get("daily_breakdown")):
            schedule = None
        else:
            logger.info("Scheduler LLM call succeeded")
    except Exception as e:
        logger.warning(f"Scheduler LLM failed ({e}), using template")

    if not schedule:
        schedule = _build_static_schedule(skill_gaps, hours_per_week, weeks)

    if roadmap_phases:
        week_map: Dict[int, Dict[str, Any]] = {}
        for phase in roadmap_phases:
            for wk in phase.get("weekly_tasks", []) or []:
                week_num = wk.get("week")
                if isinstance(week_num, int):
                    week_map[week_num] = wk
        schedule["weekly_daily_breakdown"] = _build_weekly_daily_breakdown(week_map, hours_per_week, weeks)
        schedule["all_day"] = True

    ics_content = generate_ics_calendar(schedule)

    logger.info("Scheduler agent completed")
    return {"schedule": schedule, "ics_content": ics_content}

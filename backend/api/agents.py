"""
Agents API - LangGraph pipeline ONLY.
Individual agents removed per requirements.

  POST /agents/pipeline      → full LangGraph run (profile→gap→strategy→schedule)
  POST /agents/select-role   → user chose suggested role → gap→strategy→schedule
  GET  /agents/runs
  GET  /agents/roadmap/latest
  GET  /agents/schedule/latest
"""
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.deps import get_current_user
from db.database import get_db
from db.models import AgentRun, Resume, SkillProfile, Roadmap, Schedule, User
from db.schemas import AgentRunOut

router = APIRouter()
logger = logging.getLogger(__name__)


# ── helpers ───────────────────────────────────────────────────────────────────

async def _get_resume(user: User, db: AsyncSession):
    res = await db.execute(
        select(Resume).where(Resume.user_id == user.id)
        .order_by(Resume.created_at.desc()).limit(1)
    )
    return res.scalars().first()


async def _upsert_skill_profile(db, user, result: Dict, target_role: str, all_skills: List[str]):
    """
    Upsert SkillProfile.
    'all_skills' is passed explicitly because the graph may not return it
    when running the with_role sub-graph.
    """
    res = await db.execute(select(SkillProfile).where(SkillProfile.user_id == user.id))
    sp = res.scalars().first()
    if not sp:
        sp = SkillProfile(user_id=user.id)
        db.add(sp)

    gap = result.get("gap_analysis", {})

    # Use passed-in all_skills if the result set is empty
    skills_to_save = result.get("all_skills") or all_skills or []

    sp.skills_json          = json.dumps(skills_to_save)
    sp.skill_gaps_json      = json.dumps(gap.get("skill_gaps", []))
    sp.trending_skills_json = json.dumps({
        "gaps_source":   gap.get("gaps_source"),
        "fallback_used": bool(gap.get("fallback_used")),
        "target_role":   target_role,
    })
    gh = result.get("github_data") or {}
    if gh:
        sp.github_repos_json     = json.dumps(gh.get("repos", []))
        sp.github_languages_json = json.dumps(gh.get("languages", {}))
    sp.target_role = target_role
    logger.info(f"[agents] skill_profile saved: {len(skills_to_save)} skills, {len(gap.get('skill_gaps', []))} gaps")


def _save_roadmap_schedule(db, user, result: Dict, target_role: str, weeks: int):
    roadmap_data = result.get("roadmap") or {}
    if roadmap_data:
        db.add(Roadmap(
            user_id=user.id,
            title=roadmap_data.get("title", f"{weeks}-Week Roadmap for {target_role}"),
            content_json=json.dumps({
                "roadmap":        roadmap_data,
                "projects":       result.get("projects", {}),
                "certifications": result.get("certifications", {}),
            }),
            target_role=target_role,
            weeks=weeks,
        ))
        logger.info(f"[agents] roadmap saved for '{target_role}'")

    schedule_data = result.get("schedule") or {}
    if schedule_data:
        db.add(Schedule(
            user_id=user.id,
            title=schedule_data.get("schedule_title", f"{weeks}-Week Schedule"),
            schedule_json=json.dumps(schedule_data),
            ics_content=result.get("ics_content") or "",
        ))
        logger.info("[agents] schedule saved")


# ── POST /pipeline ────────────────────────────────────────────────────────────

class PipelineRequest(BaseModel):
    target_role: Optional[str] = ""
    weeks: int = 12
    hours_per_week: int = 10


@router.post("/pipeline")
async def run_pipeline(
    req: PipelineRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Full LangGraph career pipeline.
    - No target_role → profile + suggest (returns needs_role_selection)
    - With target_role → profile + gap + strategy + schedule
    """
    resume = await _get_resume(current_user, db)
    if not resume:
        raise HTTPException(400, "Please upload a resume first")

    # caller may pass a role; fall back to profile-page goal
    target_role = (req.target_role or current_user.career_goal or "").strip()

    run = AgentRun(
        user_id=current_user.id, agent_name="career_pipeline", status="running",
        input_data=json.dumps({"target_role": target_role, "weeks": req.weeks}),
    )
    db.add(run); await db.flush()
    start = time.time()

    try:
        from agents.career_graph import run_career_graph
        result = await run_career_graph(
            resume_text=resume.extracted_text or "",
            github_username=current_user.github_username or "",
            target_role=target_role,
            user_name=current_user.name,
            weeks=req.weeks,
            hours_per_week=req.hours_per_week,
        )

        if result.get("needs_role_selection"):
            run.status = "completed"
            run.output_data = json.dumps({"needs_role_selection": True})
            run.duration_seconds = time.time() - start
            run.completed_at = datetime.utcnow()
            await db.flush()

            # Save skills even without a role chosen yet
            await _upsert_skill_profile(db, current_user, result, "", result.get("all_skills", []))
            await db.flush()

            return {
                "status": "needs_role_selection",
                "suggested_roles": result.get("suggested_roles", []),
                "all_skills": result.get("all_skills", []),
            }

        # Full run complete
        all_skills = result.get("all_skills", [])
        await _upsert_skill_profile(db, current_user, result, target_role, all_skills)
        _save_roadmap_schedule(db, current_user, result, target_role, req.weeks)
        await db.flush()

        run.status = "completed"
        run.output_data = json.dumps({"target_role": target_role})
        run.duration_seconds = time.time() - start
        run.completed_at = datetime.utcnow()
        await db.flush()

        logger.info(f"[pipeline] done for '{target_role}' in {time.time()-start:.1f}s")
        return {
            "status": "completed",
            "target_role": target_role,
            "skill_gaps": result.get("gap_analysis", {}).get("skill_gaps", []),
            "roadmap":    result.get("roadmap", {}),
            "projects":   result.get("projects", {}),
            "certifications": result.get("certifications", {}),
        }

    except Exception as e:
        run.status = "failed"; run.error_message = str(e)
        run.completed_at = datetime.utcnow(); await db.flush()
        logger.error(f"[pipeline] failed: {e}")
        raise HTTPException(500, f"Pipeline failed: {e}")


# ── POST /select-role ─────────────────────────────────────────────────────────

class SelectRoleRequest(BaseModel):
    role: str
    all_skills: List[str] = []
    resume_data: Optional[Dict] = None
    github_data: Optional[Dict] = None
    weeks: int = 12
    hours_per_week: int = 10


@router.post("/select-role")
async def select_role(
    req: SelectRoleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    User picked one of the suggested roles.
    Runs gap→strategy→schedule via LangGraph.
    Saves the chosen role as career_goal.
    """
    if not req.role:
        raise HTTPException(400, "role is required")

    # If no skills were passed, try loading from the existing skill profile
    all_skills = req.all_skills
    if not all_skills:
        sp_res = await db.execute(select(SkillProfile).where(SkillProfile.user_id == current_user.id))
        sp = sp_res.scalars().first()
        if sp and sp.skills_json:
            try:
                all_skills = json.loads(sp.skills_json)
            except Exception:
                all_skills = []

    # If still no skills, try loading from latest resume
    if not all_skills:
        resume = await _get_resume(current_user, db)
        if resume and resume.skills_json:
            try:
                all_skills = json.loads(resume.skills_json)
            except Exception:
                all_skills = []

    current_user.career_goal = req.role
    await db.flush()

    run = AgentRun(
        user_id=current_user.id, agent_name="career_pipeline", status="running",
        input_data=json.dumps({"target_role": req.role, "weeks": req.weeks}),
    )
    db.add(run); await db.flush()
    start = time.time()

    try:
        from agents.career_graph import run_career_graph_with_role
        result = await run_career_graph_with_role(
            target_role=req.role,
            all_skills=all_skills,
            user_name=current_user.name,
            weeks=req.weeks,
            hours_per_week=req.hours_per_week,
            resume_data=req.resume_data,
            github_data=req.github_data,
        )

        # Explicitly pass all_skills so skill_profile is not saved with []
        await _upsert_skill_profile(db, current_user, result, req.role, all_skills)
        _save_roadmap_schedule(db, current_user, result, req.role, req.weeks)
        await db.flush()

        run.status = "completed"
        run.output_data = json.dumps({"target_role": req.role})
        run.duration_seconds = time.time() - start
        run.completed_at = datetime.utcnow()
        await db.flush()

        logger.info(f"[select-role] '{req.role}' done in {time.time()-start:.1f}s, skills={len(all_skills)}")
        return {
            "status": "completed",
            "target_role": req.role,
            "skill_gaps": result.get("gap_analysis", {}).get("skill_gaps", []),
            "roadmap":    result.get("roadmap", {}),
            "projects":   result.get("projects", {}),
            "certifications": result.get("certifications", {}),
        }

    except Exception as e:
        run.status = "failed"; run.error_message = str(e)
        run.completed_at = datetime.utcnow(); await db.flush()
        logger.error(f"[select-role] failed: {e}")
        raise HTTPException(500, f"Role selection failed: {e}")


# ── GET endpoints ─────────────────────────────────────────────────────────────

@router.get("/runs", response_model=list[AgentRunOut])
async def get_runs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(AgentRun).where(AgentRun.user_id == current_user.id)
        .order_by(AgentRun.created_at.desc()).limit(50)
    )
    return [AgentRunOut.model_validate(r) for r in res.scalars().all()]


@router.get("/roadmap/latest")
async def get_latest_roadmap(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Roadmap).where(Roadmap.user_id == current_user.id)
        .order_by(Roadmap.created_at.desc()).limit(1)
    )
    roadmap = res.scalars().first()
    if not roadmap:
        raise HTTPException(404, "No roadmap found. Run the Career Pipeline first.")
    content = {}
    try:
        content = json.loads(roadmap.content_json)
    except Exception:
        pass
    return {
        "id": roadmap.id,
        "title": roadmap.title,
        "content": content,
        "target_role": roadmap.target_role,
        "weeks": roadmap.weeks,
        "created_at": roadmap.created_at.isoformat(),
    }


@router.get("/schedule/latest")
async def get_latest_schedule(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Schedule).where(Schedule.user_id == current_user.id)
        .order_by(Schedule.created_at.desc()).limit(1)
    )
    schedule = res.scalars().first()
    if not schedule:
        raise HTTPException(404, "No schedule found.")
    schedule_data = {}
    try:
        schedule_data = json.loads(schedule.schedule_json)
    except Exception:
        pass
    return {
        "id": schedule.id,
        "title": schedule.title,
        "schedule": schedule_data,
        "has_ics": bool(schedule.ics_content),
        "created_at": schedule.created_at.isoformat(),
    }

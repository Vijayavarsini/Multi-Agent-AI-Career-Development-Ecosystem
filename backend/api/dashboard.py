"""
Dashboard API
- Skills/gaps reflect CURRENT career_goal
- suggested_roles ONLY returned when career_goal is empty/unset
"""
import json
import logging
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from api.deps import get_current_user
from db.database import get_db
from db.models import User, Resume, SkillProfile, AgentRun, Roadmap
from db.schemas import DashboardData, UserOut, AgentRunOut, SkillRadarPoint, RoleSuggestion

router = APIRouter()
logger = logging.getLogger(__name__)


def _static_suggestions(skill_set):
    out = []
    if any(s in skill_set for s in ["tensorflow", "pytorch", "machine learning", "deep learning", "scikit-learn"]):
        out.append({"role": "ML/AI Engineer",         "description": "Build, train, and deploy ML models at scale.",            "match_percentage": 88})
    if any(s in skill_set for s in ["langchain", "openai", "rag", "llm", "hugging face"]):
        out.append({"role": "Generative AI Engineer", "description": "Design LLM apps, RAG pipelines, and AI products.",        "match_percentage": 85})
    if any(s in skill_set for s in ["pandas", "numpy", "statistics", "data science", "tableau"]):
        out.append({"role": "Data Scientist",          "description": "Analyze data and build predictive models.",               "match_percentage": 82})
    if any(s in skill_set for s in ["react", "javascript", "typescript", "vue", "angular"]):
        out.append({"role": "Frontend Developer",      "description": "Build responsive UIs with modern JS frameworks.",         "match_percentage": 80})
    if any(s in skill_set for s in ["fastapi", "django", "flask", "node.js", "postgresql"]):
        out.append({"role": "Backend Developer",       "description": "Design scalable APIs and server-side systems.",           "match_percentage": 78})
    if any(s in skill_set for s in ["docker", "kubernetes", "aws", "terraform", "linux"]):
        out.append({"role": "DevOps / Cloud Engineer", "description": "Automate infra, CI/CD, and cloud deployments.",           "match_percentage": 80})
    if not out:
        out = [{"role": "Software Engineer",           "description": "General-purpose software development.",                   "match_percentage": 70}]
    return out[:3]


@router.get("/", response_model=DashboardData)
async def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # ── Resume ────────────────────────────────────────────────────────────────
    res_result = await db.execute(
        select(Resume).where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc()).limit(1)
    )
    resume = res_result.scalars().first()

    # ── Skill profile ─────────────────────────────────────────────────────────
    sp_result = await db.execute(select(SkillProfile).where(SkillProfile.user_id == current_user.id))
    skill_profile = sp_result.scalars().first()

    current_goal  = (current_user.career_goal or "").strip()
    profiled_role = (skill_profile.target_role or "").strip() if skill_profile else ""

    role_is_stale = (
        current_goal and profiled_role and
        current_goal.lower() != profiled_role.lower()
    )

    # ── Skills ────────────────────────────────────────────────────────────────
    # Priority: skill_profile → resume.skills_json → resume.skills list
    if skill_profile and skill_profile.skills_json:
        try:
            current_skills = json.loads(skill_profile.skills_json)
        except Exception:
            current_skills = []
    elif resume and resume.skills_json:
        try:
            current_skills = json.loads(resume.skills_json)
        except Exception:
            current_skills = resume.skills if resume else []
    elif resume:
        current_skills = resume.skills or []
    else:
        current_skills = []

    # ── Gaps ──────────────────────────────────────────────────────────────────
    if skill_profile and skill_profile.skill_gaps_json:
        try:
            current_gaps = json.loads(skill_profile.skill_gaps_json)
        except Exception:
            current_gaps = []
    else:
        current_gaps = []

    gap_meta = {}
    if skill_profile and skill_profile.trending_skills_json:
        try:
            gap_meta = json.loads(skill_profile.trending_skills_json)
        except Exception:
            gap_meta = {}

    # ── Recent runs ───────────────────────────────────────────────────────────
    runs_result = await db.execute(
        select(AgentRun).where(AgentRun.user_id == current_user.id)
        .order_by(AgentRun.created_at.desc()).limit(10)
    )
    recent_runs = runs_result.scalars().all()

    # ── Roadmap count ─────────────────────────────────────────────────────────
    roadmap_count = (await db.execute(
        select(func.count(Roadmap.id)).where(Roadmap.user_id == current_user.id)
    )).scalar() or 0

    # ── Skill radar ───────────────────────────────────────────────────────────
    skill_radar = []
    experience_text = ""
    if resume:
        experience_text = " ".join([e.get("description", "") for e in (resume.experience or [])]).lower()
    for skill in current_skills[:8]:
        level = 65 + (20 if skill.lower() in experience_text else 0)
        skill_radar.append(SkillRadarPoint(skill=skill, level=min(level, 95)))

    # ── Readiness ─────────────────────────────────────────────────────────────
    readiness = 0
    if current_skills:         readiness += 30
    if current_user.github_username: readiness += 10
    if current_skills and current_gaps is not None:
        total = len(current_gaps) + len(current_skills)
        readiness += int((1 - len(current_gaps) / max(total, 1)) * 25)
    if roadmap_count > 0:      readiness += 35
    readiness = min(readiness, 100)

    github_repos = 0
    if skill_profile and skill_profile.github_repos_json:
        try:
            github_repos = len(json.loads(skill_profile.github_repos_json))
        except Exception:
            github_repos = 0

    logger.info(
        f"Dashboard [{current_user.name}]: {len(current_skills)} skills, "
        f"{len(current_gaps)} gaps, role='{current_goal}', stale={role_is_stale}, readiness={readiness}%"
    )

    # ── Role suggestions: ONLY when no career_goal is set ────────────────────
    suggested_roles = None
    no_goal = not current_goal or current_goal.lower() in ("none", "set goal", "not set", "")
    if no_goal and current_skills:
        skill_set = {s.lower() for s in current_skills}
        raw = _static_suggestions(skill_set)
        suggested_roles = [
            RoleSuggestion(role=r["role"], description=r["description"], match_percentage=r["match_percentage"])
            for r in raw
        ]

    return DashboardData(
        user=UserOut.model_validate(current_user),
        total_skills=len(current_skills),
        skill_gaps=current_gaps[:10],
        recent_agent_runs=[AgentRunOut.model_validate(r) for r in recent_runs],
        skill_radar=skill_radar,
        career_goal=current_user.career_goal,
        github_repos_count=github_repos,
        roadmap_progress=readiness,
        suggested_roles=suggested_roles,   # None when goal is set
        gaps_target_role=gap_meta.get("target_role") or profiled_role or current_goal,
        gaps_source=gap_meta.get("gaps_source"),
        gaps_fallback_used=bool(gap_meta.get("fallback_used")),
    )

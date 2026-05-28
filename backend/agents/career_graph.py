"""
CAREER GRAPH - LangGraph pipeline

Node names: n_{verb}  — MUST NOT match any CareerState field name.
State fields: noun-only names.

Flow (full run):
  n_profile → [route] → n_suggest → END  (needs_role_selection=True)
                      → n_gap → n_strategy → n_schedule → END

Flow (role already chosen):
  n_gap → n_strategy → n_schedule → END
"""
import json
import logging
from typing import Any, Dict, List, Optional, TypedDict

logger = logging.getLogger(__name__)


# ── State ─────────────────────────────────────────────────────────────────────
class CareerState(TypedDict, total=False):
    # inputs
    resume_text: str
    github_username: str
    target_role: str
    user_name: str
    weeks: int
    hours_per_week: int

    # from n_profile
    resume_data: Dict[str, Any]
    github_data: Dict[str, Any]
    all_skills: List[str]          # persisted across both pipeline paths

    # from n_suggest
    suggested_roles: List[Dict[str, Any]]
    needs_role_selection: bool

    # from n_gap
    gap_result: Dict[str, Any]

    # from n_strategy
    roadmap_result: Dict[str, Any]
    projects_result: Dict[str, Any]
    certs_result: Dict[str, Any]

    # from n_schedule
    schedule_result: Dict[str, Any]
    schedule_ics: str

    # error
    pipeline_error: Optional[str]


# ── Nodes ─────────────────────────────────────────────────────────────────────

async def n_profile(state: CareerState) -> CareerState:
    logger.info("[graph] n_profile starting")
    try:
        from agents.profiler_agent import extract_resume_data, analyze_github
        resume_data = await extract_resume_data(state.get("resume_text", ""))
        github_data: Dict[str, Any] = {}
        if state.get("github_username"):
            github_data = await analyze_github(state["github_username"])
        all_skills = list(set(
            resume_data.get("skills", []) +
            github_data.get("skills_from_github", [])
        ))
        logger.info(f"[graph] n_profile → {len(all_skills)} skills")
        return {**state, "resume_data": resume_data, "github_data": github_data, "all_skills": all_skills}
    except Exception as e:
        logger.error(f"[graph] n_profile failed: {e}")
        return {**state, "pipeline_error": str(e), "all_skills": state.get("all_skills", []),
                "resume_data": state.get("resume_data", {}), "github_data": state.get("github_data", {})}


async def n_suggest(state: CareerState) -> CareerState:
    logger.info("[graph] n_suggest starting")
    all_skills = state.get("all_skills", [])
    suggested = []
    try:
        from agents.profiler_agent import detect_skill_gaps
        result = await detect_skill_gaps(user_skills=all_skills, target_role="")
        suggested = result.get("suggested_roles", [])
    except Exception as e:
        logger.warning(f"[graph] n_suggest LLM failed: {e}")

    if not suggested:
        suggested = _static_suggestions(all_skills)

    logger.info(f"[graph] n_suggest → {len(suggested)} roles")
    return {**state, "suggested_roles": suggested[:3], "needs_role_selection": True}


async def n_gap(state: CareerState) -> CareerState:
    logger.info(f"[graph] n_gap for role: {state.get('target_role')}")
    try:
        from agents.profiler_agent import detect_skill_gaps
        # Use all available skills — both from resume and from the passed-in list
        resume_skills = state.get("resume_data", {}).get("skills", [])
        all_skills    = state.get("all_skills", [])
        combined      = list(set(resume_skills + all_skills))
        github_skills = state.get("github_data", {}).get("skills_from_github", [])
        gap_data = await detect_skill_gaps(
            user_skills=combined,
            target_role=state.get("target_role", ""),
            github_skills=github_skills,
            resume_text=state.get("resume_text", ""),
        )
        return {**state, "gap_result": gap_data}
    except Exception as e:
        logger.error(f"[graph] n_gap failed: {e}")
        return {**state, "gap_result": {"skill_gaps": [], "required_skills": []}, "pipeline_error": str(e)}


async def n_strategy(state: CareerState) -> CareerState:
    logger.info("[graph] n_strategy starting")
    try:
        from agents.strategist_agent import run_strategist_agent
        gap_data = state.get("gap_result", {})
        result = await run_strategist_agent(
            user_name=state.get("user_name", "User"),
            target_role=state.get("target_role", "Software Engineer"),
            current_skills=state.get("all_skills", []),
            skill_gaps=gap_data.get("skill_gaps", []),
            gap_meta=gap_data,
            seniority_level=state.get("resume_data", {}).get("seniority_level", "junior"),
            weeks=state.get("weeks", 12),
        )
        return {
            **state,
            "roadmap_result":   result.get("roadmap", {}),
            "projects_result":  result.get("projects", {}),
            "certs_result":     result.get("certifications", {}),
        }
    except Exception as e:
        logger.error(f"[graph] n_strategy failed: {e}")
        return {**state, "roadmap_result": {}, "projects_result": {}, "certs_result": {}, "pipeline_error": str(e)}


async def n_schedule(state: CareerState) -> CareerState:
    logger.info("[graph] n_schedule starting")
    try:
        from agents.scheduler_agent import run_scheduler_agent
        gap_data = state.get("gap_result", {})
        result = await run_scheduler_agent(
            skill_gaps=gap_data.get("skill_gaps", []),
            hours_per_week=state.get("hours_per_week", 10),
            weeks=state.get("weeks", 12),
            roadmap_phases=state.get("roadmap_result", {}).get("phases", []),
        )
        return {
            **state,
            "schedule_result": result.get("schedule", {}),
            "schedule_ics": result.get("ics_content", ""),
        }
    except Exception as e:
        logger.warning(f"[graph] n_schedule skipped: {e}")
        return {**state, "schedule_result": {}}


# ── Static role suggestions fallback ─────────────────────────────────────────
def _static_suggestions(skills: List[str]) -> List[Dict]:
    s = {x.lower() for x in skills}
    out: List[Dict] = []
    if any(x in s for x in ["tensorflow", "pytorch", "machine learning", "deep learning", "scikit-learn"]):
        out.append({"role": "ML/AI Engineer",         "description": "Build, train, and deploy machine learning models and AI-powered systems at scale.", "match_percentage": 88})
    if any(x in s for x in ["langchain", "openai", "rag", "llm", "hugging face", "chromadb"]):
        out.append({"role": "Generative AI Engineer", "description": "Design LLM-powered applications, RAG pipelines, and conversational AI products.", "match_percentage": 85})
    if any(x in s for x in ["pandas", "numpy", "statistics", "data science", "tableau", "power bi"]):
        out.append({"role": "Data Scientist",          "description": "Analyze complex datasets and build predictive models to drive business decisions.", "match_percentage": 82})
    if any(x in s for x in ["react", "javascript", "typescript", "vue", "angular"]):
        out.append({"role": "Frontend Developer",      "description": "Build responsive, performant web interfaces using modern JS frameworks.", "match_percentage": 80})
    if any(x in s for x in ["fastapi", "django", "flask", "node.js", "spring", "postgresql"]):
        out.append({"role": "Backend Developer",       "description": "Design scalable APIs and server-side systems powering modern applications.", "match_percentage": 78})
    if any(x in s for x in ["docker", "kubernetes", "aws", "terraform", "ci/cd", "linux"]):
        out.append({"role": "DevOps / Cloud Engineer", "description": "Automate infrastructure, CI/CD pipelines, and cloud deployments.", "match_percentage": 80})
    if not out:
        out = [{"role": "Software Engineer", "description": "General-purpose software development.", "match_percentage": 70}]
    return out[:3]


# ── Normalise: map internal keys → API-facing keys ───────────────────────────
def _normalise(state) -> Dict[str, Any]:
    d = dict(state)
    d["gap_analysis"]   = d.get("gap_result", {})
    d["roadmap"]        = d.get("roadmap_result", {})
    d["projects"]       = d.get("projects_result", {})
    d["certifications"] = d.get("certs_result", {})
    d["schedule"]       = d.get("schedule_result", {})
    d["ics_content"]    = d.get("schedule_ics", "")
    return d


# ── Graph build ───────────────────────────────────────────────────────────────
def _build_graph():
    try:
        from langgraph.graph import StateGraph, END

        def _route(state: CareerState) -> str:
            t = (state.get("target_role") or "").strip().lower()
            return "n_suggest" if t in ("", "none", "suggest", "not set") else "n_gap"

        g = StateGraph(CareerState)
        g.add_node("n_profile",  n_profile)
        g.add_node("n_suggest",  n_suggest)
        g.add_node("n_gap",      n_gap)
        g.add_node("n_strategy", n_strategy)
        g.add_node("n_schedule", n_schedule)
        g.set_entry_point("n_profile")
        g.add_conditional_edges("n_profile", _route, {"n_suggest": "n_suggest", "n_gap": "n_gap"})
        g.add_edge("n_suggest",  END)
        g.add_edge("n_gap",      "n_strategy")
        g.add_edge("n_strategy", "n_schedule")
        g.add_edge("n_schedule", END)

        compiled = g.compile()
        logger.info("[graph] LangGraph StateGraph compiled ✓")
        return compiled
    except ImportError:
        logger.warning("[graph] langgraph not installed — sequential fallback active")
        return None
    except Exception as e:
        logger.error(f"[graph] compile failed: {e}")
        return None


_compiled_graph = _build_graph()


# ── Public API ────────────────────────────────────────────────────────────────

async def run_career_graph(
    resume_text: str,
    github_username: str,
    target_role: str,
    user_name: str = "User",
    weeks: int = 12,
    hours_per_week: int = 10,
) -> Dict[str, Any]:
    init: CareerState = {
        "resume_text": resume_text, "github_username": github_username,
        "target_role": target_role, "user_name": user_name,
        "weeks": weeks, "hours_per_week": hours_per_week,
        "needs_role_selection": False,
    }
    if _compiled_graph:
        raw = await _compiled_graph.ainvoke(init)
    else:
        raw = await n_profile(init)
        t = (raw.get("target_role") or "").strip().lower()
        if t in ("", "none", "suggest", "not set"):
            raw = await n_suggest(raw)
            return _normalise(raw)
        raw = await n_gap(raw)
        raw = await n_strategy(raw)
        raw = await n_schedule(raw)
    return _normalise(raw)


async def run_career_graph_with_role(
    target_role: str,
    all_skills: List[str],
    user_name: str = "User",
    weeks: int = 12,
    hours_per_week: int = 10,
    resume_data: Optional[Dict] = None,
    github_data: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Run gap→strategy→schedule for a chosen role.
    all_skills is preserved throughout so skill_profile is saved correctly.
    """
    rd = resume_data or {"skills": all_skills, "seniority_level": "junior"}
    gd = github_data or {}

    init: CareerState = {
        "target_role": target_role, "user_name": user_name,
        "weeks": weeks, "hours_per_week": hours_per_week,
        "all_skills": all_skills,
        "resume_data": rd,
        "github_data": gd,
        "needs_role_selection": False,
    }
    try:
        if _compiled_graph:
            from langgraph.graph import StateGraph, END
            sub = StateGraph(CareerState)
            sub.add_node("n_gap",      n_gap)
            sub.add_node("n_strategy", n_strategy)
            sub.add_node("n_schedule", n_schedule)
            sub.set_entry_point("n_gap")
            sub.add_edge("n_gap",      "n_strategy")
            sub.add_edge("n_strategy", "n_schedule")
            sub.add_edge("n_schedule", END)
            raw = await sub.compile().ainvoke(init)
        else:
            raw = await n_gap(init)
            raw = await n_strategy(raw)
            raw = await n_schedule(raw)
    except Exception as e:
        logger.error(f"[graph] run_career_graph_with_role failed: {e}")
        raw = await n_gap(init)
        raw = await n_strategy(raw)
        raw = await n_schedule(raw)

    return _normalise(raw)

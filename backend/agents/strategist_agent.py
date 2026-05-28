"""
STRATEGIST AGENT
- Generates personalized learning roadmaps
- Falls back to template-based roadmap if LLM unavailable
"""
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


def _normalize_roadmap_tasks(roadmap: Dict[str, Any], fallback_topics: List[str]) -> None:
    phases = roadmap.get("phases", []) or []
    topic_idx = 0
    for phase in phases:
        for week in phase.get("weekly_tasks", []) or []:
            tasks = week.get("tasks") or []
            if tasks:
                continue
            theme = (week.get("theme") or "").strip()
            fallback = fallback_topics[topic_idx % max(1, len(fallback_topics))]
            topic_idx += 1
            topic = theme or fallback or "Core skills"
            week["tasks"] = [
                f"Study {topic}",
                f"Practice exercises on {topic}",
                "Summarize notes and update your roadmap",
            ]


def _build_static_roadmap(
    user_name: str,
    target_role: str,
    skill_gaps: List[str],
    weeks: int,
) -> Dict[str, Any]:
    """Template roadmap when LLM is unavailable"""
    gaps = skill_gaps[:6] if skill_gaps else ["Core fundamentals", "Project building", "System design"]
    phase_size = max(1, weeks // 3)

    phases = [
        {
            "phase": 1,
            "title": "Foundation & Core Skills",
            "weeks": f"1-{phase_size}",
            "focus": f"Master the fundamentals: {', '.join(gaps[:2])}",
            "goals": [f"Learn {gaps[0]} fundamentals", "Complete at least one tutorial project", "Set up development environment"],
            "weekly_tasks": [
                {
                    "week": 1,
                    "theme": f"Getting started with {gaps[0] if gaps else 'core skills'}",
                    "tasks": ["Watch intro videos", "Read official documentation", "Complete beginner exercises"],
                    "resources": [
                        {"type": "course", "title": "freeCodeCamp - Full curriculum", "url": "https://freecodecamp.org", "free": True},
                        {"type": "doc", "title": "Official Documentation", "url": "https://docs.python.org", "free": True},
                        {"type": "video", "title": "YouTube Crash Course", "url": "https://www.youtube.com/results?search_query=python+basics+full+course", "free": True},
                    ],
                    "project": f"Build a simple {target_role.split()[0]} project",
                    "hours_required": 10,
                }
            ],
        },
        {
            "phase": 2,
            "title": "Intermediate Skills & Projects",
            "weeks": f"{phase_size+1}-{phase_size*2}",
            "focus": f"Build real projects using: {', '.join(gaps[2:4] if len(gaps) > 2 else gaps)}",
            "goals": ["Build 2 portfolio projects", f"Learn {gaps[2] if len(gaps) > 2 else 'advanced concepts'}", "Contribute to open source"],
            "weekly_tasks": [
                {
                    "week": phase_size + 1,
                    "theme": "Intermediate project development",
                    "tasks": ["Pick a project idea", "Design the architecture", "Start building"],
                    "resources": [
                        {"type": "course", "title": "Coursera - Professional Certificate", "url": "https://coursera.org", "free": False},
                        {"type": "video", "title": "YouTube tutorials", "url": "https://youtube.com", "free": True},
                        {"type": "doc", "title": "Google Developers Documentation", "url": "https://developers.google.com/", "free": True},
                    ],
                    "project": "Full-stack portfolio project",
                    "hours_required": 12,
                }
            ],
        },
        {
            "phase": 3,
            "title": "Advanced Topics & Job Readiness",
            "weeks": f"{phase_size*2+1}-{weeks}",
            "focus": "System design, interviews, and final portfolio polish",
            "goals": ["Complete capstone project", "Practice interview questions", "Apply to jobs"],
            "weekly_tasks": [
                {
                    "week": phase_size * 2 + 1,
                    "theme": "Interview preparation and portfolio",
                    "tasks": ["Practice LeetCode problems", "Mock interviews", "Update resume and LinkedIn"],
                    "resources": [
                        {"type": "course", "title": "LeetCode - Interview prep", "url": "https://leetcode.com", "free": True},
                        {"type": "book", "title": "System Design Interview", "url": "https://amazon.com", "free": False},
                        {"type": "video", "title": "YouTube - System Design Basics", "url": "https://www.youtube.com/results?search_query=system+design+interview+course", "free": True},
                    ],
                    "project": f"Capstone {target_role} project",
                    "hours_required": 15,
                }
            ],
        },
    ]

    milestones = [
        {"week": phase_size, "milestone": f"Foundation complete — can build basic {target_role} projects", "validation": "Complete a small project independently"},
        {"week": phase_size * 2, "milestone": "Intermediate — portfolio has 2+ projects", "validation": "Get code reviewed by a peer"},
        {"week": weeks, "milestone": f"Job-ready for {target_role} roles", "validation": "Pass a mock technical interview"},
    ]
    milestones = [m for m in milestones if m.get("week", 0) <= weeks]
    if len(milestones) > weeks:
        milestones = milestones[:weeks]

    return {
        "title": f"{weeks}-Week {target_role} Roadmap for {user_name}",
        "overview": f"A structured {weeks}-week plan to become job-ready as a {target_role}. Focus areas: {', '.join(gaps[:4])}.",
        "phases": phases,
        "milestones": milestones,
        "success_metrics": ["2+ portfolio projects", "Able to pass technical interviews", "Confident with core tech stack"],
        "estimated_readiness_after": f"~70% ready for {target_role} roles",
        "source": "template_fallback",
    }


def _build_static_projects(target_role: str, skill_gaps: List[str]) -> Dict[str, Any]:
    gaps = skill_gaps[:3] if skill_gaps else ["Python", "React", "SQL"]
    return {
        "projects": [
            {
                "title": f"Personal Portfolio Website",
                "difficulty": "beginner",
                "skills_practiced": ["HTML", "CSS", "JavaScript"],
                "skills_learned": ["React", "Deployment"],
                "description": "Build your own portfolio to showcase projects to recruiters.",
                "tech_stack": ["React", "TailwindCSS", "GitHub Pages"],
                "estimated_hours": 15,
                "portfolio_impact": "high",
                "order": 1,
                "learning_outcomes": ["Frontend basics", "Responsive design", "Git workflow"],
            },
            {
                "title": f"CRUD API with Authentication",
                "difficulty": "intermediate",
                "skills_practiced": ["Python", "FastAPI", "SQL"],
                "skills_learned": ["REST API design", "JWT Auth", "Database design"],
                "description": "Build a REST API with user authentication — the foundation of most web apps.",
                "tech_stack": ["Python", "FastAPI", "PostgreSQL", "Docker"],
                "estimated_hours": 25,
                "portfolio_impact": "high",
                "order": 2,
                "learning_outcomes": ["API design", "Auth patterns", "Database CRUD"],
            },
            {
                "title": f"{target_role} Capstone Project",
                "difficulty": "advanced",
                "skills_practiced": gaps,
                "skills_learned": ["System design", "Deployment", "Monitoring"],
                "description": f"A complete production-ready project that demonstrates {target_role} skills.",
                "tech_stack": gaps[:4] + ["Docker", "AWS"],
                "estimated_hours": 40,
                "portfolio_impact": "high",
                "order": 3,
                "learning_outcomes": ["End-to-end development", "DevOps basics", "Documentation"],
            },
        ],
        "learning_sequence": "Build in this order: portfolio → API → capstone. Each project builds on the previous.",
        "portfolio_advice": "Host all projects on GitHub with good READMEs. Deploy at least one project publicly.",
        "source": "template_fallback",
    }


def _build_static_certs(target_role: str) -> Dict[str, Any]:
    role_lower = target_role.lower()
    certs = []

    if any(k in role_lower for k in ["ai", "ml", "machine", "data"]):
        certs = [
            {"name": "DeepLearning.AI Specialization", "provider": "Coursera", "cost": "$49/mo", "free": False, "duration_weeks": 8, "difficulty": "intermediate", "value_score": 92, "relevance": "high", "link": "https://coursera.org/specializations/deep-learning", "why_valuable": "Best ML fundamentals course, taught by Andrew Ng."},
            {"name": "Google Data Analytics Certificate", "provider": "Google/Coursera", "cost": "$49/mo", "free": False, "duration_weeks": 6, "difficulty": "beginner", "value_score": 80, "relevance": "high", "link": "https://grow.google/certificates/data-analytics", "why_valuable": "Industry-recognized, widely accepted by employers."},
            {"name": "fast.ai Practical Deep Learning", "provider": "fast.ai", "cost": "Free", "free": True, "duration_weeks": 7, "difficulty": "intermediate", "value_score": 88, "relevance": "high", "link": "https://course.fast.ai", "why_valuable": "Practical top-down approach to deep learning, completely free."},
        ]
    elif any(k in role_lower for k in ["cloud", "devops", "aws", "gcp"]):
        certs = [
            {"name": "AWS Solutions Architect Associate", "provider": "Amazon", "cost": "$300", "free": False, "duration_weeks": 8, "difficulty": "intermediate", "value_score": 95, "relevance": "high", "link": "https://aws.amazon.com/certification/", "why_valuable": "Most in-demand cloud cert globally."},
            {"name": "AWS Cloud Practitioner", "provider": "Amazon", "cost": "$100", "free": False, "duration_weeks": 4, "difficulty": "beginner", "value_score": 78, "relevance": "medium", "link": "https://aws.amazon.com/certification/certified-cloud-practitioner/", "why_valuable": "Great starting point for cloud career."},
        ]
    else:
        certs = [
            {"name": "AWS Solutions Architect Associate", "provider": "Amazon", "cost": "$300", "free": False, "duration_weeks": 8, "difficulty": "intermediate", "value_score": 90, "relevance": "high", "link": "https://aws.amazon.com/certification/", "why_valuable": "Highly valued across all engineering roles."},
            {"name": "freeCodeCamp Full Stack Cert", "provider": "freeCodeCamp", "cost": "Free", "free": True, "duration_weeks": 16, "difficulty": "beginner", "value_score": 70, "relevance": "medium", "link": "https://freecodecamp.org", "why_valuable": "Completely free, covers full-stack fundamentals."},
            {"name": "Google IT Support Certificate", "provider": "Google/Coursera", "cost": "$49/mo", "free": False, "duration_weeks": 6, "difficulty": "beginner", "value_score": 72, "relevance": "medium", "link": "https://grow.google/certificates/it-support", "why_valuable": "Great for career changers entering tech."},
        ]

    return {
        "certifications": certs,
        "priority_order": [c["name"] for c in certs[:2]],
        "free_alternatives": [c for c in certs if c["free"]],
        "source": "template_fallback",
    }


async def run_strategist_agent(
    user_name: str,
    target_role: str,
    current_skills: List[str],
    skill_gaps: List[str],
    gap_meta: Optional[Dict[str, Any]] = None,
    seniority_level: str = "junior",
    weeks: int = 12,
) -> Dict[str, Any]:
    """Main strategist entrypoint — LLM with full template fallback"""
    logger.info(f"Strategist agent starting for {user_name}")

    roadmap = None
    projects = None
    certs = None

    role_hint = ""
    if "performance" in (target_role or "").lower():
        role_hint = (
            "Focus on performance testing and engineering: load/stress testing, "
            "APM/observability, profiling, capacity planning, JVM/GC, Linux, "
            "networking, SQL, scripting, CI/CD, and tools like JMeter, k6, "
            "Gatling, Locust, Grafana, Prometheus, New Relic, Datadog. "
            "Avoid ML/AI content unless explicitly required."
        )

    required_skills: List[str] = []
    gaps_for_plan = skill_gaps or []
    gaps_source = (gap_meta or {}).get("gaps_source")
    gaps_fallback_used = bool((gap_meta or {}).get("fallback_used"))
    if target_role and not gaps_for_plan:
        try:
            from agents.profiler_agent import detect_skill_gaps
            gap_data = await detect_skill_gaps(
                user_skills=current_skills,
                target_role=target_role,
            )
            required_skills = gap_data.get("required_skills", [])
            gaps_for_plan = gap_data.get("skill_gaps", []) or required_skills
            gaps_source = gap_data.get("gaps_source")
            gaps_fallback_used = bool(gap_data.get("fallback_used"))
        except Exception as e:
            logger.warning(f"Strategist gap refresh failed: {e}")

    try:
        from services.llm_service import chat_completion_json

        roadmap = await chat_completion_json(
            messages=[
                {"role": "system", "content": "You are an elite career strategist. Respond with valid JSON only."},
                {"role": "user", "content": f"""Create a {weeks}-week learning roadmap for {user_name}.
TARGET ROLE: {target_role}
CURRENT SKILLS: {', '.join(current_skills[:25])}
    SKILL GAPS: {', '.join(gaps_for_plan[:15])}
    REQUIRED SKILLS: {', '.join(required_skills[:15])}
LEVEL: {seniority_level}
ROLE CONTEXT: {role_hint}

    Roadmap must be driven by SKILL GAPS only. Do not include unrelated topics.
    Weekly tasks must include exactly 3 resources each (mix of YouTube course + official docs + reading).
    Milestones must not exceed the total weeks; use week numbers within 1..{weeks}.
    Return JSON with keys: title, overview, phases (array with phase, title, weeks, focus, goals, weekly_tasks with resources), milestones, success_metrics, estimated_readiness_after"""},
            ],
            temperature=0.5,
            provider="groq",
        )
        if not (roadmap and roadmap.get("phases")):
            roadmap = None

        projects = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Career strategist. Respond with valid JSON only."},
                {"role": "user", "content": f"""Recommend 3-5 projects for {target_role}.
GAPS: {', '.join(gaps_for_plan[:10])}
SKILLS: {', '.join(current_skills[:15])}
ROLE CONTEXT: {role_hint}
Return JSON: {{\"projects\": [...], \"learning_sequence\": \"...\", \"portfolio_advice\": \"...\"}}
Each project must target at least 2 gaps and be role-specific.
Each project: title, difficulty, skills_practiced, skills_learned, description, tech_stack, estimated_hours, portfolio_impact, order, learning_outcomes"""},
            ],
            provider="groq",
        )
        if not (projects and projects.get("projects")):
            projects = None

        certs = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Career strategist. Respond with valid JSON only."},
                {"role": "user", "content": f"""Best certifications for {target_role}.
SKILLS: {', '.join(current_skills[:15])}
ROLE CONTEXT: {role_hint}
Return JSON: {{\"certifications\": [...], \"priority_order\": [], \"free_alternatives\": []}}
Each cert: name, provider, cost, free, duration_weeks, difficulty, value_score, relevance, link, why_valuable"""},
            ],
            provider="groq",
        )
        if not (certs and certs.get("certifications")):
            certs = None

        logger.info("Strategist LLM call succeeded")
    except Exception as e:
        logger.warning(f"Strategist LLM failed ({e}), using template fallback")

    # Apply fallbacks
    if not roadmap:
        roadmap = _build_static_roadmap(user_name, target_role, gaps_for_plan, weeks)
    _normalize_roadmap_tasks(roadmap, gaps_for_plan)
    if not projects:
        projects = _build_static_projects(target_role, gaps_for_plan)
    if not certs:
        certs = _build_static_certs(target_role)

    logger.info("Strategist agent completed")
    return {
        "roadmap": roadmap,
        "projects": projects,
        "certifications": certs,
        "gaps_meta": {
            "target_role": target_role,
            "gaps_source": gaps_source,
            "fallback_used": gaps_fallback_used,
        },
    }

"""
MARKET SCOUT AGENT
- Analyzes job market trends for target role
- Falls back to static data if LLM unavailable
"""
import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# Static market data fallback — used when OpenAI API is unavailable
STATIC_MARKET_DATA = {
    "ai engineer": {
        "demand_level": "very_high", "demand_score": 95, "market_trend": "growing",
        "avg_salary_range": {"min": 120000, "max": 200000, "currency": "USD"},
        "top_required_skills": [
            {"skill": "Python", "importance": "must_have", "demand_score": 98},
            {"skill": "PyTorch", "importance": "must_have", "demand_score": 90},
            {"skill": "LangChain", "importance": "must_have", "demand_score": 88},
            {"skill": "Machine Learning", "importance": "must_have", "demand_score": 95},
            {"skill": "Docker", "importance": "nice_to_have", "demand_score": 75},
            {"skill": "AWS", "importance": "nice_to_have", "demand_score": 80},
        ],
        "trending_technologies": [
            {"tech": "LangChain", "growth": "explosive", "relevance": "high"},
            {"tech": "OpenAI API", "growth": "explosive", "relevance": "high"},
            {"tech": "Vector Databases", "growth": "high", "relevance": "high"},
            {"tech": "MLOps", "growth": "high", "relevance": "high"},
            {"tech": "Fine-tuning LLMs", "growth": "rising", "relevance": "high"},
        ],
        "top_hiring_companies": ["Google", "Microsoft", "OpenAI", "Anthropic", "Meta", "Amazon"],
        "remote_friendly": True, "competition_level": "high", "time_to_hire_days": 30,
        "certifications_valued": ["AWS ML Specialty", "Google Professional ML Engineer"],
        "market_insights": "AI Engineer roles are among the fastest-growing in tech. Demand far exceeds supply, especially for engineers with LLM/GenAI experience. Companies are paying premium salaries.",
    },
    "ml engineer": {
        "demand_level": "very_high", "demand_score": 93, "market_trend": "growing",
        "avg_salary_range": {"min": 110000, "max": 190000, "currency": "USD"},
        "top_required_skills": [
            {"skill": "Python", "importance": "must_have", "demand_score": 98},
            {"skill": "Machine Learning", "importance": "must_have", "demand_score": 95},
            {"skill": "TensorFlow", "importance": "must_have", "demand_score": 85},
            {"skill": "Pandas", "importance": "must_have", "demand_score": 88},
            {"skill": "SQL", "importance": "must_have", "demand_score": 80},
            {"skill": "Docker", "importance": "nice_to_have", "demand_score": 75},
        ],
        "trending_technologies": [
            {"tech": "PyTorch", "growth": "high", "relevance": "high"},
            {"tech": "Hugging Face", "growth": "explosive", "relevance": "high"},
            {"tech": "MLflow", "growth": "rising", "relevance": "high"},
        ],
        "top_hiring_companies": ["Google", "Meta", "Netflix", "Uber", "Airbnb"],
        "remote_friendly": True, "competition_level": "high", "time_to_hire_days": 35,
        "certifications_valued": ["AWS ML Specialty", "TensorFlow Developer"],
        "market_insights": "ML Engineers are in extremely high demand. The shift to LLMs and GenAI is creating new opportunities while classic ML skills remain valuable.",
    },
    "data scientist": {
        "demand_level": "high", "demand_score": 85, "market_trend": "stable",
        "avg_salary_range": {"min": 95000, "max": 165000, "currency": "USD"},
        "top_required_skills": [
            {"skill": "Python", "importance": "must_have", "demand_score": 95},
            {"skill": "SQL", "importance": "must_have", "demand_score": 90},
            {"skill": "Machine Learning", "importance": "must_have", "demand_score": 88},
            {"skill": "Statistics", "importance": "must_have", "demand_score": 85},
            {"skill": "Tableau", "importance": "nice_to_have", "demand_score": 65},
        ],
        "trending_technologies": [
            {"tech": "Spark", "growth": "stable", "relevance": "high"},
            {"tech": "dbt", "growth": "rising", "relevance": "medium"},
        ],
        "top_hiring_companies": ["Amazon", "Walmart", "JP Morgan", "McKinsey", "Palantir"],
        "remote_friendly": True, "competition_level": "medium", "time_to_hire_days": 40,
        "certifications_valued": ["Google Data Analytics", "IBM Data Science"],
        "market_insights": "Data Scientist roles are maturing. Companies now want engineers who can both analyse data and deploy models to production.",
    },
    "full stack": {
        "demand_level": "very_high", "demand_score": 90, "market_trend": "growing",
        "avg_salary_range": {"min": 85000, "max": 155000, "currency": "USD"},
        "top_required_skills": [
            {"skill": "JavaScript", "importance": "must_have", "demand_score": 95},
            {"skill": "React", "importance": "must_have", "demand_score": 90},
            {"skill": "Node.js", "importance": "must_have", "demand_score": 85},
            {"skill": "SQL", "importance": "must_have", "demand_score": 80},
            {"skill": "Docker", "importance": "nice_to_have", "demand_score": 70},
            {"skill": "AWS", "importance": "nice_to_have", "demand_score": 72},
        ],
        "trending_technologies": [
            {"tech": "TypeScript", "growth": "high", "relevance": "high"},
            {"tech": "Next.js", "growth": "explosive", "relevance": "high"},
        ],
        "top_hiring_companies": ["Stripe", "Shopify", "Vercel", "startups"],
        "remote_friendly": True, "competition_level": "medium", "time_to_hire_days": 25,
        "certifications_valued": ["AWS Developer Associate"],
        "market_insights": "Full Stack Engineers remain in very high demand especially at startups and product companies. TypeScript and Next.js are now near-mandatory.",
    },
    "default": {
        "demand_level": "high", "demand_score": 80, "market_trend": "stable",
        "avg_salary_range": {"min": 80000, "max": 140000, "currency": "USD"},
        "top_required_skills": [
            {"skill": "Python", "importance": "must_have", "demand_score": 85},
            {"skill": "SQL", "importance": "must_have", "demand_score": 80},
            {"skill": "Git", "importance": "must_have", "demand_score": 90},
            {"skill": "Docker", "importance": "nice_to_have", "demand_score": 70},
            {"skill": "AWS", "importance": "nice_to_have", "demand_score": 72},
        ],
        "trending_technologies": [
            {"tech": "AI/ML", "growth": "explosive", "relevance": "high"},
            {"tech": "Cloud Native", "growth": "high", "relevance": "high"},
        ],
        "top_hiring_companies": ["Google", "Amazon", "Microsoft", "Meta", "Apple"],
        "remote_friendly": True, "competition_level": "medium", "time_to_hire_days": 30,
        "certifications_valued": ["AWS Solutions Architect", "Google Cloud Associate"],
        "market_insights": "The tech job market remains strong for skilled engineers. AI literacy is increasingly expected across all engineering roles.",
    },
}


def _get_static_market(target_role: str) -> Dict[str, Any]:
    """Get best matching static market data for a role"""
    role_lower = target_role.lower()
    for key in STATIC_MARKET_DATA:
        if key != "default" and key in role_lower:
            data = STATIC_MARKET_DATA[key].copy()
            data["role"] = target_role
            data["source"] = "static_data"
            return data
    data = STATIC_MARKET_DATA["default"].copy()
    data["role"] = target_role
    data["source"] = "static_data"
    return data


async def run_market_scout_agent(
    target_role: str,
    user_skills: List[str],
    location: str = "Global",
) -> Dict[str, Any]:
    """Main market scout entrypoint — LLM with static fallback"""
    logger.info(f"Market scout starting for role: {target_role}")

    market_data = None
    trending = None

    # Try LLM first
    try:
        from services.llm_service import chat_completion_json

        market_data = await chat_completion_json(
            messages=[
                {"role": "system", "content": "You are a job market analyst. Respond with valid JSON only."},
                {"role": "user", "content": f"""Analyze current job market for: {target_role}
User skills: {', '.join(user_skills[:20])}
Location: {location}

Return JSON: {{
  "role": "{target_role}",
  "demand_level": "very_high|high|medium|low",
  "demand_score": 85,
  "market_trend": "growing|stable|declining",
  "avg_salary_range": {{"min": 80000, "max": 150000, "currency": "USD"}},
  "top_required_skills": [{{"skill": "...", "importance": "must_have|nice_to_have", "demand_score": 90}}],
  "trending_technologies": [{{"tech": "...", "growth": "explosive|high|rising|stable", "relevance": "high|medium"}}],
  "top_hiring_companies": ["Company1"],
  "remote_friendly": true,
  "competition_level": "high|medium|low",
  "time_to_hire_days": 30,
  "certifications_valued": ["cert1"],
  "market_insights": "2-3 sentences"
}}"""},
            ],
            temperature=0.4,
        )
        if market_data and market_data.get("demand_level"):
            market_data["source"] = "llm"
            logger.info(f"LLM market analysis complete for: {target_role}")
        else:
            market_data = None

        trending = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Tech trend analyst. Respond with valid JSON only."},
                {"role": "user", "content": f"Trending technologies in {target_role} domain 2024-2025? Return: {{\"domain\": \"{target_role}\", \"hot_skills\": [{{'name': '...', 'trend': 'explosive|rising|stable', 'adoption': 'early|mainstream|mature'}}], \"dying_skills\": [], \"emerging_frameworks\": [], \"recommended_learning_order\": []}}"},
            ]
        )
    except Exception as e:
        logger.warning(f"LLM market scout failed ({e}), using static data")

    if not market_data:
        market_data = _get_static_market(target_role)

    if not trending:
        trending = {
            "domain": target_role,
            "hot_skills": [{"name": s["tech"], "trend": s["growth"], "adoption": "mainstream"}
                           for s in market_data.get("trending_technologies", [])],
            "dying_skills": [],
            "emerging_frameworks": [],
            "recommended_learning_order": [s["skill"] for s in market_data.get("top_required_skills", [])[:5]],
            "source": "static_data",
        }

    logger.info("Market scout completed")
    return {
        "market_analysis": market_data,
        "trending_tech": trending,
        "target_role": target_role,
    }

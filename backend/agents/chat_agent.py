"""
CHAT AGENT
- Conversational AI career coach
- Falls back to rule-based responses if LLM unavailable
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

CHAT_SYSTEM = """You are CareerBot, an expert AI career coach and mentor.
You have access to the user's profile, skills, career goals, and previous conversations.

Your personality:
- Encouraging but realistic
- Data-driven recommendations
- Actionable and specific advice
- Empathetic and supportive

You can help with career path advice, skill development, job search, interview prep,
resume feedback, learning resources, and market insights.

Always reference the user's specific context when available.
Keep responses concise (max 3-4 paragraphs)."""


def _rule_based_response(message: str, user_name: str, user_context: Optional[Dict] = None) -> str:
    """Rule-based fallback responses when LLM is not available"""
    msg = message.lower()
    skills = user_context.get("skills", []) if user_context else []
    goal = user_context.get("career_goal", "") if user_context else ""
    skill_str = ", ".join(skills[:8]) if skills else "your current skills"
    goal_str = goal or "your target role"

    if any(w in msg for w in ["hello", "hi", "hey", "start"]):
        return (
            f"Hi {user_name}! 👋 I'm CareerBot, your AI career coach.\n\n"
            f"I can see you're working towards **{goal_str}**. "
            f"I'm here to help you with career advice, skill development, job search strategies, and more.\n\n"
            "Try asking me things like:\n"
            "- *What skills should I focus on next?*\n"
            "- *How do I prepare for a technical interview?*\n"
            "- *What projects should I build for my portfolio?*"
        )

    if any(w in msg for w in ["skill", "learn", "focus", "next", "improve"]):
        return (
            f"Based on your profile ({skill_str}), here are my recommendations for **{goal_str}**:\n\n"
            "**Immediate priorities:**\n"
            "1. Run the **Profiler Agent** to get a full skill gap analysis specific to your goal\n"
            "2. Run the **Strategist Agent** to generate a personalized learning roadmap\n\n"
            "**General advice:**\n"
            "- Focus on 1-2 skills at a time rather than spreading thin\n"
            "- Build projects as you learn — employers care about what you can *do*\n"
            "- Aim for 1-2 hours of focused practice daily\n\n"
            "Go to the **AI Agents** tab to run a full analysis! 🎯"
        )

    if any(w in msg for w in ["interview", "prepare", "job", "hiring", "apply"]):
        return (
            f"Great question! Here's how to prepare for **{goal_str}** interviews:\n\n"
            "**Technical Preparation:**\n"
            "- Practice data structures & algorithms on [LeetCode](https://leetcode.com)\n"
            "- Study system design for senior roles\n"
            "- Review your projects and be ready to explain every decision\n\n"
            "**Behavioural Preparation:**\n"
            "- Use the STAR method (Situation, Task, Action, Result)\n"
            "- Prepare 5-6 strong examples from your past\n\n"
            "**Resources:**\n"
            "- [Blind 75 LeetCode list](https://leetcode.com/discuss/general-discussion/460599) — essential problems\n"
            "- [Pramp](https://pramp.com) — free mock interviews with real people"
        )

    if any(w in msg for w in ["project", "portfolio", "build", "github"]):
        return (
            f"Building a strong portfolio is one of the best investments for landing a **{goal_str}** role!\n\n"
            "**Project ideas based on your background:**\n"
            f"1. **API + Database project** — Build a REST API using your existing skills ({skill_str[:3] or 'Python'})\n"
            "2. **Full-stack web app** — Something with a frontend, backend, and database\n"
            "3. **Domain-specific project** — Something relevant to your target role\n\n"
            "**Tips for portfolio projects:**\n"
            "- Always write a clear README with setup instructions\n"
            "- Deploy at least one project live (free: Render, Vercel, Railway)\n"
            "- Add tests to show code quality\n\n"
            "Run the **Strategist Agent** for tailored project recommendations! 🛠️"
        )

    if any(w in msg for w in ["salary", "pay", "money", "earn", "compensation"]):
        return (
            f"Salary ranges for **{goal_str}** roles (2024 estimates, USD):\n\n"
            "| Level | Range |\n"
            "|-------|-------|\n"
            "| Junior (0-2 yrs) | $60k - $100k |\n"
            "| Mid (2-5 yrs) | $100k - $150k |\n"
            "| Senior (5+ yrs) | $150k - $220k+ |\n\n"
            "**Factors that increase salary:**\n"
            "- Location (SF/NYC/Seattle pay 30-50% more)\n"
            "- In-demand specializations (AI/ML, Security, Cloud)\n"
            "- Strong portfolio and interview performance\n\n"
            "Run the **Market Scout Agent** for detailed salary data for your specific role! 📊"
        )

    if any(w in msg for w in ["roadmap", "plan", "path", "how long", "timeline"]):
        return (
            f"Here's a realistic timeline to become a **{goal_str}**:\n\n"
            "**With 10 hours/week:**\n"
            "- Beginner → Job-ready: 9-12 months\n"
            "- Career change: 12-18 months\n"
            "- Upskill to senior: 6-9 months\n\n"
            "**Keys to success:**\n"
            "1. Consistency beats intensity — daily practice matters more than weekend marathons\n"
            "2. Build things from day 1 — don't just watch tutorials\n"
            "3. Get feedback early — show your work to others\n\n"
            "Run the **Strategist Agent** to get your personalized week-by-week roadmap! 🗺️"
        )

    if any(w in msg for w in ["certif", "course", "certificate"]):
        return (
            f"Best certifications for **{goal_str}**:\n\n"
            "**Free & High Value:**\n"
            "- [freeCodeCamp](https://freecodecamp.org) — Full-stack, data science, ML\n"
            "- [fast.ai](https://course.fast.ai) — Practical deep learning\n"
            "- [Google Digital Garage](https://learndigital.withgoogle.com) — Various tracks\n\n"
            "**Paid & Industry-recognized:**\n"
            "- AWS Certifications — Very high ROI for cloud/backend roles\n"
            "- Google Professional Certificates (Coursera) — ~$300, well recognized\n"
            "- Coursera Specializations — Often auditable for free!\n\n"
            "Run the **Strategist Agent** for personalized certification recommendations! 🎓"
        )

    # Default response
    return (
        f"Hi {user_name}! Thanks for your question about: *\"{message[:60]}\"*\n\n"
        f"I can help you with career advice for **{goal_str}**. To give you the best guidance, "
        "I recommend first running the AI Agents to build your career profile:\n\n"
        "1. **Upload your resume** → Go to Upload Resume\n"
        "2. **Run Profiler Agent** → Extracts your skills and detects gaps\n"
        "3. **Run Market Scout** → Analyzes the job market for your role\n"
        "4. **Run Strategist** → Generates your personalized roadmap\n\n"
        "Once those are done, I'll have full context to give you much more specific advice! 💡\n\n"
        "*(Note: AI-powered responses require an OpenAI API key with credits. "
        "Add one in `backend/.env` to unlock personalized AI responses.)*"
    )


async def run_chat_agent(
    user_id: int,
    user_name: str,
    message: str,
    conversation_history: List[Dict[str, str]],
    user_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Process chat message — LLM with rule-based fallback"""

    # Try LLM first
    try:
        from services.llm_service import chat_completion
        from memory.vector_store import UserMemory

        memory = UserMemory(user_id)
        memory_context = memory.get_context_for_chat(message)

        system_content = CHAT_SYSTEM + f"\n\nUser: {user_name}"
        if user_context:
            skills = user_context.get("skills", [])
            goal = user_context.get("career_goal", "")
            gaps = user_context.get("skill_gaps", [])
            if skills:
                system_content += f"\nSkills: {', '.join(skills[:20])}"
            if goal:
                system_content += f"\nCareer goal: {goal}"
            if gaps:
                system_content += f"\nSkill gaps: {', '.join(gaps[:10])}"
        if memory_context:
            system_content += f"\n\nRelevant context:\n{memory_context[:600]}"

        messages = [{"role": "system", "content": system_content}]
        for msg in conversation_history[-10:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": message})

        response = await chat_completion(messages=messages, temperature=0.7, max_tokens=600)

        # Save to memory (best-effort)
        try:
            ts = datetime.utcnow().isoformat()
            memory.save_conversation("user", message, ts)
            memory.save_conversation("assistant", response, ts)
        except Exception:
            pass

        agent_type = _detect_agent_type(message)
        return {"response": response, "agent_type": agent_type, "sources": []}

    except Exception as e:
        logger.warning(f"LLM chat failed ({e}), using rule-based fallback")
        response = _rule_based_response(message, user_name, user_context)
        return {"response": response, "agent_type": "general", "sources": []}


def _detect_agent_type(message: str) -> str:
    msg = message.lower()
    if any(w in msg for w in ["resume", "skills", "github", "profile", "experience"]):
        return "profiler"
    elif any(w in msg for w in ["market", "salary", "jobs", "demand", "trending", "companies"]):
        return "market_scout"
    elif any(w in msg for w in ["roadmap", "learn", "course", "certification", "project", "plan"]):
        return "strategist"
    elif any(w in msg for w in ["schedule", "calendar", "weekly", "time", "study plan"]):
        return "scheduler"
    return "general"

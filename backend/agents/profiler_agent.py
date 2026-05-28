"""
PROFILER AGENT
- Parses resume PDF text to extract skills, education, experience, projects
- Falls back to regex/rule-based parsing if LLM is unavailable (no API credits)
- Fetches and analyzes GitHub profile
- Detects skill gaps based on target role
"""
import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ── Comprehensive skill keyword list for regex fallback ───────────────────────
KNOWN_SKILLS = [
    # Languages
    "Python", "JavaScript", "TypeScript", "Java", "C++", "C#", "C", "Go", "Rust",
    "Ruby", "PHP", "Swift", "Kotlin", "Scala", "R", "MATLAB", "Perl", "Shell",
    "Bash", "PowerShell", "SQL", "HTML", "CSS", "Sass", "SCSS",
    # Frontend
    "React", "Vue", "Angular", "Next.js", "Nuxt", "Svelte", "jQuery", "Bootstrap",
    "TailwindCSS", "Tailwind", "Redux", "Webpack", "Vite", "Gatsby",
    # Backend
    "FastAPI", "Django", "Flask", "Node.js", "Express", "Spring", "Laravel",
    "Rails", "ASP.NET", "NestJS", "GraphQL", "REST", "gRPC",
    # Databases
    "PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Elasticsearch",
    "DynamoDB", "Cassandra", "Oracle", "MariaDB", "Firebase", "Supabase",
    # Cloud / DevOps
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
    "CI/CD", "GitHub Actions", "Jenkins", "GitLab", "Linux", "Nginx",
    "Microservices", "Serverless",
    # AI / ML / Data
    "Machine Learning", "Deep Learning", "NLP", "Computer Vision", "LLM",
    "TensorFlow", "PyTorch", "Keras", "Scikit-learn", "Pandas", "NumPy",
    "Matplotlib", "Seaborn", "Jupyter", "OpenCV", "Hugging Face", "LangChain",
    "OpenAI", "RAG", "Vector Database", "ChromaDB", "Pinecone", "FAISS",
    "Data Science", "Data Analysis", "Data Engineering", "MLOps",
    "Spark", "Hadoop", "Airflow", "dbt", "Power BI", "Tableau",
    # Testing / QA
    "Selenium", "JMeter", "Pytest", "Jest", "Cypress", "Postman", "k6",
    "Locust", "TestNG", "JUnit", "Mocha", "Chai", "Playwright",
    "Performance Testing", "Load Testing", "Unit Testing", "Integration Testing",
    # Tools
    "Git", "GitHub", "GitLab", "Jira", "Confluence", "VS Code",
    "Agile", "Scrum", "Figma",
    # Mobile
    "React Native", "Flutter", "Android", "iOS",
    # Security
    "OWASP", "Penetration Testing", "Burp Suite", "Nmap", "Wireshark",
]

SKILL_PATTERN = re.compile(
    r'\b(' + '|'.join(re.escape(s) for s in KNOWN_SKILLS) + r')\b',
    re.IGNORECASE,
)

# ── Role-to-required-skills map (used for offline gap detection) ──────────────
# Keys are lowercase substrings matched against the target role
ROLE_SKILLS_MAP = {
    # AI / ML
    "ai engineer": ["Python", "TensorFlow", "PyTorch", "Machine Learning", "Deep Learning",
                    "NLP", "LangChain", "OpenAI", "MLOps", "Docker", "AWS", "FastAPI"],
    "ml engineer": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "Scikit-learn",
                    "Pandas", "NumPy", "SQL", "MLOps", "Docker", "Git"],
    "ai/ml": ["Python", "TensorFlow", "PyTorch", "Machine Learning", "Deep Learning",
              "NLP", "Scikit-learn", "Pandas", "NumPy", "LangChain", "MLOps"],
    "machine learning": ["Python", "Machine Learning", "TensorFlow", "PyTorch",
                         "Scikit-learn", "Pandas", "NumPy", "Statistics", "SQL", "Docker"],
    "deep learning": ["Python", "PyTorch", "TensorFlow", "Keras", "NumPy",
                      "Pandas", "OpenCV", "GPU Computing", "MLOps"],
    "nlp": ["Python", "NLP", "Hugging Face", "TensorFlow", "PyTorch", "Pandas",
            "Scikit-learn", "SpaCy", "NLTK", "LangChain"],
    "generative ai": ["Python", "LangChain", "OpenAI", "LLM", "RAG", "Vector Database",
                      "FastAPI", "Hugging Face", "Prompt Engineering", "ChromaDB"],
    # Data
    "data scientist": ["Python", "R", "Machine Learning", "Statistics", "SQL",
                       "Pandas", "NumPy", "Matplotlib", "Tableau", "Spark"],
    "data analyst": ["SQL", "Python", "Excel", "Tableau", "Power BI",
                     "Pandas", "Statistics", "Data Visualization", "R"],
    "data engineer": ["Python", "SQL", "Spark", "Hadoop", "Airflow", "dbt",
                      "AWS", "Docker", "Kafka", "PostgreSQL"],
    # Web
    "full stack": ["JavaScript", "TypeScript", "React", "Node.js", "SQL",
                   "PostgreSQL", "Docker", "Git", "REST", "AWS"],
    "frontend": ["JavaScript", "TypeScript", "React", "Vue", "CSS", "HTML",
                 "TailwindCSS", "Redux", "Webpack", "Vite"],
    "backend": ["Python", "Java", "Node.js", "SQL", "PostgreSQL", "Redis",
                "Docker", "REST", "Microservices", "AWS"],
    "web developer": ["JavaScript", "HTML", "CSS", "React", "Node.js",
                      "SQL", "Git", "REST", "Docker"],
    # DevOps / Cloud
    "devops": ["Docker", "Kubernetes", "Terraform", "AWS", "CI/CD", "Linux",
               "Ansible", "GitHub Actions", "Shell", "Monitoring"],
    "cloud": ["AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform",
              "CI/CD", "Linux", "Serverless", "Networking"],
    "site reliability": ["Kubernetes", "Docker", "Linux", "Python", "Monitoring",
                         "AWS", "Terraform", "Shell", "CI/CD", "Incident Management"],
    # Testing / QA
    "performance testing": ["JMeter", "k6", "Locust", "Python", "SQL",
                            "Selenium", "Git", "Linux", "AWS", "Docker",
                            "Load Testing", "Performance Testing"],
    "qa engineer": ["Selenium", "Pytest", "Jest", "Cypress", "SQL",
                    "Git", "Postman", "CI/CD", "Agile", "TestNG"],
    "test engineer": ["Selenium", "Pytest", "Jest", "Git", "Postman",
                      "SQL", "CI/CD", "Performance Testing", "Unit Testing"],
    "automation testing": ["Selenium", "Pytest", "Java", "TestNG", "Git",
                           "Jenkins", "Docker", "Postman", "SQL"],
    # Security
    "security": ["Python", "Linux", "OWASP", "Penetration Testing", "Nmap",
                 "Networking", "Burp Suite", "Cryptography", "AWS"],
    "cybersecurity": ["Python", "Linux", "OWASP", "Penetration Testing",
                      "Nmap", "Wireshark", "Networking", "Cryptography"],
    # Mobile
    "mobile": ["React Native", "Flutter", "Swift", "Kotlin", "iOS", "Android", "Git"],
    "android": ["Kotlin", "Java", "Android", "Git", "REST", "SQL", "Firebase"],
    "ios": ["Swift", "iOS", "Xcode", "Git", "REST", "Firebase"],
    # Soft / default
    "software engineer": ["Python", "JavaScript", "SQL", "Git", "Docker",
                          "REST", "Algorithms", "System Design", "AWS"],
    "software developer": ["Python", "JavaScript", "SQL", "Git", "Docker",
                           "REST", "Algorithms"],
}


def _regex_extract_resume(text: str) -> Dict[str, Any]:
    """Rule-based resume parser — works 100% offline with no API key needed."""
    lines = [l.strip() for l in text.split('\n') if l.strip()]

    # Skills
    found = SKILL_PATTERN.findall(text)
    seen = {}
    for s in found:
        key = s.lower()
        if key not in seen:
            seen[key] = s
    skills = list(seen.values())

    # Education
    education = []
    edu_keywords = ['bachelor', 'master', 'phd', 'b.sc', 'm.sc', 'b.e', 'm.e',
                    'b.tech', 'm.tech', 'mba', 'degree', 'university', 'college',
                    'institute']
    year_pattern = re.compile(r'\b(19|20)\d{2}\b')
    for i, line in enumerate(lines):
        if any(kw in line.lower() for kw in edu_keywords):
            years = year_pattern.findall(line)
            education.append({
                "degree": line[:120],
                "institution": lines[i+1][:80] if i+1 < len(lines) else "",
                "year": '-'.join(years[-2:]) if years else "",
                "field": "",
            })
            if len(education) >= 4:
                break

    # Experience
    experience = []
    title_words = ['engineer', 'developer', 'analyst', 'manager', 'designer',
                   'scientist', 'architect', 'lead', 'intern', 'consultant',
                   'specialist', 'associate', 'director', 'head of', 'qa',
                   'tester', 'devops', 'sre', 'researcher']
    current_exp = None
    for line in lines:
        ll = line.lower()
        years = year_pattern.findall(line)
        if any(t in ll for t in title_words) and len(line) < 100:
            if current_exp:
                experience.append(current_exp)
            current_exp = {
                "title": line[:80],
                "company": "",
                "duration": '-'.join(years) if years else "",
                "description": "",
            }
        elif current_exp and not current_exp["company"] and len(line) < 80 and not line.startswith(('•', '-', '*')):
            current_exp["company"] = line[:80]
        elif current_exp and line.startswith(('•', '-', '*', '→')):
            current_exp["description"] += line[1:].strip() + ". "
    if current_exp:
        experience.append(current_exp)

    # Projects
    projects = []
    proj_section = False
    for i, line in enumerate(lines):
        ll = line.lower()
        if 'project' in ll and len(line) < 40:
            proj_section = True
            continue
        if proj_section and any(k in ll for k in ['experience', 'education', 'skills', 'certif']):
            proj_section = False
        if proj_section and len(line) > 10 and not line.startswith(('•', '-', '*')):
            proj_techs = list(set(SKILL_PATTERN.findall(' '.join(lines[i:i+4]))))
            projects.append({
                "name": line[:80],
                "description": lines[i+1][:150] if i+1 < len(lines) else "",
                "technologies": proj_techs[:6],
            })
            if len(projects) >= 5:
                break

    summary = ""
    for line in lines[:15]:
        if len(line) > 60 and '@' not in line and 'http' not in line:
            summary = line[:300]
            break

    logger.info(f"Regex parser: {len(skills)} skills, {len(experience)} jobs, {len(education)} edu")
    return {
        "skills": skills,
        "education": education[:4],
        "experience": experience[:5],
        "projects": projects[:5],
        "summary": summary,
        "years_of_experience": len(experience),
        "seniority_level": "mid" if len(experience) >= 2 else "junior",
        "parsed_by": "regex_fallback",
    }


async def extract_resume_data(resume_text: str) -> Dict[str, Any]:
    """Parse resume text. Tries LLM first, falls back to regex."""
    try:
        from services.llm_service import chat_completion_json
        prompt = f"""Analyze this resume and extract structured information.

RESUME TEXT:
{resume_text[:6000]}

Return a JSON object with exactly these keys:
{{
  "skills": ["skill1", "skill2", ...],
  "education": [{{"degree": "...", "institution": "...", "year": "...", "field": "..."}}],
  "experience": [{{"title": "...", "company": "...", "duration": "...", "description": "..."}}],
  "projects": [{{"name": "...", "description": "...", "technologies": ["..."]}}],
  "summary": "2-3 sentence professional summary",
  "years_of_experience": 0,
  "seniority_level": "junior|mid|senior"
}}
Extract ALL skills including programming languages, frameworks, tools, soft skills."""

        result = await chat_completion_json(
            messages=[
                {"role": "system", "content": "You are an expert resume analyst. Respond with valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
        if result and result.get("skills"):
            result.setdefault("education", [])
            result.setdefault("experience", [])
            result.setdefault("projects", [])
            result.setdefault("summary", "")
            result.setdefault("years_of_experience", 0)
            result.setdefault("seniority_level", "junior")
            result["parsed_by"] = "llm"
            logger.info(f"LLM extracted {len(result['skills'])} skills")
            return result
    except Exception as e:
        logger.warning(f"LLM resume parsing failed ({e}), using regex")

    return _regex_extract_resume(resume_text)


async def analyze_github(username: str) -> Dict[str, Any]:
    """Fetch and analyze a GitHub profile."""
    if not username:
        return {"repos": [], "languages": {}, "skills_from_github": []}

    from services.github_service import fetch_github_profile
    github_data = await fetch_github_profile(username)

    if "error" in github_data:
        return {"repos": [], "languages": {}, "skills_from_github": [],
                "error": github_data["error"]}

    lang_skills = list(github_data.get("languages", {}).keys())
    repos_text = " ".join([
        r.get("name", "") + " " + r.get("description", "")
        for r in github_data.get("repos", [])[:20]
    ])
    extra_skills = list(set(SKILL_PATTERN.findall(repos_text)))
    all_skills = list(set(lang_skills + extra_skills))

    try:
        from services.llm_service import chat_completion_json
        repos_summary = json.dumps(github_data.get("repos", [])[:10], indent=2)
        analysis = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Analyze GitHub profiles. Respond with valid JSON only."},
                {"role": "user", "content": f"Skills from repos?\n{repos_summary}\nReturn: {{\"skills_from_github\": [...], \"primary_domain\": \"...\"}}"},
            ]
        )
        if analysis.get("skills_from_github"):
            all_skills = list(set(all_skills + analysis["skills_from_github"]))
    except Exception:
        pass

    return {**github_data, "skills_from_github": all_skills, "primary_domain": ""}


def _match_role_skills(target_role: str) -> List[str]:
    """
    Find the best matching required skills for a role.
    Checks all keys in ROLE_SKILLS_MAP as substrings of the target role.
    Returns the most specific match, falling back to 'software engineer'.
    """
    role_lower = target_role.lower().strip()

    # Try longest/most-specific key first for best match
    best_key = None
    best_len = 0
    for key in ROLE_SKILLS_MAP:
        if key in role_lower and len(key) > best_len:
            best_key = key
            best_len = len(key)

    if best_key:
        return ROLE_SKILLS_MAP[best_key]

    # Fallback: check individual words
    for key in ROLE_SKILLS_MAP:
        if any(word in role_lower for word in key.split()):
            return ROLE_SKILLS_MAP[key]

    return ROLE_SKILLS_MAP["software engineer"]


def _role_context_hint(target_role: str) -> str:
    role_lower = target_role.lower()
    if "performance" in role_lower:
        return (
            "Focus on performance testing and engineering: load/stress testing, "
            "APM/observability, profiling, capacity planning, JVM/GC, Linux, "
            "networking, SQL, scripting, CI/CD, and tools like JMeter, k6, "
            "Gatling, Locust, Grafana, Prometheus, New Relic, Datadog. "
            "Avoid ML/AI skills unless explicitly required by the role."
        )
    return ""


def _is_role_aligned(target_role: str, skills: List[str]) -> bool:
    """Basic guard against unrelated domain skills in gaps/requirements."""
    role_lower = (target_role or "").lower()
    if not skills:
        return False

    if "performance" in role_lower:
        banned = {
            "machine learning", "deep learning", "nlp", "tensorflow", "pytorch",
            "langchain", "openai", "llm", "computer vision",
        }
        skills_lower = {s.lower() for s in skills}
        return not any(b in skills_lower for b in banned)

    return True


def _skill_in_text(skill: str, text: str) -> bool:
    if not skill or not text:
        return False
    if skill.lower() in text.lower():
        return True
    pattern = r"\b" + re.escape(skill) + r"\b"
    return re.search(pattern, text, re.IGNORECASE) is not None


def _filter_gaps(raw_gaps: List[str], current_lower: set, resume_text: Optional[str]) -> List[str]:
    resume_text = resume_text or ""
    return [g for g in raw_gaps if g and g.lower() not in current_lower and not _skill_in_text(g, resume_text)]


async def detect_skill_gaps(
    user_skills: List[str],
    target_role: str,
    github_skills: Optional[List[str]] = None,
    resume_text: Optional[str] = None,
) -> Dict[str, Any]:
    """Identify gaps between current skills and target role requirements."""
    all_skills = list(set(user_skills + (github_skills or [])))

    if not target_role or target_role.strip().lower() in ["", "suggest", "none"]:
        # Suggest roles based on skills
        try:
            from services.llm_service import chat_completion_json
            result = await chat_completion_json(
                messages=[
                    {"role": "system", "content": "Career advisor. Respond with valid JSON only."},
                    {"role": "user", "content": f"Skills: {', '.join(all_skills[:30])}\nSuggest 3 job roles.\nReturn: {{\"suggested_roles\": [{{\"role\": \"...\", \"description\": \"...\", \"match_percentage\": 80}}], \"recommended_role\": \"...\"}}"},
                ],
                provider="groq",
            )
            if result:
                result["mode"] = "role_suggestion"
                return result
        except Exception:
            pass

        # Static role suggestions
        skill_set = {s.lower() for s in all_skills}
        suggested = []
        if any(s in skill_set for s in ["tensorflow", "pytorch", "machine learning", "deep learning"]):
            suggested.append({"role": "ML/AI Engineer", "description": "Build and deploy ML models and AI systems.", "match_percentage": 88})
        if any(s in skill_set for s in ["langchain", "openai", "rag", "llm"]):
            suggested.append({"role": "Generative AI Engineer", "description": "Build LLM-powered applications and AI pipelines.", "match_percentage": 85})
        if any(s in skill_set for s in ["pandas", "numpy", "statistics", "data science"]):
            suggested.append({"role": "Data Scientist", "description": "Analyze data and build predictive models.", "match_percentage": 80})
        if any(s in skill_set for s in ["react", "javascript", "typescript"]):
            suggested.append({"role": "Frontend Developer", "description": "Build modern web UIs.", "match_percentage": 80})
        if any(s in skill_set for s in ["fastapi", "django", "node.js"]):
            suggested.append({"role": "Backend Developer", "description": "Design scalable APIs and server-side systems.", "match_percentage": 78})
        if not suggested:
            suggested = [{"role": "Software Engineer", "description": "General software development.", "match_percentage": 70}]

        return {
            "mode": "role_suggestion",
            "suggested_roles": suggested[:3],
            "recommended_role": suggested[0]["role"],
            "skill_gaps": [],
            "required_skills": [],
        }

    # Gap analysis for a specific role (Groq only)
    try:
        from services.llm_service import chat_completion_json
        role_hint = _role_context_hint(target_role)
        result = await chat_completion_json(
            messages=[
                {"role": "system", "content": "Career skill gap analyst. Respond with valid JSON only."},
                {"role": "user", "content": f"Target role: {target_role}\nCurrent skills: {', '.join(all_skills[:30])}\nRole context: {role_hint}\n\nReturn JSON: {{\"required_skills\": [...], \"skill_gaps\": [...], \"existing_relevant_skills\": [...], \"gap_severity\": \"low|medium|high\", \"readiness_percentage\": 0, \"priority_gaps\": [...]}}\nOnly include skills that are relevant to the target role. Avoid unrelated domains."},
            ],
            provider="groq",
        )
        if result.get("skill_gaps") is not None:
            combined = (result.get("required_skills") or []) + (result.get("skill_gaps") or [])
            if _is_role_aligned(target_role, combined):
                current_lower = {s.lower() for s in all_skills}
                gaps = _filter_gaps(result.get("skill_gaps") or [], current_lower, resume_text)
                result["skill_gaps"] = gaps
                result["mode"] = "gap_analysis"
                result["gaps_source"] = "groq"
                result["fallback_used"] = False
                return result
    except Exception as e:
        logger.warning(f"Groq gap analysis failed: {e}")

    fallback_gaps = [
        "Core programming fundamentals",
        "Data structures and algorithms",
        "SQL basics",
        "API design fundamentals",
        "Testing fundamentals",
    ]
    current_lower = {s.lower() for s in all_skills}
    fallback_gaps = _filter_gaps(fallback_gaps, current_lower, resume_text)
    return {
        "required_skills": [],
        "skill_gaps": fallback_gaps,
        "existing_relevant_skills": [],
        "gap_severity": "high",
        "readiness_percentage": 0,
        "priority_gaps": fallback_gaps[:5],
        "mode": "gap_analysis",
        "parsed_by": "generic_fallback",
        "gaps_source": "generic_fallback",
        "fallback_used": True,
    }


async def run_profiler_agent(
    resume_text: str,
    github_username: Optional[str],
    target_role: Optional[str],
) -> Dict[str, Any]:
    """Main profiler agent entrypoint."""
    logger.info(f"Profiler agent starting for role: '{target_role}'")

    resume_data = await extract_resume_data(resume_text)

    github_data = {}
    if github_username:
        logger.info(f"Analyzing GitHub: {github_username}")
        github_data = await analyze_github(github_username)

    all_skills = list(set(
        resume_data.get("skills", []) +
        github_data.get("skills_from_github", [])
    ))

    gap_data = await detect_skill_gaps(
        user_skills=resume_data.get("skills", []),
        target_role=target_role or "",
        github_skills=github_data.get("skills_from_github", []),
        resume_text=resume_text,
    )

    logger.info(f"Profiler complete: {len(all_skills)} skills, {len(gap_data.get('skill_gaps', []))} gaps")
    return {
        "resume": resume_data,
        "github": github_data,
        "all_skills": all_skills,
        "gap_analysis": gap_data,
    }

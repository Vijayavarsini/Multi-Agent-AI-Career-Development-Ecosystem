"""
Pydantic schemas for request/response validation
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, field_serializer


# ── Auth ──────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    email: EmailStr
    name: str
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class UserOut(BaseModel):
    id: int
    email: str
    name: str
    github_username: Optional[str] = None
    career_goal: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    name: Optional[str] = None
    github_username: Optional[str] = None
    career_goal: Optional[str] = None


# ── Resume ────────────────────────────────────────────────────────────────────
class ResumeOut(BaseModel):
    id: int
    filename: str
    skills: List[str]
    education: List[Dict]
    experience: List[Dict]
    projects: List[Dict]
    summary: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Agents ────────────────────────────────────────────────────────────────────
class AgentRequest(BaseModel):
    agent_type: str  # profiler, market_scout, strategist, scheduler
    payload: Optional[Dict[str, Any]] = {}


class AgentRunOut(BaseModel):
    id: int
    agent_name: str
    status: str
    output_data: Optional[str] = None
    duration_seconds: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    @field_serializer("created_at", "completed_at")
    def serialize_datetime(self, value, _info):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

    class Config:
        from_attributes = True


# ── Chat ──────────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    agent_type: Optional[str] = None
    sources: Optional[List[str]] = None


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    agent_type: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Roadmap ───────────────────────────────────────────────────────────────────
class RoadmapOut(BaseModel):
    id: int
    title: str
    content_json: str
    target_role: Optional[str]
    weeks: int
    created_at: datetime

    class Config:
        from_attributes = True


# ── Dashboard ─────────────────────────────────────────────────────────────────
class RoleSuggestion(BaseModel):
    role: str
    description: str
    match_percentage: int

class SkillRadarPoint(BaseModel):
    skill: str
    level: int  # 0-100


class DashboardData(BaseModel):
    user: UserOut
    total_skills: int
    skill_gaps: List[str]
    recent_agent_runs: List[AgentRunOut]
    skill_radar: List[SkillRadarPoint]
    career_goal: Optional[str]
    github_repos_count: int
    roadmap_progress: int  # percentage
    suggested_roles: Optional[List[RoleSuggestion]] = None
    gaps_target_role: Optional[str] = None
    gaps_source: Optional[str] = None
    gaps_fallback_used: bool = False


# ── Schedule ──────────────────────────────────────────────────────────────────
class ScheduleRequest(BaseModel):
    weeks: int = 12
    hours_per_week: int = 10
    focus_areas: Optional[List[str]] = None

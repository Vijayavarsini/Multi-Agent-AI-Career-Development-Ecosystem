"""
Resume API - upload PDF and trigger profiler agent
The extraction works even without OpenAI API credits (regex fallback).
"""
import json
import logging
import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.deps import get_current_user
from db.database import get_db
from db.models import Resume, User, SkillProfile
from db.schemas import ResumeOut
from services.pdf_service import extract_text_from_pdf
from agents.profiler_agent import extract_resume_data
from core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/upload", response_model=ResumeOut)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload a resume PDF and extract structured data (works offline with regex fallback)"""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted",
        )

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large (max 10MB)",
        )

    # Save file to disk
    user_dir = Path(settings.UPLOAD_DIR) / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    file_path = str(user_dir / file.filename)
    with open(file_path, "wb") as f:
        f.write(content)
    logger.info(f"Resume saved: {file_path}")

    # Extract text from PDF
    extracted_text = extract_text_from_pdf(file_path)
    if not extracted_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract text from PDF. Ensure it is not a scanned/image-only PDF.",
        )

    # Extract structured data (LLM or regex fallback — never crashes)
    try:
        resume_data = await extract_resume_data(extracted_text)
    except Exception as e:
        logger.error(f"All parsers failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Resume parsing failed: {str(e)}"
        )

    # Save or update resume in DB
    new_resume = Resume(
        user_id=current_user.id,
        filename=file.filename,
        file_path=file_path,
        extracted_text=extracted_text[:5000],
        skills_json=json.dumps(resume_data.get("skills", [])),
        education_json=json.dumps(resume_data.get("education", [])),
        experience_json=json.dumps(resume_data.get("experience", [])),
        projects_json=json.dumps(resume_data.get("projects", [])),
        summary=resume_data.get("summary", ""),
    )
    db.add(new_resume)

    # Update or create skill profile
    sp_result = await db.execute(
        select(SkillProfile).where(SkillProfile.user_id == current_user.id)
    )
    skill_profile = sp_result.scalar_one_or_none()
    if not skill_profile:
        skill_profile = SkillProfile(user_id=current_user.id)
        db.add(skill_profile)
    skill_profile.skills_json = json.dumps(resume_data.get("skills", []))

    # Save skills to vector memory (best-effort)
    try:
        from memory.vector_store import UserMemory
        memory = UserMemory(current_user.id)
        memory.save_skill_profile(skills=resume_data.get("skills", []), skill_gaps=[])
    except Exception as me:
        logger.warning(f"Memory save skipped: {me}")

    await db.flush()
    await db.refresh(new_resume)

    parsed_by = resume_data.get("parsed_by", "unknown")
    logger.info(f"Resume processed for user {current_user.id} via {parsed_by}: {len(resume_data.get('skills',[]))} skills")

    return ResumeOut(
        id=new_resume.id,
        filename=new_resume.filename,
        skills=new_resume.skills,
        education=new_resume.education,
        experience=new_resume.experience,
        projects=new_resume.projects,
        summary=new_resume.summary or f"Resume parsed via {parsed_by}. {len(resume_data.get('skills',[]))} skills detected.",
        created_at=new_resume.created_at,
    )


@router.get("/latest", response_model=ResumeOut)
async def get_latest_resume(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the most recent resume for the current user"""
    result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
    )
    resume = result.scalar_one_or_none()
    if not resume:
        raise HTTPException(status_code=404, detail="No resume found")

    return ResumeOut(
        id=resume.id,
        filename=resume.filename,
        skills=resume.skills,
        education=resume.education,
        experience=resume.experience,
        projects=resume.projects,
        summary=resume.summary,
        created_at=resume.created_at,
    )

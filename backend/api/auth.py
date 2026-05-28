"""
Authentication API routes: register, login, profile management
"""
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.database import get_db
from db.models import User, Resume, SkillProfile
from db.schemas import UserRegister, UserLogin, Token, UserOut, UserUpdate
from core.security import get_password_hash, verify_password, create_access_token
from api.deps import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user account"""
    # Check if email already exists
    result = await db.execute(select(User).where(User.email == user_data.email))
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    # Create new user
    hashed_pw = get_password_hash(user_data.password)
    new_user = User(
        email=user_data.email,
        name=user_data.name,
        hashed_password=hashed_pw,
    )
    db.add(new_user)
    await db.flush()
    await db.refresh(new_user)

    # Generate token
    token = create_access_token(data={"sub": str(new_user.id)})
    logger.info(f"New user registered: {user_data.email}")

    return Token(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(new_user),
    )


@router.post("/login", response_model=Token)
async def login(credentials: UserLogin, db: AsyncSession = Depends(get_db)):
    """Login with email and password"""
    result = await db.execute(select(User).where(User.email == credentials.email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    token = create_access_token(data={"sub": str(user.id)})
    logger.info(f"User logged in: {credentials.email}")

    return Token(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current user profile"""
    return UserOut.model_validate(current_user)


@router.put("/me", response_model=UserOut)
async def update_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    background_tasks: BackgroundTasks = None,
):
    """Update user profile"""
    if update_data.name is not None:
        current_user.name = update_data.name
    if update_data.github_username is not None:
        current_user.github_username = update_data.github_username
    if update_data.career_goal is not None:
        current_user.career_goal = update_data.career_goal

        # Save to vector memory
        from memory.vector_store import UserMemory
        memory = UserMemory(current_user.id)
        memory.save_goal(update_data.career_goal)

        # Refresh role-specific gaps using Groq
        try:
            res_result = await db.execute(
                select(Resume)
                .where(Resume.user_id == current_user.id)
                .order_by(Resume.created_at.desc())
                .limit(1)
            )
            resume = res_result.scalars().first()

            sp_result = await db.execute(
                select(SkillProfile).where(SkillProfile.user_id == current_user.id)
            )
            skill_profile = sp_result.scalars().first()
            if not skill_profile:
                skill_profile = SkillProfile(user_id=current_user.id)
                db.add(skill_profile)

            if skill_profile.skills_json:
                current_skills = json.loads(skill_profile.skills_json)
            elif resume:
                current_skills = resume.skills
            else:
                current_skills = []

            from agents.profiler_agent import detect_skill_gaps
            gap_data = await detect_skill_gaps(
                user_skills=current_skills,
                target_role=update_data.career_goal,
                resume_text=(resume.extracted_text if resume else ""),
            )
            skill_profile.skill_gaps_json = json.dumps(gap_data.get("skill_gaps", []))
            skill_profile.target_role = update_data.career_goal
            skill_profile.trending_skills_json = json.dumps({
                "gaps_source": gap_data.get("gaps_source"),
                "fallback_used": bool(gap_data.get("fallback_used")),
                "target_role": update_data.career_goal,
            })
        except Exception as e:
            logger.warning(f"Role gap refresh failed: {e}")

        # Schedule background work to run profiler + strategist to generate roadmap
        try:
            from db.database import AsyncSessionLocal
            from agents.profiler_agent import run_profiler_agent
            from agents.strategist_agent import run_strategist_agent
            import asyncio

            def _schedule_agents(u_id, role_name):
                async def _runner():
                    async with AsyncSessionLocal() as session:
                        try:
                            # fetch resume
                            from sqlalchemy import select
                            from db.models import User, Resume, SkillProfile, Roadmap

                            res = await session.execute(
                                select(Resume).where(Resume.user_id == u_id).order_by(Resume.created_at.desc()).limit(1)
                            )
                            resume = res.scalars().first()

                            # Run profiler
                            prof_result = await run_profiler_agent(
                                resume_text=(resume.extracted_text if resume else ""),
                                github_username=None,
                                target_role=role_name,
                            )

                            # upsert skill_profile
                            sp_res = await session.execute(select(SkillProfile).where(SkillProfile.user_id == u_id))
                            sp = sp_res.scalars().first()
                            if not sp:
                                sp = SkillProfile(user_id=u_id)
                                session.add(sp)

                            all_skills = prof_result.get("all_skills", [])
                            sp.skills_json = json.dumps(all_skills)
                            gap_data = prof_result.get("gap_analysis", {})
                            sp.skill_gaps_json = json.dumps(gap_data.get("skill_gaps", []))
                            sp.target_role = role_name
                            sp.trending_skills_json = json.dumps({
                                "gaps_source": gap_data.get("gaps_source"),
                                "fallback_used": bool(gap_data.get("fallback_used")),
                                "target_role": role_name,
                            })

                            # Run strategist to build roadmap
                            from typing import Any
                            user_res = await session.execute(select(User).where(User.id == u_id))
                            user = user_res.scalar_one_or_none()
                            strategist_res = await run_strategist_agent(
                                user_name=(user.name if user else ""),
                                target_role=role_name,
                                current_skills=all_skills,
                                skill_gaps=json.loads(sp.skill_gaps_json or "[]"),
                                weeks=12,
                            )

                            roadmap_data = strategist_res.get("roadmap", {})
                            rm = Roadmap(
                                user_id=u_id,
                                title=roadmap_data.get("title", f"Roadmap for {role_name}"),
                                content_json=json.dumps(strategist_res),
                                target_role=role_name,
                                weeks=roadmap_data.get("weeks", 12),
                            )
                            session.add(rm)
                            await session.commit()
                        except Exception:
                            try:
                                await session.rollback()
                            except Exception:
                                pass

                try:
                    asyncio.create_task(_runner())
                except Exception:
                    # fallback if no running loop: schedule with ensure_future
                    asyncio.get_event_loop().create_task(_runner())

            if background_tasks is not None:
                background_tasks.add_task(_schedule_agents, current_user.id, update_data.career_goal)
            else:
                _schedule_agents(current_user.id, update_data.career_goal)
        except Exception:
            logger.exception("Failed scheduling background agents")

    await db.flush()
    await db.refresh(current_user)
    return UserOut.model_validate(current_user)

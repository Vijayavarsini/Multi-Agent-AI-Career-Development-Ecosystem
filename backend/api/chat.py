"""
Chat API - conversational interface with memory
"""
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from api.deps import get_current_user
from db.database import get_db
from db.models import ChatMessage, User, Resume, SkillProfile
from db.schemas import ChatRequest, ChatResponse, ChatMessageOut
from agents.chat_agent import run_chat_agent

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a message to the AI career coach"""
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.desc())
        .limit(20)
    )
    history = list(reversed(history_result.scalars().all()))
    conversation_history = [{"role": m.role, "content": m.content} for m in history]

    user_context = {"career_goal": current_user.career_goal or ""}

    # FIX: use scalars().first()
    res_result = await db.execute(
        select(Resume)
        .where(Resume.user_id == current_user.id)
        .order_by(Resume.created_at.desc())
        .limit(1)
    )
    resume = res_result.scalars().first()
    if resume:
        user_context["skills"] = resume.skills

    sp_result = await db.execute(
        select(SkillProfile).where(SkillProfile.user_id == current_user.id)
    )
    sp = sp_result.scalars().first()
    if sp:
        user_context["skill_gaps"] = json.loads(sp.skill_gaps_json or "[]")

    result = await run_chat_agent(
        user_id=current_user.id,
        user_name=current_user.name,
        message=request.message,
        conversation_history=conversation_history,
        user_context=user_context,
    )

    user_msg = ChatMessage(user_id=current_user.id, role="user", content=request.message)
    assistant_msg = ChatMessage(
        user_id=current_user.id, role="assistant",
        content=result["response"], agent_type=result.get("agent_type"),
    )
    db.add(user_msg)
    db.add(assistant_msg)
    await db.flush()

    return ChatResponse(
        response=result["response"],
        agent_type=result.get("agent_type"),
        sources=result.get("sources", []),
    )


@router.get("/history", response_model=list[ChatMessageOut])
async def get_chat_history(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.user_id == current_user.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(limit)
    )
    messages = result.scalars().all()
    return [ChatMessageOut.model_validate(m) for m in messages]


@router.delete("/history")
async def clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import delete
    await db.execute(delete(ChatMessage).where(ChatMessage.user_id == current_user.id))
    await db.flush()
    return {"message": "Chat history cleared"}

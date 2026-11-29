from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.services.voice_agent_service import (
    VoiceCommandRequest,
    VoiceCommandResponse,
    voice_agent_service,
)

router = APIRouter(
    prefix="/voice",
    tags=["NEXORA Voice Agent"],
)


class WelcomeGreetingResponse(BaseModel):
    message: str
    username: str | None = None


@router.post("/command", response_model=VoiceCommandResponse)
def process_voice_command(
    request: VoiceCommandRequest,
    authorization: str | None = Header(default=None),
):
    """
    Processes an authenticated voice transcript or query,
    executes authorized tools, and returns a natural voice response.
    """
    try:
        token = None
        if authorization:
            token = authorization.replace("Bearer ", "").strip()

        return voice_agent_service.process_voice_command(
            message=request.message,
            auth_token=token,
            user_context=request.user_context,
            conversation_history=request.conversation_history,
            session_id=request.session_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Voice agent error: {exc}",
        ) from exc


@router.post("/welcome", response_model=WelcomeGreetingResponse)
def get_welcome_greeting(
    user_context: dict[str, Any] | None = None,
):
    """
    Returns an appropriate personalized welcome greeting message.
    """
    first_name = ""
    if user_context and isinstance(user_context, dict):
        first_name = user_context.get("first_name", "").strip()

    if first_name:
        greeting = f"Welcome to NEXORA, {first_name}! Your intelligent workspace is ready. How can I help you today?"
    else:
        greeting = "Welcome to NEXORA! Your intelligent workspace is ready. How can I help you today?"

    return WelcomeGreetingResponse(message=greeting, username=first_name or None)

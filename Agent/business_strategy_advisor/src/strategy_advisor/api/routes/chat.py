"""Conversational chat route."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..dependencies import api_key_dependency
from ..schemas import ChatRequestIn
from ...integrations.erp_identity import resolve_identity
from ...application.chat.chat_orchestrator import ChatOrchestrator

router = APIRouter(dependencies=[Depends(api_key_dependency)])


def _resolve_business_id(request: Request, hint: str) -> str:
    token = request.cookies.get("token")
    ident = resolve_identity(token, hint)
    return ident["business_id"]


@router.post("/v1/chat")
def chat(payload: ChatRequestIn, request: Request):
    resolved = payload.business_id or _resolve_business_id(request, "")
    orchestrator = ChatOrchestrator()
    return orchestrator.handle(resolved, None, payload.message, payload.conversation_id)


@router.get("/v1/conversations")
def list_conversations(request: Request, business_id: str = ""):
    resolved = business_id or _resolve_business_id(request, "")
    from ...persistence.repositories import ConversationRepository
    return ConversationRepository().list_conversations(resolved)


@router.delete("/v1/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, request: Request, business_id: str = ""):
    resolved = business_id or _resolve_business_id(request, "")
    from ...persistence.repositories import ConversationRepository
    ok = ConversationRepository().delete(conversation_id, resolved)
    return {"deleted": ok, "conversation_id": conversation_id}


@router.patch("/v1/conversations/{conversation_id}")
def rename_conversation(conversation_id: str, request: Request, title: str = "", business_id: str = ""):
    resolved = business_id or _resolve_business_id(request, "")
    from ...persistence.repositories import ConversationRepository
    ok = ConversationRepository().rename(conversation_id, resolved, title)
    return {"renamed": ok, "conversation_id": conversation_id, "title": title}


@router.get("/v1/conversations/{conversation_id}/messages")
def get_messages(conversation_id: str, request: Request, business_id: str = ""):
    resolved = business_id or _resolve_business_id(request, "")
    from ...persistence.repositories import ConversationRepository
    repo = ConversationRepository()
    if not repo.exists(conversation_id, resolved):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Conversation not found")
    return repo.list_messages(conversation_id, resolved)
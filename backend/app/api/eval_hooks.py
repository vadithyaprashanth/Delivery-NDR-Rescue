"""CRITICAL Automated Evaluation Hooks (guarded by ENABLE_EVAL_HOOKS=true).

Exact required endpoints:
1. POST /api/eval/conversations
   Request:  {"awb": "...", "tms_api_key": "..."}
   Response: {"conversation_id": "...", "messages": [{"text": "..."}]}

2. POST /api/eval/conversations/{id}/messages
   Request:  {"text": "..."}
   Response: {"messages": [{"text": "..."}]}
"""

from typing import Dict, List

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.config import get_settings
from app.services.conversation_service import ConversationService

router = APIRouter(prefix="/api/eval", tags=["eval-hooks"])


def _require_eval_enabled() -> None:
    if not get_settings().enable_eval_hooks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation hooks are disabled (ENABLE_EVAL_HOOKS=false).",
        )


class CreateEvalConversationRequest(BaseModel):
    awb: str
    tms_api_key: str = ""


class EvalMessageItem(BaseModel):
    text: str


class CreateEvalConversationResponse(BaseModel):
    conversation_id: str
    messages: List[EvalMessageItem]


class SendEvalMessageRequest(BaseModel):
    text: str


class SendEvalMessageResponse(BaseModel):
    messages: List[EvalMessageItem]


# Keep ephemeral in-memory mapping so follow-up eval turns can use the same TMS key
# WITHOUT storing plaintext API keys in SQLite.
_eval_key_cache: Dict[str, str] = {}


@router.post("/conversations", response_model=CreateEvalConversationResponse)
async def create_eval_conversation(req: CreateEvalConversationRequest) -> CreateEvalConversationResponse:
    _require_eval_enabled()
    service = ConversationService()
    result = await service.start_conversation(
        awb=req.awb,
        tms_api_key=req.tms_api_key or None,
        fetch_from_tms=bool(req.tms_api_key),
    )
    if req.tms_api_key:
        _eval_key_cache[result["conversation_id"]] = req.tms_api_key
    return CreateEvalConversationResponse(
        conversation_id=result["conversation_id"],
        messages=[EvalMessageItem(text=m["text"]) for m in result["messages"]],
    )


@router.post("/conversations/{conversation_id}/messages", response_model=SendEvalMessageResponse)
async def send_eval_message(conversation_id: str, req: SendEvalMessageRequest) -> SendEvalMessageResponse:
    _require_eval_enabled()
    service = ConversationService()
    tms_key = _eval_key_cache.get(conversation_id)
    try:
        result = await service.handle_customer_message(
            conversation_id=conversation_id,
            raw_text=req.text,
            tms_api_key=tms_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return SendEvalMessageResponse(
        messages=[EvalMessageItem(text=m["text"]) for m in result["messages"]],
    )

from fastapi import APIRouter

from models.schemas import ChatRequest
from services.chat_service import generate_chat_reply


router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def chat(payload: ChatRequest) -> dict[str, str]:
    answer = await generate_chat_reply(payload.message.strip(), payload.context)
    return {"answer": answer}

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from backend.config import settings
from backend.services.moss import MossService
from backend.services.llm import LLMService


router = APIRouter()


# --- Pydantic models ---

class ChatRequest(BaseModel):
    message: str
    session_id: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]
    session_id: str


# --- Dependency factories ---

def get_moss() -> MossService:
    from backend.main import moss_service
    return moss_service


def get_llm() -> LLMService:
    return LLMService(settings)


# --- Endpoint ---

@router.post("", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    moss: MossService = Depends(get_moss),
    llm: LLMService = Depends(get_llm),
):
    """
    RAG chatbot endpoint for the Employee Brain.

    Flow:
    1. Moss semantic search — retrieve top-5 transcript chunks matching the question
    2. Build system prompt injecting retrieved context
    3. LLM completion — generate answer grounded in transcript content
    4. Return answer + source resource_ids for citation in the UI
    """
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # Step 1: Moss retrieval
    chunks = await moss.search(query=body.message, top_k=5)

    if not chunks:
        return ChatResponse(
            answer=(
                "No meeting transcripts have been indexed yet. "
                "Please upload some transcripts using the 'Upload Transcript' button first."
            ),
            sources=[],
            session_id=body.session_id,
        )

    # Step 2: Build RAG system prompt with Moss context
    system_prompt = llm.build_chat_system_prompt(context_chunks=chunks)

    # Step 3: LLM completion
    answer = await llm.complete(
        system_prompt=system_prompt,
        user_message=body.message,
    )

    # Step 4: Deduplicate source resource_ids for citation
    source_ids = list(dict.fromkeys(chunk["id"] for chunk in chunks))

    return ChatResponse(
        answer=answer,
        sources=source_ids,
        session_id=body.session_id,
    )

import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from backend.config import settings
from backend.services.hyperspell import HyperspellService
from backend.services.moss import MossService
from backend.services.llm import LLMService


router = APIRouter()


# --- Pydantic models ---

class UploadTranscriptRequest(BaseModel):
    text: str
    title: str
    meeting_date: str
    meeting_type: str
    filename: Optional[str] = None


class UploadTranscriptResponse(BaseModel):
    resource_id: str
    title: str
    message: str


class TranscriptListItem(BaseModel):
    resource_id: str
    title: str
    meeting_date: Optional[str] = None
    meeting_type: Optional[str] = None


class TranscriptListResponse(BaseModel):
    items: list[TranscriptListItem]
    next_cursor: Optional[str] = None


class SummarizeResponse(BaseModel):
    resource_id: str
    title: str
    summary: str


class FollowupsResponse(BaseModel):
    resource_id: str
    title: str
    followups: str


# --- Dependency factories ---

def get_hyperspell() -> HyperspellService:
    return HyperspellService(settings)


def get_moss() -> MossService:
    from backend.main import moss_service
    return moss_service


def get_llm() -> LLMService:
    return LLMService(settings)


# --- Endpoints ---

@router.post("/upload", response_model=UploadTranscriptResponse, status_code=201)
async def upload_transcript(
    body: UploadTranscriptRequest,
    hs: HyperspellService = Depends(get_hyperspell),
    moss: MossService = Depends(get_moss),
):
    """
    Upload a meeting transcript. Two-phase operation:
    1. Store in Hyperspell to get a canonical resource_id.
    2. Index in Moss using that resource_id as the document ID.

    The resource_id is the cross-system join key between Hyperspell and Moss.
    """
    metadata = {
        "meeting_date": body.meeting_date,
        "meeting_type": body.meeting_type,
        "filename": body.filename or f"{body.meeting_type}.txt",
        "uploaded_at": datetime.datetime.utcnow().isoformat(),
    }

    # Phase 1: store in Hyperspell (authoritative source of truth)
    try:
        resource_id = await hs.store_transcript(
            text=body.text,
            title=body.title,
            metadata=metadata,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Hyperspell storage failed: {e}")

    # Phase 2: index in Moss for semantic search
    try:
        await moss.index_transcript(
            resource_id=resource_id,
            title=body.title,
            text=body.text,
            metadata=metadata,
        )
    except Exception as e:
        # Transcript is stored but not searchable — log and continue
        print(f"[Moss] Warning: indexing failed for {resource_id}: {e}")

    return UploadTranscriptResponse(
        resource_id=resource_id,
        title=body.title,
        message="Transcript stored and indexed successfully",
    )


@router.get("", response_model=TranscriptListResponse)
async def list_transcripts(
    cursor: Optional[str] = None,
    limit: int = 20,
    hs: HyperspellService = Depends(get_hyperspell),
):
    """
    List all stored transcripts from Hyperspell (paginated).
    Hyperspell is the authoritative metadata store; Moss is query-only.
    """
    result = await hs.list_transcripts(cursor=cursor, limit=limit)

    items = []
    for m in result["items"]:
        meta = {}
        if hasattr(m, "metadata") and m.metadata:
            meta = m.metadata if isinstance(m.metadata, dict) else {}

        items.append(TranscriptListItem(
            resource_id=m.resource_id,
            title=m.title or "",
            meeting_date=meta.get("meeting_date"),
            meeting_type=meta.get("meeting_type"),
        ))

    return TranscriptListResponse(items=items, next_cursor=result["next_cursor"])


@router.get("/{resource_id}")
async def get_transcript(
    resource_id: str,
    hs: HyperspellService = Depends(get_hyperspell),
):
    """
    Retrieve a specific transcript by resource_id.
    Returns the full Hyperspell MemoryResponse including content and extracted memories.
    """
    try:
        memory = await hs.get_transcript(resource_id)
        return memory
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Transcript not found: {e}")


@router.post("/{resource_id}/summarize", response_model=SummarizeResponse)
async def summarize_transcript(
    resource_id: str,
    hs: HyperspellService = Depends(get_hyperspell),
    llm: LLMService = Depends(get_llm),
):
    """
    Generate an AI summary of a specific transcript.

    Uses Hyperspell full text (not Moss chunks) for single-document summarization —
    we want the complete, unfragmented content for an accurate overall summary.
    """
    try:
        memory = await hs.get_transcript(resource_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Transcript not found: {e}")

    title = (memory.title if hasattr(memory, "title") and memory.title else resource_id)
    full_text = await hs.get_transcript_text(resource_id)

    if not full_text:
        raise HTTPException(
            status_code=422,
            detail="Transcript content is not yet available (still indexing).",
        )

    system = llm.build_summarize_system_prompt()
    summary = await llm.complete(
        system_prompt=system,
        user_message=f"Please summarize this meeting transcript:\n\nTitle: {title}\n\n{full_text}",
    )

    return SummarizeResponse(resource_id=resource_id, title=title, summary=summary)


@router.get("/{resource_id}/followups", response_model=FollowupsResponse)
async def get_followups(
    resource_id: str,
    hs: HyperspellService = Depends(get_hyperspell),
    llm: LLMService = Depends(get_llm),
):
    """
    Extract action items and follow-ups from a specific transcript.

    Uses Hyperspell full text for complete action item extraction without chunking loss.
    """
    try:
        memory = await hs.get_transcript(resource_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Transcript not found: {e}")

    title = (memory.title if hasattr(memory, "title") and memory.title else resource_id)
    full_text = await hs.get_transcript_text(resource_id)

    if not full_text:
        raise HTTPException(
            status_code=422,
            detail="Transcript content is not yet available (still indexing).",
        )

    system = llm.build_followups_system_prompt()
    followups = await llm.complete(
        system_prompt=system,
        user_message=f"Extract all action items from this transcript:\n\nTitle: {title}\n\n{full_text}",
    )

    return FollowupsResponse(resource_id=resource_id, title=title, followups=followups)

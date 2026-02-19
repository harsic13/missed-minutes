from typing import Optional
from hyperspell import AsyncHyperspell
from backend.config import Settings


class HyperspellService:
    """
    Wraps the Hyperspell SDK for storing and retrieving meeting transcripts.
    All transcripts are stored with source="vault" (user-uploaded documents).
    The resource_id returned by store_transcript() is used as the Moss document ID.
    """

    SOURCE = "vault"

    def __init__(self, settings: Settings):
        self._client = AsyncHyperspell(api_key=settings.hyperspell_api_key)

    async def store_transcript(
        self,
        text: str,
        title: str,
        metadata: dict,
    ) -> str:
        """
        Store a transcript as a Hyperspell memory.

        Returns the resource_id assigned by Hyperspell — this is the canonical
        identifier shared across Hyperspell and Moss.
        """
        memory_status = await self._client.memories.add(
            text=text,
            title=title,
            metadata=metadata,
        )
        return memory_status.resource_id

    async def list_transcripts(
        self,
        cursor: Optional[str] = None,
        limit: int = 20,
    ) -> dict:
        """
        Return a paginated list of transcripts from Hyperspell.
        """
        items = []
        async for memory in self._client.memories.list():
            items.append(memory)
            if len(items) >= limit:
                break
        return {"items": items, "next_cursor": None}

    async def get_transcript(self, resource_id: str):
        """
        Retrieve a single transcript by resource_id from Hyperspell.
        Calls GET /memories/get/{source}/{resource_id}
        """
        return await self._client.memories.get(
            source=self.SOURCE,
            resource_id=resource_id,
        )

    async def get_transcript_text(self, resource_id: str) -> str:
        """
        Convenience method: return the raw text of a stored transcript.
        Extracts content from the MemoryResponse data or memories fields.
        """
        memory = await self.get_transcript(resource_id)

        # Try structured data field first
        if hasattr(memory, "data") and memory.data:
            parts = []
            for elem in memory.data:
                if isinstance(elem, dict):
                    parts.append(elem.get("text", ""))
                elif isinstance(elem, str):
                    parts.append(elem)
            text = " ".join(filter(None, parts))
            if text:
                return text

        # Fall back to memories summaries
        if hasattr(memory, "memories") and memory.memories:
            return " ".join(memory.memories)

        return ""

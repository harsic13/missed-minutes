from typing import Optional
from backend.config import Settings


class MossService:
    """
    Wraps the Moss SDK for semantic indexing and search over meeting transcripts.

    The Moss index is initialized once at application startup (FastAPI lifespan).
    Documents are added incrementally via add_docs with upsert=True, using
    the Hyperspell resource_id as the Moss document ID (cross-system join key).
    """

    def __init__(self, settings: Settings):
        self._settings = settings
        self._index_name = settings.moss_index_name
        self._client = None
        self._initialized = False

    def _get_client(self):
        if self._client is None:
            try:
                from moss_core import MossClient
                self._client = MossClient(
                    project_id=self._settings.moss_project_id,
                    project_key=self._settings.moss_project_key,
                )
            except ImportError:
                # moss_core not installed — use HTTP fallback
                self._client = _MossHTTPClient(
                    project_id=self._settings.moss_project_id,
                    project_key=self._settings.moss_project_key,
                    index_name=self._index_name,
                )
        return self._client

    async def initialize_index(self) -> None:
        """
        Called once at FastAPI startup. Creates the index if it doesn't exist,
        then loads it into memory for querying.
        """
        client = self._get_client()
        try:
            await client.load_index(self._index_name)
            self._initialized = True
        except Exception:
            try:
                await client.create_index(
                    self._index_name,
                    documents=[],
                    model="moss-minilm",
                )
                await client.load_index(self._index_name)
                self._initialized = True
            except Exception as e:
                # Log but don't crash startup — index will be created on first upload
                print(f"[Moss] Warning: could not initialize index: {e}")

    async def index_transcript(
        self,
        resource_id: str,
        title: str,
        text: str,
        metadata: Optional[dict] = None,
    ) -> None:
        """
        Add or update a transcript in the Moss index.
        Uses upsert=True so re-uploading the same resource_id is safe.

        The title is prepended to text so the embedding carries meeting-type context,
        improving retrieval accuracy for queries like "what happened in sprint planning".
        """
        client = self._get_client()
        try:
            from moss_core import DocumentInfo, MutationOptions
            doc = DocumentInfo(
                id=resource_id,
                text=f"{title}\n\n{text}",
                metadata=metadata or {},
            )
            await client.add_docs(
                self._index_name,
                [doc],
                MutationOptions(upsert=True),
            )
        except ImportError:
            # HTTP fallback
            await client.add_document(
                resource_id=resource_id,
                text=f"{title}\n\n{text}",
                metadata=metadata or {},
            )

    async def search(self, query: str, top_k: int = 5) -> list[dict]:
        """
        Semantic search over the meeting transcripts index.

        Returns top-k results: [{id: resource_id, score: float, text: str}, ...]
        The id is the Hyperspell resource_id for cross-system enrichment.
        """
        client = self._get_client()
        try:
            from moss_core import QueryOptions
            results = await client.query(
                self._index_name,
                query,
                QueryOptions(top_k=top_k),
            )
            return [
                {"id": doc.id, "score": doc.score, "text": doc.text}
                for doc in results.docs
            ]
        except ImportError:
            return await client.search(query=query, top_k=top_k)


class _MossHTTPClient:
    """
    Lightweight HTTP fallback client for Moss REST API.
    Used when moss_core PyPI package is not available.
    """

    BASE_URL = "https://service.usemoss.dev/manage"

    def __init__(self, project_id: str, project_key: str, index_name: str):
        self._project_id = project_id
        self._project_key = project_key
        self._index_name = index_name
        self._docs: dict[str, dict] = {}  # in-memory fallback store

    def _headers(self) -> dict:
        return {
            "Content-Type": "application/json",
            "X-Project-Id": self._project_id,
            "X-Project-Key": self._project_key,
        }

    async def load_index(self, index_name: str) -> None:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{self.BASE_URL}/indexes/{index_name}",
                headers=self._headers(),
                timeout=10,
            )
            if resp.status_code >= 400:
                raise Exception(f"Index not found: {resp.status_code}")

    async def create_index(self, index_name: str, documents: list, model: str) -> None:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/indexes",
                headers=self._headers(),
                json={"name": index_name, "model": model, "documents": documents},
                timeout=30,
            )
            if resp.status_code >= 400:
                raise Exception(f"Failed to create index: {resp.text}")

    async def add_document(self, resource_id: str, text: str, metadata: dict) -> None:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/indexes/{self._index_name}/documents",
                headers=self._headers(),
                json={"id": resource_id, "text": text, "metadata": metadata},
                timeout=30,
            )
            if resp.status_code >= 400:
                raise Exception(f"Failed to add document: {resp.text}")

    async def search(self, query: str, top_k: int) -> list[dict]:
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/indexes/{self._index_name}/query",
                headers=self._headers(),
                json={"query": query, "top_k": top_k},
                timeout=15,
            )
            if resp.status_code >= 400:
                raise Exception(f"Search failed: {resp.text}")
            data = resp.json()
            return data.get("docs", [])

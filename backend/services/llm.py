from backend.config import Settings


class LLMService:
    """
    Abstraction over OpenAI and Anthropic for meeting-related completions.
    Provider is selected via LLM_PROVIDER env var (default: "openai").
    """

    def __init__(self, settings: Settings):
        self._settings = settings
        self._provider = settings.llm_provider

    async def complete(self, system_prompt: str, user_message: str) -> str:
        """
        Send a chat completion request to the configured LLM.
        Returns the assistant's text response.
        """
        if self._provider == "anthropic":
            return await self._complete_anthropic(system_prompt, user_message)
        return await self._complete_openai(system_prompt, user_message)

    async def _complete_openai(self, system_prompt: str, user_message: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._settings.openai_api_key)
        response = await client.chat.completions.create(
            model=self._settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content

    async def _complete_anthropic(self, system_prompt: str, user_message: str) -> str:
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self._settings.anthropic_api_key)
        response = await client.messages.create(
            model=self._settings.anthropic_model,
            max_tokens=2048,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        return response.content[0].text

    def build_chat_system_prompt(self, context_chunks: list[dict]) -> str:
        """
        Build a RAG system prompt injecting Moss-retrieved transcript excerpts.
        Each chunk: {id: resource_id, score: float, text: str}
        """
        if not context_chunks:
            return (
                "You are an AI assistant for the 'Missed Minutes' application. "
                "No meeting transcripts are available yet. Politely let the employee know "
                "they need to upload transcripts before you can answer questions."
            )

        context_text = "\n\n---\n\n".join(
            f"[Meeting Transcript — ID: {chunk['id']}]\n{chunk['text']}"
            for chunk in context_chunks
        )
        return (
            "You are an AI assistant for the 'Missed Minutes' application — an Employee Brain "
            "that helps employees catch up on meetings they missed.\n\n"
            "Answer questions based ONLY on the meeting transcript excerpts below. "
            "If the answer is not in the transcripts, say so clearly rather than guessing. "
            "Be concise and factual. Reference specific people, decisions, and action items "
            "from the transcripts when relevant.\n\n"
            f"MEETING TRANSCRIPT CONTEXT:\n\n{context_text}"
        )

    def build_summarize_system_prompt(self) -> str:
        return (
            "You are an AI assistant specializing in meeting summaries for the 'Missed Minutes' "
            "Employee Brain application.\n\n"
            "Given a meeting transcript, produce a concise, structured summary with these sections:\n"
            "1. **Overview** — 2-3 sentences describing the meeting purpose and outcome\n"
            "2. **Key Decisions** — bullet list of decisions made\n"
            "3. **Topics Discussed** — bullet list of main topics covered\n"
            "4. **Open Questions** — items that were unresolved or need follow-up\n\n"
            "Be factual and reference specific details, names, and dates from the transcript."
        )

    def build_followups_system_prompt(self) -> str:
        return (
            "You are an AI assistant extracting action items from meeting transcripts for the "
            "'Missed Minutes' Employee Brain application.\n\n"
            "Extract ALL action items, follow-ups, and assigned tasks from the transcript. "
            "For each item provide:\n"
            "- **Owner**: the person responsible\n"
            "- **Task**: what they need to do\n"
            "- **Due date**: if mentioned, otherwise mark as 'Not specified'\n\n"
            "Format as a numbered list. If no action items are found, say so explicitly."
        )

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    hyperspell_api_key: str
    moss_project_id: str
    moss_project_key: str
    moss_index_name: str
    llm_provider: str
    openai_api_key: str
    anthropic_api_key: str
    openai_model: str
    anthropic_model: str
    cors_origins: list[str]


def get_settings() -> Settings:
    return Settings(
        hyperspell_api_key=os.environ["HYPERSPELL_API_KEY"],
        moss_project_id=os.environ["MOSS_PROJECT_ID"],
        moss_project_key=os.environ["MOSS_PROJECT_KEY"],
        moss_index_name=os.environ.get("MOSS_INDEX_NAME", "meeting-transcripts"),
        llm_provider=os.environ.get("LLM_PROVIDER", "openai").lower(),
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
        openai_model=os.environ.get("OPENAI_MODEL", "gpt-4o"),
        anthropic_model=os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-6"),
        cors_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(","),
    )


settings = get_settings()

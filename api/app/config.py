import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql://rag:rag-local-only@localhost:5432/rag")
    embed_model: str = os.getenv("EMBED_MODEL", "BAAI/bge-m3")
    embed_dim: int = int(os.getenv("EMBED_DIM", "1024"))
    rerank_model: str = os.getenv("RERANK_MODEL", "")   # optional cross-encoder; off by default (one answer model + one embedder)
    device: str = os.getenv("DEVICE", "auto")
    llm: str = os.getenv("LLM_PROVIDER", "ollama")                            # ollama | claude | openai | extractive
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
    openai_model: str = os.getenv("OPENAI_MODEL", "")
    min_relevance: float = float(os.getenv("MIN_RELEVANCE", "0.5"))            # best chunk: reranker probability, or embedding cosine without a reranker
    min_score: float = float(os.getenv("MIN_SCORE", "0.55"))                   # answer score below this goes to a person
    zendesk_url: str = os.getenv("ZENDESK_URL", "http://localhost:8099")
    zendesk_email: str = os.getenv("ZENDESK_EMAIL", "bot@example.com")
    zendesk_token: str = os.getenv("ZENDESK_TOKEN", "local-only")
    slack_url: str = os.getenv("SLACK_API_URL", "https://slack.com/api")
    slack_bot_token: str = os.getenv("SLACK_BOT_TOKEN", "")
    slack_signing_secret: str = os.getenv("SLACK_SIGNING_SECRET", "local-only-slack-secret")
    whatsapp_url: str = os.getenv("WHATSAPP_API_URL", "https://graph.facebook.com/v23.0")
    whatsapp_token: str = os.getenv("WHATSAPP_TOKEN", "")
    whatsapp_app_secret: str = os.getenv("WHATSAPP_APP_SECRET", "local-only-wa-secret")
    whatsapp_verify_token: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "local-only-verify")
    whatsapp_phone_id: str = os.getenv("WHATSAPP_PHONE_ID", "000000")
    docs_base_url: str = os.getenv("DOCS_BASE_URL", "https://docs.gitlab.com/")


settings = Settings()

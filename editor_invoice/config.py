import os
from dataclasses import dataclass


@dataclass
class Config:
    ai_endpoint: str = "http://localhost:11434/v1"
    ai_model: str = "llama3.1:8b"
    ai_timeout: int = 30

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            ai_endpoint=os.environ.get("EDITOR_INVOICE_AI_ENDPOINT", "http://localhost:11434/v1"),
            ai_model=os.environ.get("EDITOR_INVOICE_AI_MODEL", "llama3.1:8b"),
            ai_timeout=int(os.environ.get("EDITOR_INVOICE_AI_TIMEOUT", "30")),
        )


DEFAULT_CONFIG = Config.from_env()
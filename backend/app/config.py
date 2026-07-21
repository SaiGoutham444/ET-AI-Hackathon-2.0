from pathlib import Path
from pydantic_settings import BaseSettings

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Industrial Brain AI"
    plant_name: str = "OMEGA REFINERY"
    db_url: str = f"sqlite:///{ROOT / 'data' / 'industrial_brain.db'}"
    chroma_path: str = str(ROOT / "data" / "chroma")
    graph_path: str = str(ROOT / "data" / "graph.json")
    uploads_path: str = str(ROOT / "uploads")
    embed_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_fallback_model: str = "llama3.1:8b"
    use_llm: bool = True
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "*"]

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
Path(settings.uploads_path).mkdir(parents=True, exist_ok=True)
Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
(ROOT / "data").mkdir(parents=True, exist_ok=True)

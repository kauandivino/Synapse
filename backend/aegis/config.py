"""Configuração por variáveis de ambiente (12-factor), sem dependências extras."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger("aegis.config")

DEFAULT_LLM_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_LLM_MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b")
_DEV_SESSION_SECRET = "aegis-dev-only-insecure-secret-do-not-use-in-production"


def find_repo_root(start: Path | None = None) -> Path:
    """Sobe a partir de ``start`` até achar ``knowledge/manifest.json``."""
    origin = (start or Path(__file__)).resolve()
    for candidate in (origin, *origin.parents):
        if (candidate / "knowledge" / "manifest.json").is_file():
            return candidate
    raise RuntimeError("Raiz do repositório não encontrada (knowledge/manifest.json ausente).")


def load_dotenv(path: Path) -> None:
    """Carrega ``KEY=VALUE`` de um arquivo .env sem sobrescrever o ambiente."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "sim", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name, "").strip()
    return int(value) if value else default


def _env_float(name: str, default: float) -> float:
    value = os.environ.get(name, "").strip()
    return float(value) if value else default


@dataclass(frozen=True)
class Settings:
    env: str
    repo_root: Path
    knowledge_dir: Path
    fixtures_dir: Path
    reports_dir: Path
    session_secret: str
    session_secret_is_ephemeral: bool
    session_idle_ttl_s: int
    session_max_ttl_s: int
    llm_enabled: bool
    llm_base_url: str
    llm_api_key: str | None
    llm_models: tuple[str, ...]
    llm_timeout_s: float
    llm_reasoning_effort: str | None
    demo_access_code: str | None
    max_body_bytes: int
    rate_limit_per_minute: int
    extraction_mode: str = "hibrido"  # hibrido | llm | local

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def llm_configured(self) -> bool:
        return self.llm_enabled and bool(self.llm_api_key) and bool(self.llm_models)

    @property
    def demo_enabled(self) -> bool:
        """Modo demonstrativo: aberto em desenvolvimento, exige código em produção."""
        return (not self.is_production) or bool(self.demo_access_code)

    @classmethod
    def from_env(cls) -> "Settings":
        repo_root = find_repo_root()
        load_dotenv(repo_root / ".env")

        default_env = "production" if os.environ.get("VERCEL") == "1" else "development"
        env = os.environ.get("AEGIS_ENV", default_env).strip().lower()

        secret = os.environ.get("SESSION_SECRET", "").strip()
        ephemeral = False
        if not secret:
            if env == "production":
                logger.critical(
                    "SESSION_SECRET ausente em produção: usando segredo efêmero por instância. "
                    "Sessões podem expirar entre instâncias. Configure SESSION_SECRET."
                )
                secret = secrets.token_urlsafe(48)
                ephemeral = True
            else:
                secret = _DEV_SESSION_SECRET

        models_raw = os.environ.get("LLM_MODELS", "").strip()
        models = tuple(m.strip() for m in models_raw.split(",") if m.strip()) or DEFAULT_LLM_MODELS

        knowledge_dir = Path(os.environ.get("AEGIS_KNOWLEDGE_DIR", repo_root / "knowledge"))
        return cls(
            env=env,
            repo_root=repo_root,
            knowledge_dir=knowledge_dir,
            fixtures_dir=repo_root / "synthsafe" / "fixtures",
            reports_dir=repo_root / "synthsafe" / "reports",
            session_secret=secret,
            session_secret_is_ephemeral=ephemeral,
            session_idle_ttl_s=_env_int("SESSION_IDLE_TTL_S", 15 * 60),
            session_max_ttl_s=_env_int("SESSION_MAX_TTL_S", 60 * 60),
            llm_enabled=_env_bool("LLM_ENABLED", True),
            llm_base_url=os.environ.get("LLM_BASE_URL", DEFAULT_LLM_BASE_URL).rstrip("/"),
            llm_api_key=(os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY") or "").strip() or None,
            llm_models=models,
            llm_timeout_s=_env_float("LLM_TIMEOUT_S", 9.0),
            llm_reasoning_effort=(os.environ.get("LLM_REASONING_EFFORT", "low").strip() or None),
            demo_access_code=(os.environ.get("DEMO_ACCESS_CODE", "").strip() or None),
            max_body_bytes=_env_int("MAX_BODY_BYTES", 64 * 1024),
            rate_limit_per_minute=_env_int("RATE_LIMIT_PER_MINUTE", 60),
            extraction_mode=os.environ.get("EXTRACTION_MODE", "hibrido").strip().lower() or "hibrido",
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()

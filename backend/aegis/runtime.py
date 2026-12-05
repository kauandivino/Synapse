"""Montagem dos componentes do processo (singletons por instância)."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .affect.analyzer import AffectAnalyzer, load_affect_analyzer
from .config import Settings, get_settings
from .fortress.token import SessionCodec
from .knowledge.base import KnowledgeBase
from .knowledge.loader import load_knowledge_cached
from .llm.client import JsonLLM, OpenAICompatibleClient
from .ml.fact_model import LocalFactModel, load_fact_model
from .orchestrator import AegisOrchestrator
from .prism.extraction import FactExtractor


@dataclass(frozen=True)
class Runtime:
    settings: Settings
    kb: KnowledgeBase
    llm: JsonLLM | None
    local_model: LocalFactModel | None
    affect: AffectAnalyzer
    extractor: FactExtractor
    orchestrator: AegisOrchestrator


def build_runtime(
    settings: Settings,
    *,
    llm: JsonLLM | None = None,
    use_configured_llm: bool = True,
    use_local_model: bool = True,
) -> Runtime:
    kb = load_knowledge_cached(str(settings.knowledge_dir))
    if llm is None and use_configured_llm and settings.llm_configured:
        assert settings.llm_api_key is not None
        llm = OpenAICompatibleClient(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            models=settings.llm_models,
            timeout_s=settings.llm_timeout_s,
            reasoning_effort=settings.llm_reasoning_effort,
        )
    local_model = load_fact_model() if use_local_model else None
    affect = load_affect_analyzer() if use_local_model else AffectAnalyzer()
    extractor = FactExtractor(kb, llm, local_model, mode=settings.extraction_mode)
    codec = SessionCodec(
        settings.session_secret, idle_ttl_s=settings.session_idle_ttl_s, max_ttl_s=settings.session_max_ttl_s
    )
    return Runtime(
        settings=settings,
        kb=kb,
        llm=llm,
        local_model=local_model,
        affect=affect,
        extractor=extractor,
        orchestrator=AegisOrchestrator(kb, codec=codec, extractor=extractor, affect=affect),
    )


@lru_cache(maxsize=1)
def get_runtime() -> Runtime:
    return build_runtime(get_settings())

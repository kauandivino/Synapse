"""Exceções de domínio. Mensagens nunca carregam conteúdo relatado pela usuária."""


class AegisError(Exception):
    """Base de todas as exceções do AEGIS."""


class KnowledgeError(AegisError):
    """A base de conhecimento está inválida ou inconsistente."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Base de conhecimento inválida:\n- " + "\n- ".join(problems))


class SessionInvalid(AegisError):
    """Token de sessão adulterado, corrompido ou de outra versão."""


class SessionExpired(AegisError):
    """Sessão expirada por inatividade ou por tempo máximo."""


class LLMUnavailable(AegisError):
    """Nenhum modelo de linguagem respondeu de forma válida."""


class InvalidInput(AegisError):
    """Entrada incompatível com o estado atual da sessão."""


class InvalidTransition(AegisError):
    """Transição de estado de encaminhamento não permitida."""

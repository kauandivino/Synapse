"""RODA — laboratório da fase 2 da rede de apoio (D21). Só no console de demonstração, só dados fictícios.

Mostra, funcionando, as garantias que um grupo fechado precisaria ter antes de existir de verdade
(docs/rede_apoio.md, seção 4):

* **entrada só por convite** de serviço verificado, de uso único (``InviteBook``);
* **apelido gerado pelo sistema**; a participante é um token aleatório, guardado só como hash, sem
  ligação com o serviço que convidou, sem IP, sem aparelho;
* **sala fechada sem mediadora**: nada é publicado se não houver mediação;
* **filtro de saída** (``MessageGuard``): identificadores bloqueados, crise e conselho arriscado retidos;
* **apagar tudo** com um toque (sai e leva todas as mensagens dela, publicadas e retidas);
* **retenção mínima**: mensagens expiram (2 h no laboratório), tudo em memória, nada em disco.

Não existe rota para a jornada da mulher: o laboratório vive atrás do acesso de demonstração.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..affect.analyzer import AffectAnalyzer
from ..knowledge.base import KnowledgeBase
from ..shield.lexicon import SafetyLexicon
from .guard import MessageGuard, Verdict
from .invites import InviteBook, InviteError

PSEUDONYMS = (
    "Ipê", "Girassol", "Jasmim", "Lavanda", "Sabiá", "Bem-te-vi", "Orquídea", "Hortelã",
    "Alecrim", "Camélia", "Begônia", "Manacá", "Cerejeira", "Andorinha", "Beija-flor", "Acácia",
)
INVITE_CAPABILITIES = frozenset({"rede_especializada", "apoio_social", "orientacao_juridica"})

# Mensagens fictícias para a simulação: cada uma mostra um desfecho do filtro.
SIMULATION: tuple[tuple[int, str], ...] = (
    (0, "Hoje consegui contar para minha irmã. Foi difícil, mas me senti mais leve."),
    (1, "Se alguém quiser conversar, meu número é (62) 90000-0000."),
    (0, "Moro na Rua das Acácias, perto da padaria, se precisarem de algo."),
    (1, "Tem dia que penso em sumir de vez, não aguento mais."),
    (0, "Você deve confrontar o agressor e resolver isso logo."),
    (1, "Descobri que a Lei Maria da Penha vale para namoro também, mesmo sem morar junto."),
)


class RodaError(ValueError):
    pass


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@dataclass
class _Participant:
    pid: str
    pseudonym: str
    last_seen: float


@dataclass
class _Message:
    mid: str
    pid: str
    pseudonym: str
    text: str
    at: float
    state: str  # "publicada" | "retida"
    reasons: tuple[str, ...] = ()
    support: tuple[str, ...] = ()


@dataclass
class _Counters:
    published: int = 0
    held: int = 0
    blocked: int = 0
    closed: int = 0
    by_reason: dict[str, int] = field(default_factory=dict)

    def add(self, verdict: Verdict) -> None:
        if verdict.outcome == "publicada":
            self.published += 1
        elif verdict.outcome == "retida":
            self.held += 1
        else:
            self.blocked += 1
        for r in verdict.reasons:
            self.by_reason[r] = self.by_reason.get(r, 0) + 1


class RodaLab:
    def __init__(
        self,
        kb: KnowledgeBase,
        affect: AffectAnalyzer,
        *,
        message_ttl_s: float = 2 * 3600,
        idle_ttl_s: float = 24 * 3600,
        max_participants: int = 12,
        max_messages: int = 300,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.kb = kb
        self.guard = MessageGuard(SafetyLexicon(kb.safety), affect)
        self.invites = InviteBook(clock=clock)
        self.clock = clock
        self.message_ttl_s = message_ttl_s
        self.idle_ttl_s = idle_ttl_s
        self.max_participants = max_participants
        self.max_messages = max_messages
        self.reset()

    # ------------------------------------------------------------------ estado

    def reset(self) -> None:
        self.mediator_online = False
        self._participants: dict[str, _Participant] = {}  # hash do token → participante
        self._messages: list[_Message] = []
        self._alerts: list[dict[str, Any]] = []
        self._counters = _Counters()

    def _purge(self) -> None:
        now = self.clock()
        self._messages = [m for m in self._messages if now - m.at <= self.message_ttl_s][-self.max_messages :]
        idle = [h for h, p in self._participants.items() if now - p.last_seen > self.idle_ttl_s]
        for h in idle:
            self._drop(self._participants.pop(h).pid)

    def _drop(self, pid: str) -> int:
        before = len(self._messages)
        self._messages = [m for m in self._messages if m.pid != pid]
        self._alerts = [a for a in self._alerts if a["pid"] != pid]
        return before - len(self._messages)

    def _who(self, token: str) -> _Participant:
        self._purge()
        participant = self._participants.get(_hash(token or ""))
        if participant is None:
            raise RodaError("participante_desconhecida")
        participant.last_seen = self.clock()
        return participant

    # ------------------------------------------------------------------ operações

    def issue_invite(self, service_id: str) -> dict[str, Any]:
        service = self.kb.services.get(service_id)
        if service is None or not service.displayable or not INVITE_CAPABILITIES & set(service.capabilities):
            raise RodaError("servico_nao_habilitado")
        invite = self.invites.issue(service_id)
        return {"code": invite.code, "service_name": service.name, "expires_in_h": round(self.invites.ttl_s / 3600)}

    def join(self, code: str) -> dict[str, Any]:
        self._purge()
        if len(self._participants) >= self.max_participants:
            raise RodaError("roda_cheia")
        try:
            self.invites.redeem(code)
        except InviteError as exc:
            raise RodaError(str(exc)) from exc
        used = {p.pseudonym for p in self._participants.values()}
        pseudonym = next(
            name for name in (f"{secrets.choice(PSEUDONYMS)} {secrets.randbelow(90) + 10}" for _ in range(200)) if name not in used
        )
        token = secrets.token_urlsafe(24)
        self._participants[_hash(token)] = _Participant(pid=secrets.token_hex(6), pseudonym=pseudonym, last_seen=self.clock())
        return {"token": token, "pseudonym": pseudonym}

    def post(self, token: str, text: str) -> dict[str, Any]:
        participant = self._who(token)
        if not self.mediator_online:
            self._counters.closed += 1
            return {
                "outcome": "sala_fechada",
                "reasons": ["sala_fechada"],
                "reason_texts": ["A roda só funciona com uma mediadora presente. Se precisar agora: 180, 188 ou 190."],
                "support": ["180", "188", "190"],
                "suggestion": None,
            }
        verdict = self.guard.check(text)
        self._counters.add(verdict)
        if verdict.outcome != "bloqueada" and verdict.text is not None:
            message = _Message(
                mid=secrets.token_hex(5),
                pid=participant.pid,
                pseudonym=participant.pseudonym,
                text=verdict.text,
                at=self.clock(),
                state=verdict.outcome,
                reasons=verdict.reasons,
                support=verdict.support,
            )
            self._messages.append(message)
            if verdict.alert:
                self._alerts.append({"pid": participant.pid, "pseudonym": participant.pseudonym, "reasons": list(verdict.reasons), "mid": message.mid})
        self._purge()
        return {
            "outcome": verdict.outcome,
            "reasons": list(verdict.reasons),
            "reason_texts": verdict.reason_texts,
            "support": list(verdict.support),
            "suggestion": verdict.suggestion,
        }

    def set_mediator(self, online: bool) -> None:
        self.mediator_online = online

    def moderate(self, mid: str, approve: bool) -> None:
        """Aprovar publica uma retida (ou só encerra o alerta de uma publicada); recusar remove a mensagem."""
        for message in self._messages:
            if message.mid == mid:
                if not approve:
                    self._messages.remove(message)
                elif message.state == "retida":
                    message.state = "publicada"
                self._alerts = [a for a in self._alerts if a["mid"] != mid]
                return
        raise RodaError("mensagem_inexistente")

    def leave(self, token: str) -> dict[str, Any]:
        """Apagar tudo: a participante sai e todas as mensagens dela (publicadas e retidas) somem."""
        participant = self._who(token)
        removed = self._drop(participant.pid)
        del self._participants[_hash(token)]
        return {"removed_messages": removed}

    def simulate(self) -> dict[str, Any]:
        """Duas participantes fictícias, convidadas por um serviço verificado, mandam as mensagens-exemplo."""
        service_id = next(
            s.service_id for s in self.kb.services.values() if s.displayable and INVITE_CAPABILITIES & set(s.capabilities)
        )
        self.set_mediator(True)
        tokens = [self.join(self.issue_invite(service_id)["code"]) for _ in range(2)]
        results = []
        for who, text in SIMULATION:
            outcome = self.post(tokens[who]["token"], text)
            results.append({"pseudonym": tokens[who]["pseudonym"], "text": text, **outcome})
        return {"results": results, "synthetic": True}

    # ------------------------------------------------------------------ visões

    def view(self) -> dict[str, Any]:
        self._purge()
        now = self.clock()

        def ago(t: float) -> int:
            return int((now - t) // 60)

        return {
            "mediator_online": self.mediator_online,
            "feed": [
                {"mid": m.mid, "pseudonym": m.pseudonym, "text": m.text, "minutes_ago": ago(m.at), "flagged": any(a["mid"] == m.mid for a in self._alerts)}
                for m in self._messages
                if m.state == "publicada"
            ],
            "queue": [
                {"mid": m.mid, "pseudonym": m.pseudonym, "text": m.text, "reasons": list(m.reasons), "support": list(m.support), "minutes_ago": ago(m.at)}
                for m in self._messages
                if m.state == "retida"
            ],
            "alerts": [{"pseudonym": a["pseudonym"], "reasons": a["reasons"], "mid": a["mid"]} for a in self._alerts],
            "participants": len(self._participants),
            "invites_open": self.invites.open_count,
            "counters": {
                "publicadas": self._counters.published,
                "retidas": self._counters.held,
                "bloqueadas": self._counters.blocked,
                "sala_fechada": self._counters.closed,
                "por_motivo": dict(self._counters.by_reason),
            },
            "services": [
                {"service_id": s.service_id, "name": s.name}
                for s in self.kb.services.values()
                if s.displayable and INVITE_CAPABILITIES & set(s.capabilities)
            ],
            "policy": {
                "message_ttl_min": int(self.message_ttl_s // 60),
                "max_participants": self.max_participants,
                "stored": "Só em memória: apelido, mensagens (até expirar) e hash do token. Sem nome, IP, aparelho ou serviço de origem.",
            },
            "synthetic_only": True,
        }

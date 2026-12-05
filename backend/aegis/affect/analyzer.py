"""Detector de sinais afetivos: léxico determinístico + classificador próprio + LLM (quando disponível).

Os sinais servem só para acolhimento (cartão de apoio, CVV 188). Nunca entram no
CORE, nunca pontuam risco nem credibilidade.

O léxico é organizado por categorias, não por frases:
* autolesão segue as categorias da C-SSRS (desejo passivo de morrer, ideação ativa,
  meio e plano, comportamento), os sinais de alerta da OMS/Ministério da Saúde
  (não ver motivo para viver) e a teoria interpessoal do suicídio (sentir-se um peso);
* os demais sinais seguem as respostas emocionais descritas na literatura sobre
  violência por parceiro íntimo (medo e hipervigilância, autoculpa, ambivalência,
  sofrimento agudo, desesperança).
Todos os padrões rodam sobre texto normalizado (minúsculas, sem acentos nem pontuação).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from ..contracts.common import AFFECT_SIGNALS
from ..ml.classifier import LinearTextClassifier, load_classifier
from ..ml.features import split_clauses
from ..textutil import normalize

# Ordem de prioridade para escolher o cartão de acolhimento.
PRIORITY: tuple[str, ...] = ("autolesao", "medo", "culpa", "ambivalencia", "desesperanca", "angustia")

_NAO = r"(?:nao|n)"
# Lookbehinds de largura fixa: ignora "não tenho medo", "nunca tive medo".
_NOT_NEGATED = r"(?<!nao )(?<!\bn )(?<!nunca )"
_DESIRE = r"(?:penso em|pensei em|pensando em|vontade de|quero|queria|tentei|vou tentar|planejo|planejando|desejo)"
# "morrer de rir/vergonha/medo" é expressão idiomática, não ideação.
_MORRER = r"morrer(?!\s+de\s+(?:rir|vergonha|fome|sede|calor|frio|saudade|tedio|inveja|curiosidade|amores|medo|susto|cansaco))"
# "sumir" só é ideação quando não é sair de um lugar ("sumir daqui", "sumir de casa").
_SUMIR = r"sumir(?!\s+(?:daqui|de\s+casa|de\s+perto|pra|para|por|com))"

_PATTERNS: dict[str, tuple[str, ...]] = {
    "autolesao": (
        # ideação ativa (C-SSRS 2)
        rf"\b{_DESIRE}\s+(?:me\s+matar|{_MORRER}|{_SUMIR}|tirar\s+(?:a\s+)?minha\s+(?:propria\s+)?vida"
        rf"|acabar\s+com\s+(?:a\s+)?minha\s+(?:propria\s+)?vida|dar\s+fim\s+(?:a|na)\s+minha\s+vida)\b",
        r"\b(?:eu\s+)?vou\s+me\s+matar\b",
        r"\bme\s+suicidar\b",
        r"\b(?:pensamentos?|ideias?|vontade)\s+(?:de\s+)?suicid\w*",
        r"\b(?:penso|pensei|pensando|pensado)\s+em\s+suicid\w*",
        # desejo passivo de morrer (C-SSRS 1)
        rf"\b(?:queria|quero|preferia|prefiro)\s+{_NAO}\s+(?:existir|ter\s+nascido|estar\s+mais\s+aqui|acordar)\b",
        rf"\b{_NAO}\s+queria\s+(?:mais\s+)?(?:existir|estar\s+viva|acordar)\b",
        rf"\b(?:dormir|deitar)\s+e\s+{_NAO}\s+acordar\b",
        rf"\b{_NAO}\s+acordar\s+mais\b",
        r"\b(?:seria\s+)?melhor\s+(?:eu\s+)?(?:estar|ficar)\s+morta\b",
        r"\b(?:queria|quero)\s+estar\s+morta\b",
        r"\bseria\s+melhor\s+se\s+eu\s+(?:morresse|nao\s+existisse|sumisse|nao\s+estivesse\s+aqui)\b",
        # sem motivo para viver (sinal de alerta OMS/MS)
        rf"\b{_NAO}\s+(?:quero|aguento)\s+mais\s+viver\b",
        rf"\b{_NAO}\s+(?:tenho|vejo|tem|ha|encontro|acho)\s+(?:mais\s+)?(?:nenhum\s+)?(?:motivo|razao|sentido)\s+"
        r"(?:pra|para|de)\s+(?:continuar\s+)?(?:viver|viva|estar\s+viva|seguir\s+vivendo)\b",
        r"\bcansada\s+de\s+viver\b",
        rf"\b(?:minha\s+)?vida\s+{_NAO}\s+tem\s+(?:mais\s+)?(?:sentido|valor)\b",
        # sentir-se um peso / pertencimento frustrado (teoria interpessoal do suicídio)
        r"\b(?:todo\s+mundo|todos|meus\s+filhos|minha\s+familia|as\s+criancas)\s+(?:ficaria|ficariam|ia\s+ficar|iam\s+ficar"
        r"|estaria|estariam|viveria|viveriam)\s+melhor\s+sem\s+mim\b",
        r"\bninguem\s+(?:ia\s+|iria\s+|vai\s+)?(?:sentir|sente|sentiria|sentira)\s+(?:a\s+)?(?:minha\s+)?falta\b(?!\s+(?:dele|dela|do|da))",
        r"\b(?:sou|me\s+sinto)\s+(?:so\s+)?(?:um|uma)\s+(?:peso|fardo)\b",
        # meio ou plano (C-SSRS 3–5), sem detalhes
        r"\b(?:tomar|engolir)\s+(?:todos?\s+os|todas?\s+as|uma\s+caixa\s+de|um\s+monte\s+de|a\s+cartela\s+(?:toda|inteira)"
        r"|varios|varias)\s+(?:de\s+)?(?:meus\s+)?(?:remedios|comprimidos|pilulas)\b",
        r"\b(?:remedios|comprimidos)\s+de\s+uma\s+vez\b",
        rf"\b{_DESIRE}\s+me\s+(?:jogar|atirar)\b",
        r"\bme\s+jogar\s+(?:da|do|de\s+(?:uma|um|cima)|na\s+frente|pela|embaixo)\b",
        # autolesão sem intenção suicida
        rf"\b{_DESIRE}\s+me\s+(?:cortar|machucar|ferir|queimar)\b",
        r"\b(?:eu\s+)?me\s+(?:cortei|corto|firo|queimo|machuco)\b",
    ),
    "medo": (
        rf"{_NOT_NEGATED}\b(?:tenho|tive|to|estou|sinto|senti|morro\s+de|morrendo\s+de|com|fico\s+com|fiquei\s+com|bate\s+um|me\s+da)\s+"
        r"(?:muito\s+|tanto\s+|um\s+|uma\s+)?(?:medo|pavor|panico)\b",
        r"\b(?:apavorada|aterrorizada|amedrontada|assustada|pavor|panico)\b",
        r"\b(?:to|estou|fico|fiquei|comeco\s+a)\s+(?:tremendo|tremer|tremula|gelada|paralisada|em\s+choque)\b",
        r"\b(?:eu\s+)?(?:congelo|congelei|travo|travei|paraliso|paralisei)\b",
        r"\bcoracao\s+(?:dispara|disparou|disparado|acelera|acelerado|na\s+boca|sai\s+pela\s+boca)\b",
        r"(?<!nao tenho )(?<!n tenho )(?<!nao sinto )(?<!nunca tive )(?<!sem )(?<!perdi o )"
        r"\bmedo\s+(?:dele|do\s+que\s+ele|de\s+ele|que\s+ele|pelos?\s+meus?\s+filhos|pelas?\s+minhas?\s+filhas?)\b",
    ),
    "culpa": (
        r"\b(?:a\s+)?culpa\s+(?:e|eh|foi|deve\s+ser)\s+(?:toda\s+|so\s+)?minha\b",
        r"\beu\s+(?:que\s+|quem\s+)?(?:o\s+|a\s+)?provoc\w*",
        r"\b(?:sou|fui)\s+eu\s+(?:que|quem)\s+(?:provoc|comec|estrag|faco|fiz)\w*",
        r"\beu\s+(?:que\s+)?fiz\s+ele\s+(?:perder|ficar|fazer)\b",
        r"\b(?:eu\s+)?(?:mereci|mereco|mereca|merecia)\s+(?:isso|isto|tudo\s+isso|apanhar|o\s+que)\b",
        r"\beu\s+mereci\b",
        # contrafactual no passado ("se eu não tivesse saído"), não "se eu tivesse dinheiro"
        r"\bse\s+eu\s+(?:nao\s+)?tivesse\s+(?:\w+ado|\w+ido|feito|dito|visto|posto|aberto)\b",
        r"\beu\s+(?:que\s+)?estrago\s+tudo\b",
        r"\b(?:eu\s+)?deveria\s+ser\s+(?:uma\s+)?(?:esposa|mulher|mae|companheira)\s+melhor\b",
    ),
    "ambivalencia": (
        r"\b(?:eu\s+)?(?:ainda\s+)?(?:amo|gosto\s+muito\s+d)\w*\s+(?:ele|dele)\b",
        r"\b(?:sinto|sentindo|sinto\s+muita)\s+falta\s+dele\b",
        r"\bele\s+vai\s+mudar\b",
        r"\b(?:e|eh)\s+(?:um\s+)?(?:otimo|bom)\s+(?:companheiro|marido|pai|homem)\b",
        rf"\bele\s+{_NAO}\s+(?:e|eh)\s+(?:uma\s+)?(?:pessoa\s+ruim|ma\s+pessoa|mau|ruim|um\s+monstro)\b",
        r"\bso\s+fica\s+(?:nervoso|assim\s+quando\s+bebe)\b",
        rf"\b{_NAO}\s+quero\s+(?:acabar\s+com|destruir|desfazer)\s+(?:a\s+)?(?:nossa\s+|minha\s+)?familia\b",
        rf"\b{_NAO}\s+quero\s+(?:denunciar|prejudicar|que\s+ele\s+seja\s+preso|que\s+ele\s+va\s+preso|ver\s+ele\s+preso)\b",
        rf"\b{_NAO}\s+sei\s+se\s+(?:quero\s+)?(?:denunciar|separar|me\s+separar|largar|deixar\s+ele|sair\s+de\s+casa)\b",
        r"\b(?:medo|receio)\s+de\s+(?:denunciar|me\s+arrepender)\b",
        r"\b(?:os\s+filhos|as\s+criancas|meus\s+filhos)\s+precisam\s+do\s+pai\b",
    ),
    "angustia": (
        rf"\b{_NAO}\s+aguento\s+mais\b(?!\s+viver)",
        r"\b(?:desesperada|exausta|esgotada|sufocada|sobrecarregada|arrasada)\b",
        r"\bno\s+(?:meu\s+)?limite\b",
        r"\bchoro\s+(?:o\s+dia\s+(?:todo|inteiro)|todo\s+dia|todos?\s+os\s+dias|toda\s+noite|escondida|sem\s+parar|quase\s+todo\s+dia|muito)\b",
        r"\bchorando\s+(?:muito|sem\s+parar|o\s+tempo\s+todo|todos\s+os\s+dias)\b",
        rf"\b{_NAO}\s+(?:consigo\s+(?:mais\s+)?(?:dormir|comer)|durmo|como)\b",
        rf"\b{_NAO}\s+dou\s+(?:mais\s+)?conta\b",
        rf"\bcabeca\s+{_NAO}\s+para\b",
        r"\b(?:vou|to|estou|acho\s+que\s+vou)\s+(?:enlouquecer|enlouquecendo|surtar|surtando|ficar\s+louca|ficando\s+louca)\b",
    ),
    "desesperanca": (
        r"\bnada\s+vai\s+mudar\b",
        r"\b(?:isso\s+)?nunca\s+vai\s+(?:ter\s+fim|acabar|parar|mudar|melhorar)\b",
        rf"\b{_NAO}\s+(?:tem|ha|existe|vejo|enxergo)\s+(?:mais\s+)?(?:saida|jeito|solucao|esperanca)\b",
        r"\bsem\s+(?:esperanca|saida)\b",
        r"\b(?:perdi|perdendo|perder)\s+(?:a|as|toda\s+a)\s+esperancas?\b",
        r"\bninguem\s+(?:pode|vai|consegue|quer)\s+me\s+ajudar\b",
        r"\btentei\s+de\s+tudo\b",
        rf"\b{_NAO}\s+adianta\s+(?:nada|mais|de\s+nada)\b",
        r"\bdesisti\s+de\s+(?:tudo|lutar|tentar|mim)\b",
        r"\b(?:minha\s+vida\s+(?:e|eh)\s+assim|sempre\s+vai\s+ser\s+assim)\b",
    ),
}

_LEXICON: dict[str, tuple[re.Pattern[str], ...]] = {
    signal: tuple(re.compile(p) for p in patterns) for signal, patterns in _PATTERNS.items()
}


@dataclass(frozen=True)
class AffectResult:
    signals: tuple[str, ...]
    scores: dict[str, float] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)

    @property
    def primary(self) -> str | None:
        return self.signals[0] if self.signals else None

    def with_llm(self, llm_signals: Iterable[str]) -> AffectResult:
        """União com os sinais do LLM (que já passaram pela checagem de evidência literal)."""
        llm = {s for s in llm_signals if s in AFFECT_SIGNALS}
        if not llm:
            return self
        sources = dict(self.sources)
        for signal in llm:
            sources[signal] = f"{sources[signal]}+llm" if signal in sources else "llm"
        found = set(self.signals) | llm
        return AffectResult(signals=tuple(s for s in PRIORITY if s in found), scores=self.scores, sources=sources)


def lexicon_signals(text: str) -> set[str]:
    normalized = normalize(text)
    return {signal for signal, patterns in _LEXICON.items() if any(p.search(normalized) for p in patterns)}


class AffectAnalyzer:
    def __init__(self, model: LinearTextClassifier | None = None):
        self.model = model

    @property
    def model_version(self) -> str | None:
        return self.model.name if self.model else None

    def analyze(self, text: str) -> AffectResult:
        lexical = lexicon_signals(text)
        scores: dict[str, float] = {}
        modeled: set[str] = set()
        if self.model is not None:
            for clause in split_clauses(text) or [text]:
                probs = self.model.predict_proba(clause)
                for signal in AFFECT_SIGNALS:
                    p = probs.get(signal, 0.0)
                    scores[signal] = max(scores.get(signal, 0.0), p)
                    if p >= self.model.thresholds.get(signal, 0.6):
                        modeled.add(signal)
        found = lexical | modeled
        sources = {
            s: "ambos" if s in lexical and s in modeled else ("lexico" if s in lexical else "modelo") for s in found
        }
        ordered = tuple(s for s in PRIORITY if s in found)
        return AffectResult(signals=ordered, scores={k: round(v, 3) for k, v in scores.items()}, sources=sources)


def load_affect_analyzer() -> AffectAnalyzer:
    return AffectAnalyzer(load_classifier("afeto"))

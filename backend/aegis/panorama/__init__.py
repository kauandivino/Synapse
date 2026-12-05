"""PANORAMA — contexto em oito eixos para a análise completa.

A triagem dá o primeiro parecer, rápido e discreto. Na análise completa, ela pode acrescentar
detalhes por eixo (quem é essa pessoa, o que acontece, o tempo, a convivência, as pessoas à
volta, como ela está, recursos e o momento dela). Cada resposta:

* vira fato do CORE quando é um item do FONAR (mesmo motor, mesmas regras e provas);
* vira átomo de contexto nos demais casos, usado em regras com fonte (nível), enquadramento
  legal, plano e explicação — sempre de forma positiva, nunca elevando o nível sozinho;
* nunca vira "não" por omissão: item não marcado continua desconhecido.
"""

from .deepen import apply_deepen
from .derive import atom_statuses, merged_statuses, visible_variables
from .view import PanoramaBuilder, PanoramaSnapshot

__all__ = ["PanoramaBuilder", "PanoramaSnapshot", "apply_deepen", "atom_statuses", "merged_statuses", "visible_variables"]

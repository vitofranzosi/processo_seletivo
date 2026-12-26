"""As regras usuais do sorteio, oferecidas a quem compõe um Edital do zero (207, FR-11150).

**Sugestão, e nunca padrão.** O método do sorteio nasce vazio porque um valor aplicado sozinho poria
no Edital uma norma que ninguém escolheu. Aqui a escolha continua de quem compõe: a tela mostra as
regras por inteiro, um clique as leva para o formulário, e só salvar grava.

**São as dos modelos de Edital por sorteio do GPS** (201), que passaram pela revisão de domínio; os
três trazem as mesmas. Moram aqui, e não são lidas do catálogo em execução, porque o modelo muda por
versão e a sugestão precisa ser uma só; `test_regras_usuais_do_sorteio.py` compara as duas e falha
quando divergirem.

**Sem a extração**: o dia e o concurso são de cada certame, e nenhum modelo os traz (202).
"""

from processo_seletivo.sorteios.domain.normalizacao import DIGITOS_EM_SEQUENCIA
from processo_seletivo.sorteios.domain.substituicao import OCORRENCIA_SEGUINTE_DA_MESMA_FONTE

REGRAS_USUAIS = {
    "algorithm": "IFES-SORTEIO-SHA256-v1",
    "source": "Loteria Federal",
    # Sem o dia da semana: a Caixa o muda (era quarta e sábado até 07/2026), e o Edital não (227).
    "derivation": (
        "A primeira extração da Loteria Federal posterior ao encerramento das inscrições."
    ),
    "normalization": {
        "rule": DIGITOS_EM_SEQUENCIA,
        "text": "Os cinco números sorteados, na ordem dos prêmios.",
    },
    "substitutionRule": {
        "rule": OCORRENCIA_SEGUINTE_DA_MESMA_FONTE,
        "text": "Não havendo extração na data prevista, vale a extração seguinte da mesma fonte.",
    },
}

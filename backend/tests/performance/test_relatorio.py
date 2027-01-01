"""O relatório do Edital lê o banco num número de vezes que não cresce com as inscrições (SC-936).

**O orçamento é o mesmo número nos dois volumes**: 119 consultas com 38 e com 362 inscrições,
medido em 24/10/2026 — contado o `SAVEPOINT` do bloco, e sem o `SET` do `REPEATABLE READ`, que
dentro da transação do caso não é emitido. Uma consulta por inscrição — o defeito que se quer
pegar — faria o caso de escala 10 passar de quinhentas. Tempo não é medido: oscila sob carga, e a
forma é o que importa.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tests.fixtures.relatorio import montar_cenario
from tests.integration.relatorio.conftest import ler

pytestmark = [pytest.mark.django_db, pytest.mark.performance]

# 118 desde a homologação de 24/10/2026: as publicações de resultado saem numa consulta só, que a
# linha do tempo e o cronograma do anexo leem juntos (eram duas, uma por natureza).
#
# 119 desde a `115`: a trilha do Edital passou a reunir os documentos da convocação — apresentações,
# conferências e alocações à conferência —, numa consulta só (uma união), que não cresce com as
# inscrições nem com os documentos.
#
# 120 desde a `126` (FR-4027): as convocações são classificadas pelo estado do domínio, que depende
# do envio da comunicação — lidas num `prefetch` só, que não cresce com as convocações.
#
# 128 desde a `153` (FR-6127): a passagem ao setor lê a definição, as pessoas aptas pelo seletor da
# `117`, as exportações, os vínculos do papel e as designações — oito consultas, que não crescem com
# as inscrições nem com as pessoas aptas.
#
# 126 desde a `155` (FR-6326): a obsolescência da apuração pergunta pelas três portas — efeito,
# acréscimo e a declaração de vaga não preenchida, que a `155` acrescentou — numa consulta só por
# recorte, em vez das duas de antes (−1 em cada um dos dois recortes do cenário).
#
# 127 desde a `192` (FR-9469): os comunicados do Edital entre os documentos, pelo seletor público
# único — uma consulta, que não cresce com os comunicados nem com as inscrições.
#
# 129 desde a `193` (FR-9500): a porta de CPF coincidente corre em todo Edital, e não só no que
# declarava a regra da `182` — uma consulta por recorte da classificação, que já pergunta se há
# caso; os casos só são lidos quando há. O cenário tem dois recortes.
#
# 130 desde a `194` (FR-9657): a suspensão das inscrições aberta, uma consulta, para o período dizer
# "suspensas" e não "abertas".
#
# 132 desde a `208` (FR-11234, FR-11236): as renúncias à espera de registro, uma consulta por
# conjunto no relatório e outra entre as aptas à formalização. Não crescem com as inscrições.
#
# 131 desde a `212`: o desfecho vigente é lido por `desfecho_de`, que não precisa do `prefetch` dos
# sucessores; a última revisão vem na mesma consulta dos desfechos.
#
# 133 desde a segunda entrega da `155` (FR-6338): para onde foi a vaga reservada — os movimentos e
# as declarações de não preenchida, uma consulta cada, que não crescem com atos nem inscrições.
#
# 139 desde a `266` (SC-10003): a jornada de inscrição pergunta se houve medição e lê as inscrições,
# as jornadas abertas, as fechadas e os passos que se perderam. O que ela acrescenta quando houve
# está em `test_jornada_de_inscricao.py`. O PDF não a lê.
#
# 137 desde a `271`: ligada a medição, não se pergunta antes se ela houve, e a leitura responde.
ORCAMENTO = 137


@pytest.mark.parametrize("escala", [1, 10])
def test_o_numero_de_consultas_nao_cresce_com_as_inscricoes(escala):
    cenario = montar_cenario(escala=escala)
    with CaptureQueriesContext(connection) as consultas:
        relatorio = ler(cenario)
    assert sum(p.inscricoes.valor for p in relatorio.perfis) == 38 * escala - 2 * (escala - 1)
    assert len(consultas.captured_queries) == ORCAMENTO

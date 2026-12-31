"""O custo do detalhe do Edital com o andamento (127, FR-4120, SC-1239, R-011).

**Fixo por Edital, e não por inscrição.** A derivação lê muitas funções — o sorteio, a condução, a
distribuição, a convocação —, e cada uma já tem o seu orçamento. O que se prende aqui é que o
detalhe inteiro não cresce com o número de inscrições, e que fica abaixo de um teto medido. Ele
cresce com a configuração (Perfis, marcos, listas, Etapas), como a condução do marco já cresce.

**O teto tem folga de ~20% sobre a medição de 06/11/2026**, a do R-011. Subiu? Antes de mexer no
número, procure a consulta por inscrição que entrou: é o que este teste existe para pegar.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from tests.fixtures.andamento import certame_p1, certame_s1
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.performance]

#: Medidos em 06/11/2026 (R-011): 46 e 57 consultas, com a folga de ~20% (tetos 55 e 70); depois
#: da `160`, 44 e 56. **Em 21/12/2026 a `main` (`2ba04624`) media 55 e 67**: 11 a mais em cada
#: certame, sem que nenhuma feature registrasse o acréscimo, e o sorteio já no teto. A origem dessa
#: deriva foi medida em 26/12 (A-2 de `doc/achado-comissao-suspensa-e-deriva-do-orcamento.md`): são
#: leituras novas de features novas, e não repetição.
#: Sobre ela, o bloco "Quem faz o quê" da `161` acrescenta 5 e 6 consultas a quem vê a matriz, fixas
#: (FR-6923 da `161`, com teste próprio). Medido 60 e 73 com o bloco; os tetos são essa medição
#: com a folga de ~20%. **O cartão "Precisa fazer outra coisa?" da `198`** acrescenta 2 e 2: a
#: pergunta "há o que avisar?" (FR-10017), duas consultas `EXISTS` a quem envia aviso quando não
#: há resultado publicado nem chamada, como nos dois certames (teste próprio em
#: `test_acoes_por_intencao_nos_cenarios.py`). Medido 62 e 75 com os dois blocos, em 21/12/2026,
#: sobre a `main` em `4595bd04`; os tetos são essa medição com a folga de ~20%, para cima.
TETO_DO_SORTEIO = 75
TETO_DA_PONTUACAO = 90
#: A convocação lê, por lista apurada, a leitura do recorte e as três prévias da tela, e cada uma
#: relia a versão vigente (item 9 da revisão do B1): 199 consultas num Perfil de três listas. Desde
#: a `160` (R-009) a versão é lida uma vez por requisição, e o detalhe mede 152 — o teto baixou de
#: 240 para o medido com ~20% de folga. O sorteio e a pontuação mediram 44 e 56, dentro dos tetos.
#: **Em 26/12/2026 mede 185, no teto**: 17 das consultas são a apuração vigente lida de novo no
#: mesmo recorte, e o achado A-2 diz onde se evita. Estourou? Comece por ela, e não pelo número.
#: **A `255` acrescenta 1, fixa**: o registro da importação, lido da trilha, para o lembrete do que
#: o Edital de origem tinha configurado depois de publicar (FR-15951). Uma consulta por página, que
#: não cresce com nada — e, como o teto estava no medido, ele sobe com ela.
TETO_DA_CONVOCACAO = 186


def consultas_do_detalhe(client, edital):
    client.get(reverse("interface:detalhe", args=[edital.id]))  # aquece a sessão e o cache
    with CaptureQueriesContext(connection) as capturadas:
        resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    assert resposta.status_code == 200
    assert resposta.context["andamento"] is not None
    return len(capturadas)


def test_o_sorteio_nao_cresce_com_as_inscricoes(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """Um cenário por teste (a idempotência da publicação colide com dois): as inscrições crescem
    no mesmo Edital, entre as duas medições."""
    from tests.fixtures.comissao import inscrever

    certame = certame_s1(gestor, api_client, manager_headers, process_payload, quantos=3)
    identificar(client, "carlos", ["gestor"])
    com_poucas = consultas_do_detalhe(client, certame["edital"])

    inscrever(certame["edital"], 27, primeiro=900)
    com_muitas = consultas_do_detalhe(client, certame["edital"])

    assert com_poucas == com_muitas, (com_poucas, com_muitas)
    assert com_muitas <= TETO_DO_SORTEIO, com_muitas


def test_a_pontuacao_com_etapas_nao_cresce_com_as_inscricoes(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    poucas = certame_p1(gestor, api_client, manager_headers, process_payload, quantos=3)
    identificar(client, "maria", [])
    com_poucas = consultas_do_detalhe(client, poucas["edital"])

    from tests.fixtures.comissao import inscrever

    inscrever(poucas["edital"], 27, primeiro=900)
    com_muitas = consultas_do_detalhe(client, poucas["edital"])

    assert com_poucas == com_muitas, (com_poucas, com_muitas)
    assert com_muitas <= TETO_DA_PONTUACAO, com_muitas


def test_a_convocacao_nao_cresce_com_as_convocacoes(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """O cenário mais caro (item 8 da revisão do B1): ordem, corte, Etapa governada, apuração e
    convocação. Convocar mais uma pessoa acrescenta uma linha à leitura do recorte, e nenhuma
    consulta: a leitura da convocação e a dos documentos são por recorte."""
    from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao

    edital, _, inscricoes = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload, prefixo="escala-127"
    )
    identificar(client, "carlos", ["gestor"])
    convocar(edital, gestor, inscricoes[0], idempotency_key="escala-127-1")
    com_uma = consultas_do_detalhe(client, edital)

    convocar(edital, gestor, inscricoes[1], idempotency_key="escala-127-2")
    com_duas = consultas_do_detalhe(client, edital)

    # **Não cresce, e pode diminuir**: com a segunda convocação a prévia dos titulares fica vazia, e
    # um ramo dela deixa de consultar (199 → 198, medido em 06/11).
    assert com_duas <= com_uma, (com_uma, com_duas)
    assert com_uma <= TETO_DA_CONVOCACAO, com_uma

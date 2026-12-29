"""O custo de "Minhas atividades" (160, SC-2272, SC-2274, R-012).

**Quem não preside paga o que pagava** (FR-6877): a página não roda a derivação para ele, e o número
de consultas não depende de quantas comissões ele integra. **Quem preside paga por Edital**
(FR-6878, 8ª decisão do estudo): a derivação roda uma vez por Edital presidido, e o termo linear é o
que se prende aqui — a diferença entre a página de quem preside o Edital do cenário e a de quem não
tem vínculo nenhum, no mesmo banco.

Um cenário por teste: a idempotência da publicação faz dois colidirem.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.interface import andamento as a
from tests.fixtures.andamento import certame_p1, certame_s1
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.performance]

#: Medidos em 12/11/2026 (T034, T033): 23, 29 e 163 consultas por Edital presidido antes da versão
#: vigente por requisição (R-009), e 19, 27 e 117 com ela; ver
#: `specs/160-minhas-atividades/verificacao.md`. A folga é de ~20%, como os tetos de
#: `test_andamento_em_escala.py`.
#: O do sorteio é 24 desde a `194` (FR-9622): a suspensão das inscrições, uma consulta por Edital,
#: lida uma vez na requisição pela memória da versão vigente; mediu 24 e 24 com 3 e com 30
#: inscrições, e continua sem crescer com elas.
TETO_POR_EDITAL_NO_SORTEIO = 24
TETO_POR_EDITAL_NA_PONTUACAO = 33
TETO_POR_EDITAL_NA_CONVOCACAO = 141
#: **O termo da MA-2** (200, FR-10320, FR-10321, R-003): uma leitura do resolvedor da `161` por
#: Edital conduzido com linha em "Aguardando outros responsáveis", e nenhuma nos demais. É o teto
#: que `responsaveis.ler` declara (seis consultas fixas, R-006 da `161`); mediu 5 no sorteio e na
#: pontuação, em 21/12. Fica à parte dos tetos acima, que são da derivação: somá-los afrouxaria a
#: guarda da derivação em seis consultas sem que ela mudasse.
TETO_DO_RESOLVEDOR = 6
#: **Cada Edital a mais com linha**, com a memória da requisição (code review do #664): as três
#: leituras que são do Edital — alocações à Etapa, à conferência e designações. A comissão é lida
#: uma vez por Processo, e os vínculos, uma vez por unidade.
TETO_DO_RESOLVEDOR_POR_EDITAL = 3
#: O que um Processo novo acrescenta: os membros, e as pessoas institucionais deles.
TETO_DO_RESOLVEDOR_POR_PROCESSO = 2


@pytest.fixture
def resolvedor(monkeypatch):
    """`[(edital_id, consultas)]` de cada leitura do resolvedor que a página fizer (200, R-006)."""
    from processo_seletivo.interface import responsaveis

    leituras = []
    original = responsaveis.ler

    def espiao(edital, **kwargs):
        with CaptureQueriesContext(connection) as capturadas:
            bases = original(edital, **kwargs)
        leituras.append((edital.id, len(capturadas)))
        return bases

    monkeypatch.setattr(responsaveis, "ler", espiao)
    return leituras


def consultas_da_pagina(client, leituras=None):
    """As consultas de uma visita, **sem** as do resolvedor, que têm teto próprio."""
    client.get(reverse("interface:minhas-etapas"))  # aquece a sessão
    antes = len(leituras) if leituras is not None else 0
    with CaptureQueriesContext(connection) as capturadas:
        resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    if leituras is None:
        return len(capturadas)
    for _, consultas in leituras[antes:]:
        assert consultas <= TETO_DO_RESOLVEDOR, consultas
    return len(capturadas) - sum(consultas for _, consultas in leituras[antes:])


def por_edital(client, presidente, leituras=None):
    identificar(client, "zeca.sem.vinculo", [])
    sem_vinculo = consultas_da_pagina(client, leituras)
    identificar(client, presidente, [])
    presidindo = consultas_da_pagina(client, leituras)
    return presidindo - sem_vinculo


@pytest.fixture
def base(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return gestor, api_client, manager_headers, process_payload


def test_o_membro_paga_o_mesmo_com_uma_e_com_onze_comissoes(client, base, monkeypatch):
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.processos.models import ProcessoSeletivo
    from tests.fixtures.comissao import constituir

    gestor, api_client, manager_headers, process_payload = base
    certame_p1(*base)
    chamadas = []
    original = a.do_edital

    def espiao(edital, ator, **kwargs):
        chamadas.append(edital.id)
        return original(edital, ator, **kwargs)

    monkeypatch.setattr(a, "do_edital", espiao)
    identificar(client, "joao", [])
    com_uma = consultas_da_pagina(client)

    # Dez comissões a mais, em Processos cujo Edital ainda está em elaboração.
    for n in range(2, 12):
        payload = {
            **process_payload,
            "institutionalCode": f"PS-2026-{n:03d}",
            "firstEdital": {
                "number": f"{n:02d}",
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {n}",
            },
        }
        cabecalhos = {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"160-escala-processo-{n}"}
        criado = api_client.post("/api/v1/admin/processos", payload, format="json", **cabecalhos)
        assert criado.status_code == 201, criado.content
        processo = ProcessoSeletivo.objects.get(pk=criado.json()["id"])
        constituir(gestor, processo, [("joao", Funcao.MEMBRO)], prefixo=f"160-escala-{n}")
    com_onze = consultas_da_pagina(client)

    assert com_uma == com_onze, (com_uma, com_onze)
    assert chamadas == [], "quem não preside não paga a derivação (FR-6856)"


def test_a_presidencia_paga_um_teto_por_edital_no_sorteio(client, base, resolvedor):
    from tests.fixtures.comissao import inscrever

    certame = certame_s1(*base, quantos=3)
    com_poucas = por_edital(client, "maria", resolvedor)

    inscrever(certame["edital"], 27, primeiro=900)
    com_muitas = por_edital(client, "maria", resolvedor)

    print(f"\nsorteio: {com_poucas} e {com_muitas} consultas por Edital presidido")
    assert com_poucas == com_muitas, (com_poucas, com_muitas)
    assert com_muitas <= TETO_POR_EDITAL_NO_SORTEIO, com_muitas


def test_a_presidencia_paga_um_teto_por_edital_na_pontuacao(client, base, resolvedor):
    certame_p1(*base)
    custo = por_edital(client, "maria", resolvedor)
    print(f"\npontuação: {custo} consultas por Edital presidido")
    assert custo <= TETO_POR_EDITAL_NA_PONTUACAO, custo


def test_a_presidencia_paga_um_teto_por_edital_na_convocacao(client, base, resolvedor):
    """A convocação é o caso caro do Centro (`TETO_DA_CONVOCACAO`, 240): cada lista apurada relê a
    leitura do recorte e as prévias. A página paga o mesmo, e só por quem preside."""
    from tests.fixtures.convocacao import montar_cenario_da_convocacao

    montar_cenario_da_convocacao(*base, prefixo="160-escala-conv")
    custo = por_edital(client, "maria", resolvedor)
    print(f"\nconvocação: {custo} consultas por Edital presidido")
    assert custo <= TETO_POR_EDITAL_NA_CONVOCACAO, custo


def test_a_versao_por_requisicao_nao_muda_o_que_a_derivacao_diz(client, base):
    """SC-2280: com e sem o contexto da versão vigente, as mesmas providências, na mesma ordem."""
    from processo_seletivo.publicacoes.application.selectors import versao_vigente_da_requisicao
    from processo_seletivo.seguranca.domain import Actor
    from tests.fixtures.convocacao import montar_cenario_da_convocacao

    edital, _, _ = montar_cenario_da_convocacao(*base, prefixo="160-escala-iguais")
    maria = Actor("maria", edital.processo.institution_scope, frozenset())

    def itens():
        andamento = a.do_edital(edital, maria)
        return [(i.natureza, i.ato, i.situacao, i.url, i.razao) for i in andamento.nivel_1.itens]

    sem = itens()
    with versao_vigente_da_requisicao():
        com = itens()
    assert sem == com
    assert sem


# --- 196: o termo constante de cada base (T027, FR-9844, FR-9847, SC-3606) ---------------------


def _carga_sem_trabalho(primeiro, quantos):
    from tests.performance.test_visao_institucional import publicar_direto

    publicar_direto(quantos, ano=2026, primeiro=primeiro)


@pytest.mark.parametrize(
    "papeis",
    [["publicador"], ["julgador"], ["elaborador"], ["homologador"], ["publicador", "julgador"]],
    ids=["publicador", "julgador", "elaborador", "homologador", "acumula"],
)
def test_o_papel_da_unidade_custa_o_mesmo_com_1_e_com_30_editais_sem_trabalho(
    client, settings, papeis
):
    """Cada base tem termo constante: sem trabalho dela, o número de consultas não cresce com os
    Editais da unidade, e a derivação não roda (D-009)."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    identificar(client, "pessoa.da.unidade", papeis)
    _carga_sem_trabalho(0, 1)
    com_um = consultas_da_pagina(client)
    _carga_sem_trabalho(1, 29)
    com_trinta = consultas_da_pagina(client)
    assert com_um == com_trinta, (com_um, com_trinta)


def test_acessos_e_formalizacao_custam_o_mesmo_com_1_e_com_30_editais_sem_trabalho():
    """As duas bases que o seletor de demonstração não concede, pela leitura direta."""
    from processo_seletivo.formalizacao.domain import nomes
    from processo_seletivo.interface import atividades as at
    from processo_seletivo.seguranca.acessos import GERIR
    from processo_seletivo.seguranca.domain import Actor

    pessoa = Actor("pessoa.da.unidade", "cefor", frozenset({GERIR, nomes.CAPACIDADE}))

    def medir():
        with CaptureQueriesContext(connection) as capturadas:
            at.ler(pessoa, vinculos=[], atribuicoes=[], carga={})
        return len(capturadas)

    _carga_sem_trabalho(0, 1)
    com_um = medir()
    _carga_sem_trabalho(1, 29)
    assert medir() == com_um


# --- 200: o termo de "Aguardando outros responsáveis" (T018, FR-10320 a FR-10322, SC-4108) --------


def _da_visita(client, leituras):
    """As leituras do resolvedor numa visita da página, depois de aquecida a sessão."""
    client.get(reverse("interface:minhas-etapas"))
    antes = len(leituras)
    client.get(reverse("interface:minhas-etapas"))
    return leituras[antes:]


def test_o_grupo_le_o_resolvedor_uma_vez_por_edital_com_linha_com_1_e_com_30_conduzidos(
    client, base, resolvedor
):
    """FR-10321, SC-4108: a presidência de um certame com linha no grupo, e a mesma presidência com
    29 Editais conduzidos a mais, sem linha. O acréscimo não cresce com os Editais sem linha."""
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.processos.models import ProcessoSeletivo
    from tests.fixtures.comissao import constituir

    gestor = base[0]
    certame = certame_s1(*base)
    identificar(client, "maria", [])
    com_um = _da_visita(client, resolvedor)
    assert [edital_id for edital_id, _ in com_um] == [certame["edital"].id], com_um

    _carga_sem_trabalho(1, 29)
    carga = ProcessoSeletivo.objects.get(institutional_code="PS-CARGA-2026-1")
    constituir(gestor, carga, [("maria", Funcao.PRESIDENTE)], prefixo="200-escala")
    com_trinta = _da_visita(client, resolvedor)

    print(f"\nresolvedor: {com_um} e {com_trinta}")
    assert [edital_id for edital_id, _ in com_trinta] == [certame["edital"].id]
    assert [n for _, n in com_um] == [n for _, n in com_trinta]
    assert all(n <= TETO_DO_RESOLVEDOR for _, n in com_trinta)


def test_o_grupo_custa_o_mesmo_com_1_e_com_10_pessoas_no_papel(client, base, resolvedor):
    """SC-4108: o número de pessoas com o papel não muda o custo (a FR-6923 da `161`, aqui)."""
    from django.contrib.auth import get_user_model
    from django.utils import timezone

    from processo_seletivo.seguranca.models import Vinculo

    certame_s1(*base)
    escopo = "cefor"

    def conceder(n):
        pessoa = get_user_model().objects.create(
            username=f"pessoa-200-{n}", first_name=f"Pessoa {n}", is_active=True
        )
        for papel in ("publicador", "julgador"):
            Vinculo.objects.create(
                pessoa=pessoa,
                escopo=escopo,
                papel=papel,
                concedido_em=timezone.now(),
                concedido_por="teste-200",
                motivo="o custo não cresce com as pessoas",
            )

    identificar(client, "maria", [])
    conceder(0)
    identificar(client, "zeca.sem.vinculo", [])
    zeca_com_uma = consultas_da_pagina(client)
    identificar(client, "maria", [])
    com_uma = consultas_da_pagina(client)
    for n in range(1, 10):
        conceder(n)
    identificar(client, "zeca.sem.vinculo", [])
    assert consultas_da_pagina(client) == zeca_com_uma, "quem não conduz não paga (FR-10322)"
    identificar(client, "maria", [])
    assert consultas_da_pagina(client) == com_uma
    assert resolvedor, "a presidência do certame tem linha no grupo"


def test_com_editais_com_linha_o_resolvedor_custa_um_termo_por_edital(
    base, resolvedor, monkeypatch
):
    """FR-10321 com N Editais **com** linha (code review do #664): a mesma presidência com 1 e com
    30 Editais em que o grupo tem linha. A derivação é substituída por uma providência de outro
    papel em cada Edital — o que se mede aqui é só o resolvedor e a memória da requisição."""
    from types import SimpleNamespace

    from processo_seletivo.comissoes.application.selectors import comissoes_da_pessoa
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.interface import atividades as at
    from processo_seletivo.interface import providencias as pr
    from processo_seletivo.processos.models import ProcessoSeletivo
    from processo_seletivo.seguranca.domain import Actor
    from tests.fixtures.comissao import constituir

    recurso = pr.Providencia(
        natureza=a.RECURSO,
        chave=(a.RECURSO, "1"),
        onde="Recursos",
        ato="Decidir 1 recurso",
        situacao=a.PENDENTE,
        responsavel=a.JULGA,
    )
    monkeypatch.setattr(
        a, "do_edital", lambda *args, **kwargs: SimpleNamespace(providencias=[recurso], perfis=[])
    )
    gestor = base[0]
    maria = Actor("maria", "cefor", frozenset())

    def consultas_do_resolvedor():
        resolvedor.clear()
        leitura = at.ler(maria, vinculos=comissoes_da_pessoa(maria), atribuicoes=[], carga={})
        assert leitura.quantas_com_outros == len(resolvedor)
        return [n for _, n in resolvedor]

    _carga_sem_trabalho(0, 1)
    constituir(
        gestor,
        ProcessoSeletivo.objects.get(institutional_code="PS-CARGA-2026-0"),
        [("maria", Funcao.PRESIDENTE)],
        prefixo="200-n1",
    )
    com_um = consultas_do_resolvedor()
    _carga_sem_trabalho(1, 29)
    constituir(
        gestor,
        ProcessoSeletivo.objects.get(institutional_code="PS-CARGA-2026-1"),
        [("maria", Funcao.PRESIDENTE)],
        prefixo="200-n30",
    )
    com_trinta = consultas_do_resolvedor()

    print(f"\nresolvedor por Edital com linha: {com_um} e {com_trinta}")
    assert len(com_um) == 1 and len(com_trinta) == 30
    assert com_um[0] <= TETO_DO_RESOLVEDOR
    acrescimo = sum(com_trinta) - sum(com_um)
    assert acrescimo <= 29 * TETO_DO_RESOLVEDOR_POR_EDITAL + TETO_DO_RESOLVEDOR_POR_PROCESSO, (
        com_trinta
    )

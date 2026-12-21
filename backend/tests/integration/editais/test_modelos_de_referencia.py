"""A verificação de cada modelo de referência do GPS, a cada execução da suíte (201, US3).

**Este teste prova compatibilidade, e não adequação** (FR-10433, D-006). Um modelo verde aqui se
aplica a um Edital vazio numa base sem publicação, chega à submissão com só os impedimentos que ele
declara, preserva as ligações entre Etapa, Evento, marco, documento e quadro, e classifica como o
arquivo diz que classifica — nesta versão do GPS. Ele não lê o texto como um jurista, não sabe se a
Resolução citada continua vigente nem se a ordem de convocação é a que o certame quer: isso é da
revisão de domínio, que o catálogo exige a cada versão (FR-10401, FR-10432).

**Parametrizado pelo catálogo da entrega e pelo modelo sintético** (research T-009, T-015). Com o
catálogo vazio, roda só o sintético; cada modelo real que entrar (T051) passa a rodar aqui sem
mudança neste arquivo. **O efeito esperado se escreve a partir da cláusula, antes de a simulação
rodar** (FR-10459): copiar o que a simulação devolve faria o teste confirmar a si mesmo.

A falha nomeia a chave, a versão e a recusa ou a divergência (FR-10431).
"""

from datetime import date
from decimal import Decimal

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.classificacao.application.previa import corte_da_ordem
from processo_seletivo.classificacao.domain import cenarios_da_previa as cenarios
from processo_seletivo.classificacao.domain import desempate, faixa
from processo_seletivo.classificacao.domain.universo_classificavel import preparar
from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.editais.domain import referencia
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.application.simulacao import simular_sorteio
from processo_seletivo.sorteios.domain.simulacao import CandidatoFicticio
from tests import referencia_sintetica as sintetico
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    aplicar_referencia,
    declarar_extracao,
    impedimentos,
    submeter,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ANCORA = date(2027, 6, 1)
#: O material fictício, no formato da Loteria Federal, para a simulação do sorteio.
MATERIAL = "048213 771904 302558 919007 116482"
OUTRO_MATERIAL = "519730 004271 663018 287459 930142"

#: Os modelos verificados: os da entrega, um a um, e o sintético.
MODELOS = [*sorted(catalogo.do_pacote().ofertas), sintetico.CHAVE]


@pytest.fixture(params=MODELOS)
def oferta(request, monkeypatch):
    if request.param == sintetico.CHAVE:
        monkeypatch.setattr(catalogo, "atual", sintetico.catalogo_sintetico)
    return catalogo.atual().oferta(request.param)


@pytest.fixture
def ator():
    return ator_institucional(*ELABORADORA)


def nome(oferta):
    return f"{oferta.modelo.chave}, versão {oferta.versao.numero}"


def aplicar(oferta, edital, ator):
    try:
        return aplicar_referencia(edital, ator, chave=oferta.modelo.chave, ancora=ANCORA)
    except DomainError as recusa:
        pytest.fail(f"{nome(oferta)}: a aplicação foi recusada — {recusa.code}: {recusa.detail}")


# ---- as verificações, uma função por pergunta ---------------------------------------------------


def verificar_impedimentos(oferta, edital):
    """Os impedimentos da submissão são exatamente os que o modelo declara (FR-10430)."""
    esperados = sorted(oferta.arquivo["verificacao"].get("impedimentos_esperados") or [])
    achados = impedimentos(edital)
    assert achados == esperados, (
        f"{nome(oferta)}: a submissão do derivado acusa {achados}, e o modelo declara {esperados}"
    )


def _nomes(conteudo):
    eventos = {e["id"]: e.get("description") for e in conteudo.get("schedule") or []}
    etapas = {e["id"]: e.get("name") for e in conteudo.get("stages") or []}
    perfis = {p["id"]: p.get("code") for p in conteudo.get("profiles") or []}
    modalidades = {
        m["id"]: m.get("code")
        for p in conteudo.get("profiles") or []
        for m in p.get("competitionModalities") or []
    }
    return eventos, etapas, perfis, modalidades


def ligacoes(conteudo):
    """As ligações do conteúdo, pelos nomes: o derivado tem identidades novas, e os nomes ficam."""
    eventos, etapas, perfis, modalidades = _nomes(conteudo)
    achadas = []
    for etapa in conteudo.get("stages") or []:
        achadas.append(
            ("etapa → evento", etapa.get("name"), eventos.get(etapa.get("scheduleEventId")))
        )
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            achadas.append(
                (
                    "marco → etapa",
                    perfil.get("code"),
                    marco.get("code"),
                    tuple(etapas.get(e) for e in marco.get("stages") or []),
                )
            )
            governada = (marco.get("cutRule") or {}).get("governedStage")
            achadas.append(
                (
                    "corte → etapa",
                    perfil.get("code"),
                    marco.get("code"),
                    etapas.get(governada, governada),
                )
            )
        for linha in perfil.get("vacancyTable") or []:
            achadas.append(
                (
                    "quadro → modalidade",
                    perfil.get("code"),
                    modalidades.get(linha.get("modalityId"), linha.get("modalityId")),
                )
            )
    for documento in conteudo.get("documentRequirements") or []:
        achadas.append(
            ("documento → perfil", documento.get("key"), perfis.get(documento.get("profileId")))
        )
    return sorted(achadas, key=repr)


def verificar_ligacoes(oferta, edital):
    modelo = elevar(oferta.conteudo)
    derivado = edital_snapshot(edital)
    for colecao in ("profiles", "schedule", "stages", "documentRequirements"):
        assert len(derivado[colecao]) == len(modelo[colecao]), (
            f"{nome(oferta)}: {colecao} tem {len(derivado[colecao])} no derivado e "
            f"{len(modelo[colecao])} no modelo"
        )
    assert ligacoes(derivado) == ligacoes(modelo), f"{nome(oferta)}: as ligações divergem"


def verificar_deslocamento(oferta, edital):
    """A âncora cai na data dada, e as distâncias entre os Eventos são as do arquivo."""
    modelo = oferta.modelo
    esperadas = referencia.datas_calculadas(
        elevar(oferta.conteudo), ancora_id=modelo.ancora, data=ANCORA, hoje=ANCORA
    )
    gravadas = {
        e.description: e.start_at.astimezone(referencia.FUSO)
        for e in edital.cronograma.eventos.all()
    }
    assert gravadas == {data.descricao: data.inicio for data in esperadas}, (
        f"{nome(oferta)}: as datas do derivado não são as da âncora {ANCORA}"
    )
    ancora = next(data for data in esperadas if data.ancora)
    assert ancora.inicio.date() == ANCORA, f"{nome(oferta)}: a âncora não caiu na data dada"


def _simular_sorteio(oferta, perfil, marco, derivado, esperado, material):
    vagas = perfil.get("immediateVacancies") or 0
    total = 3 * (int(esperado["alvo"]) + int(esperado.get("excedente") or 0))
    candidatos = [
        CandidatoFicticio(id=f"F{indice:03d}", nome=f"Pessoa {indice}", lista_id=None)
        for indice in range(total)
    ]
    return simular_sorteio(
        marco,
        perfil_id=perfil["id"],
        metodo=marco.get("drawMethod") or derivado.get("drawMethod"),
        material=material,
        candidatos=candidatos,
        recortes=[{"lista_id": None, "rotulo": "Ampla concorrência", "vagas": vagas}],
    )


def verificar_sorteio(oferta, perfil, marco, derivado, esperado):
    """A ordem sai do sorteio, e o corte leva alvo mais excedente (FR-10459)."""
    rotulo = f"{nome(oferta)}, Perfil {perfil['code']} ({esperado['clausula']})"
    previa = _simular_sorteio(oferta, perfil, marco, derivado, esperado, MATERIAL)
    ampla = previa["recortes"][0]
    ordem = [item["inscricao_id"] for item in ampla["ordem"]]
    assert sorted(item["posicao"] for item in ampla["ordem"]) == list(range(1, len(ordem) + 1)), (
        f"{rotulo}: a ordem sorteada não é uma posição para cada pessoa"
    )
    assert ordem != sorted(ordem), f"{rotulo}: a ordem é a da inscrição, e não a do sorteio"
    outra = _simular_sorteio(oferta, perfil, marco, derivado, esperado, OUTRO_MATERIAL)
    assert [i["inscricao_id"] for i in outra["recortes"][0]["ordem"]] != ordem, (
        f"{rotulo}: outro material sorteado deu a mesma ordem"
    )
    dentro = int(esperado["alvo"]) + int(esperado.get("excedente") or 0)
    assert ampla["corte"]["progrediram"] == ordem[:dentro], (
        f"{rotulo}: o corte não leva as {dentro} primeiras posições sorteadas "
        f"({esperado['efeito']})"
    )


def verificar_pontuacao(oferta, perfil, marco, derivado, esperado):
    """A ordem pelas notas dadas, o desempate e quem fica dentro do corte (FR-10459)."""
    rotulo = f"{nome(oferta)}, Perfil {perfil['code']} ({esperado['clausula']})"
    etapas = {str(e["id"]): e for e in derivado["stages"]}
    etapa_do_marco = (marco.get("stages") or [None])[-1]
    pessoas = list(esperado["notas"])
    candidatos = [
        {
            "slot": indice,
            "nome": pessoa,
            "notas": {etapa_do_marco: Decimal(esperado["notas"][pessoa])},
            "portas": [],
            "eliminado_em": None,
            "fatos": {},
        }
        for indice, pessoa in enumerate(pessoas)
    ]
    por_inscricao = {f"F{indice:03d}": pessoa for indice, pessoa in enumerate(pessoas)}
    classificaveis, sem_posicao = preparar(marco, etapas, cenarios.inscritos(candidatos))
    criterios = sorted(marco.get("tiebreakers") or [], key=lambda c: c.get("order") or 0)
    ordem = desempate.ordenar_com_trajetoria(classificaveis, criterios)
    regra = faixa.normalizar(marco.get("cutRule"))
    corte = corte_da_ordem(
        regra,
        ordem,
        sem_posicao,
        alvo=int(regra["targetCount"]) if regra else None,
        suplentes=regra["surplusCount"] if regra else None,
    )
    obtida = [por_inscricao[item["inscricao_id"]] for item in ordem]
    assert obtida == esperado["ordem_esperada"], (
        f"{rotulo}: a ordem é {obtida}, e a cláusula diz {esperado['ordem_esperada']}"
    )
    dentro = [por_inscricao[i] for i in corte["progrediram"]]
    assert dentro == esperado["dentro_do_corte"], (
        f"{rotulo}: dentro do corte ficaram {dentro}, e a cláusula diz "
        f"{esperado['dentro_do_corte']}"
    )


def verificar_classificacao(oferta, edital):
    derivado = edital_snapshot(edital)
    declarados = oferta.arquivo["verificacao"]["perfis"]
    for perfil in derivado["profiles"]:
        for marco in perfil.get("classificationMilestones") or []:
            esperado = declarados.get(perfil["code"])
            assert esperado, f"{nome(oferta)}: o Perfil {perfil['code']} não declara efeito"
            if marco.get("orderProduction") == "POR_SORTEIO":
                assert esperado["forma"] == "SORTEIO", f"{nome(oferta)}: {perfil['code']}"
                verificar_sorteio(oferta, perfil, marco, derivado, esperado)
            else:
                assert esperado["forma"] == "PONTUACAO", f"{nome(oferta)}: {perfil['code']}"
                verificar_pontuacao(oferta, perfil, marco, derivado, esperado)


# ---- os casos, por modelo -----------------------------------------------------------------------


def test_aplica_numa_base_sem_publicacao_e_chega_a_submissao(oferta, vazio_sem_publicado, ator):
    """FR-10430, FR-10439: aplica, acusa só o que declara e, com a extração, submete."""
    edital = aplicar(oferta, vazio_sem_publicado, ator)
    verificar_impedimentos(oferta, edital)

    declarar_extracao(edital)
    try:
        submetido = submeter(edital, ator)
    except DomainError as recusa:
        pytest.fail(f"{nome(oferta)}: a submissão foi recusada — {recusa.detail}")

    assert submetido.status == Edital.Status.EM_REVISAO
    assert not Edital.objects.filter(
        status__in=(Edital.Status.PUBLICADO, Edital.Status.ENCERRADO)
    ).exists()
    assert not VersaoConsolidada.objects.exists()


def test_as_ligacoes_e_o_deslocamento(oferta, vazio_sem_publicado, ator):
    edital = aplicar(oferta, vazio_sem_publicado, ator)
    verificar_ligacoes(oferta, edital)
    verificar_deslocamento(oferta, edital)


def test_a_classificacao_tem_o_efeito_que_a_clausula_declara(oferta, vazio_sem_publicado, ator):
    edital = aplicar(oferta, vazio_sem_publicado, ator)
    verificar_classificacao(oferta, edital)


def test_a_aplicacao_se_reconstroi_a_partir_do_evento(oferta, vazio_sem_publicado, ator):
    """FR-10426, SC-4210."""
    edital = aplicar(oferta, vazio_sem_publicado, ator)
    evento = RegistroAuditoria.objects.get(operation=servico.OPERACAO, aggregate_id=edital.id)
    _, resumo = servico.reconstruir(evento)
    assert resumo == evento.detalhe["resumo_aplicado"], f"{nome(oferta)}: a reconstrução diverge"


# ---- as provas do guardião (SC-4205) ------------------------------------------------------------


@pytest.fixture
def destino(catalogo_sintetico, vazio_sem_publicado):
    return vazio_sem_publicado


def test_um_valor_que_a_regra_vigente_recusa_faz_a_verificacao_falhar_com_a_recusa(
    destino, ator, tmp_path, monkeypatch
):
    """Um Perfil sem marco: a gravação aceita, a forma do arquivo aceita, a submissão recusa."""

    def perfil_sem_marco(dados):
        pon = next(p for p in dados["conteudo"]["profiles"] if p["code"] == "PON")
        pon["classificationMilestones"] = []
        del dados["verificacao"]["perfis"]["PON"]

    alterado = sintetico.catalogo_alterado(tmp_path, perfil_sem_marco)
    monkeypatch.setattr(catalogo, "atual", lambda: alterado)
    oferta = alterado.oferta(sintetico.CHAVE)
    assert alterado.problemas() == [], "o arquivo alterado tem de passar no guardião de forma"

    edital = aplicar(oferta, destino, ator)
    with pytest.raises(AssertionError) as falha:
        verificar_impedimentos(oferta, edital)

    assert f"{sintetico.CHAVE}, versão 1" in str(falha.value)
    assert "a submissão do derivado acusa" in str(falha.value)


def test_um_efeito_esperado_trocado_faz_a_simulacao_falhar(destino, ator, tmp_path, monkeypatch):
    def ordem_trocada(dados):
        pon = dados["verificacao"]["perfis"]["PON"]
        pon["ordem_esperada"] = list(reversed(pon["ordem_esperada"]))

    alterado = sintetico.catalogo_alterado(tmp_path, ordem_trocada)
    monkeypatch.setattr(catalogo, "atual", lambda: alterado)
    oferta = alterado.oferta(sintetico.CHAVE)

    edital = aplicar(oferta, destino, ator)
    with pytest.raises(AssertionError) as falha:
        verificar_classificacao(oferta, edital)

    assert "Perfil PON (item 1.2 do edital sintético)" in str(falha.value)


def test_um_corte_esperado_errado_no_sorteio_faz_a_simulacao_falhar(
    destino, ator, tmp_path, monkeypatch
):
    def excedente_errado(dados):
        dados["verificacao"]["perfis"]["SOR"]["excedente"] = 0

    alterado = sintetico.catalogo_alterado(tmp_path, excedente_errado)
    monkeypatch.setattr(catalogo, "atual", lambda: alterado)
    oferta = alterado.oferta(sintetico.CHAVE)

    edital = aplicar(oferta, destino, ator)
    with pytest.raises(AssertionError) as falha:
        verificar_classificacao(oferta, edital)

    assert "o corte não leva as 10 primeiras" in str(falha.value)

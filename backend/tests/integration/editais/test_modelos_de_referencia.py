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

from contextlib import nullcontext
from datetime import date
from decimal import Decimal

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.classificacao.application.previa import corte_da_ordem
from processo_seletivo.classificacao.domain import cenarios_da_previa as cenarios
from processo_seletivo.classificacao.domain import desempate, faixa
from processo_seletivo.classificacao.domain.universo_classificavel import preparar
from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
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
from tests.fixtures.edital import de_antes_da_pergunta_do_atendimento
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

#: Os sintéticos, cada um no seu catálogo: o do contrato e o dos grupos de prioridade (204).
SINTETICOS = {
    sintetico.CHAVE: sintetico.catalogo_sintetico,
    sintetico.CHAVE_COM_GRUPOS: sintetico.catalogo_com_grupos,
}
#: Os modelos verificados: os da entrega, um a um, e os sintéticos.
MODELOS = [*sorted(catalogo.do_pacote().ofertas), *SINTETICOS]


@pytest.fixture(params=MODELOS)
def oferta(request, monkeypatch):
    if request.param in SINTETICOS:
        monkeypatch.setattr(catalogo, "atual", SINTETICOS[request.param])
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


def _listas(perfil, esperado):
    """Os recortes reservados que o efeito declara, pelo código da Modalidade: `{id: alvo}`."""
    por_codigo = {m["code"]: m["id"] for m in perfil.get("competitionModalities") or []}
    return {
        por_codigo[codigo]: int(declarado["alvo"])
        for codigo, declarado in (esperado.get("listas") or {}).items()
    }


def _vagas_do_quadro(perfil, lista_id):
    """As vagas do recorte no quadro do derivado; sem quadro, as do Perfil (ampla única)."""
    for linha in perfil.get("vacancyTable") or []:
        if str(linha.get("modalityId")) == str(lista_id) or (
            lista_id is None and linha.get("modalityId") is None
        ):
            return int(linha.get("immediateVacancies") or 0)
    return int(perfil.get("immediateVacancies") or 0)


def _simular_sorteio(oferta, perfil, marco, derivado, esperado, material):
    excedente = int(esperado.get("excedente") or 0)
    listas = _listas(perfil, esperado)
    # Três vezes o que cabe no corte declarado, em cada recorte: sobra gente fora dele em todos.
    candidatos = [
        CandidatoFicticio(id=f"F{indice:04d}", nome=f"Pessoa {indice}", lista_id=None)
        for indice in range(3 * (int(esperado["alvo"]) + excedente))
    ]
    for lista_id, alvo in listas.items():
        inicio = len(candidatos)
        candidatos += [
            CandidatoFicticio(id=f"F{indice:04d}", nome=f"Pessoa {indice}", lista_id=str(lista_id))
            for indice in range(inicio, inicio + 3 * (alvo + excedente))
        ]
    # Os recortes e as vagas vêm do derivado, e não do efeito declarado: é o alvo que o derivado
    # dá a cada recorte que se confere com a cláusula.
    recortes = [
        {"lista_id": None, "rotulo": "Ampla concorrência", "vagas": _vagas_do_quadro(perfil, None)}
    ] + [
        {
            "lista_id": str(lista_id),
            "rotulo": str(lista_id),
            "vagas": _vagas_do_quadro(perfil, lista_id),
        }
        for lista_id in listas
    ]
    return simular_sorteio(
        marco,
        perfil_id=perfil["id"],
        metodo=marco.get("drawMethod") or derivado.get("drawMethod"),
        material=material,
        candidatos=candidatos,
        recortes=recortes,
    )


def verificar_sorteio(oferta, perfil, marco, derivado, esperado):
    """A ordem sai do sorteio em cada recorte, e o corte leva alvo mais excedente (FR-10459)."""
    rotulo = f"{nome(oferta)}, Perfil {perfil['code']} ({esperado['clausula']})"
    previa = _simular_sorteio(oferta, perfil, marco, derivado, esperado, MATERIAL)
    outra = _simular_sorteio(oferta, perfil, marco, derivado, esperado, OUTRO_MATERIAL)
    excedente = int(esperado.get("excedente") or 0)
    alvos = [int(esperado["alvo"]), *_listas(perfil, esperado).values()]
    assert len(previa["recortes"]) == len(alvos), f"{rotulo}: os recortes não são os declarados"
    for recorte, de_novo, alvo in zip(previa["recortes"], outra["recortes"], alvos, strict=True):
        ordem = [item["inscricao_id"] for item in recorte["ordem"]]
        assert sorted(item["posicao"] for item in recorte["ordem"]) == list(
            range(1, len(ordem) + 1)
        ), f"{rotulo}: a ordem sorteada não é uma posição para cada pessoa"
        assert ordem != sorted(ordem), f"{rotulo}: a ordem é a da inscrição, e não a do sorteio"
        assert [i["inscricao_id"] for i in de_novo["ordem"]] != ordem, (
            f"{rotulo}: outro material sorteado deu a mesma ordem"
        )
        assert recorte["alvo"] == alvo, (
            f"{rotulo}: o alvo do recorte {recorte.get('rotulo')} é {recorte['alvo']}, e a "
            f"cláusula diz {alvo}"
        )
        dentro = alvo + excedente
        assert recorte["corte"]["progrediram"] == ordem[:dentro], (
            f"{rotulo}: o corte do recorte {recorte.get('rotulo')} não leva as {dentro} primeiras "
            f"posições sorteadas ({esperado['efeito']})"
        )


def _valor_do_fato(fato, valor):
    return date.fromisoformat(valor) if fato.get("type") == "DATA" else int(valor)


def verificar_pontuacao(oferta, perfil, marco, derivado, esperado):
    """A ordem pelas notas dadas, o desempate e quem fica dentro do corte (FR-10459).

    `notas` dá, por pessoa, a nota da última Etapa do marco ou, num objeto, a nota de cada Etapa
    pelo nome; `fatos` dá os fatos declarados do desempate, pelo código; `grupos`, o grupo de
    prioridade de cada pessoa, pelo nome (204) — e quem os declara tem a prioridade no marco.
    """
    rotulo = f"{nome(oferta)}, Perfil {perfil['code']} ({esperado['clausula']})"
    etapas = {str(e["id"]): e for e in derivado["stages"]}
    por_nome = {e["name"]: str(e["id"]) for e in derivado["stages"]}
    fatos = {f["code"]: f for f in perfil.get("declaredFacts") or []}
    etapa_do_marco = (marco.get("stages") or [None])[-1]

    def notas(pessoa):
        dadas = esperado["notas"][pessoa]
        if not isinstance(dadas, dict):
            return {etapa_do_marco: Decimal(dadas)}
        return {por_nome[etapa]: Decimal(nota) for etapa, nota in dadas.items()}

    def fatos_de(pessoa):
        return {
            str(fatos[codigo]["id"]): _valor_do_fato(fatos[codigo], valor)
            for codigo, valor in (esperado.get("fatos") or {}).get(pessoa, {}).items()
        }

    prioriza = grupos_de_prioridade.prioriza(marco)
    assert prioriza == ("grupos" in esperado), (
        f"{rotulo}: a prioridade por grupo do marco é {prioriza}, e o efeito não diz o mesmo"
    )
    ids = {g["name"]: str(g["id"]) for g in grupos_de_prioridade.do_edital(derivado)}
    grupo_de = {pessoa: ids[g] for pessoa, g in (esperado.get("grupos") or {}).items()}

    pessoas = list(esperado["notas"])
    candidatos = [
        {
            "slot": indice,
            "nome": pessoa,
            "notas": notas(pessoa),
            "portas": [],
            "eliminado_em": None,
            "fatos": fatos_de(pessoa),
            "grupo": grupo_de.get(pessoa),
        }
        for indice, pessoa in enumerate(pessoas)
    ]
    por_inscricao = {f"F{indice:03d}": pessoa for indice, pessoa in enumerate(pessoas)}
    classificaveis, sem_posicao = preparar(marco, etapas, cenarios.inscritos(candidatos))
    criterios = sorted(marco.get("tiebreakers") or [], key=lambda c: c.get("order") or 0)
    ordem = desempate.ordenar_com_trajetoria(
        classificaveis,
        criterios,
        precedencia=grupos_de_prioridade.precedencia(derivado) if prioriza else None,
    )
    regra = faixa.normalizar(marco.get("cutRule"))
    alvo = None
    if regra:
        alvo = (
            int(regra["targetCount"])
            if regra["targetKind"] == faixa.ALVO_FIXO
            else _vagas_do_quadro(perfil, None)
        )
    corte = corte_da_ordem(
        regra,
        ordem,
        sem_posicao,
        alvo=alvo,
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


def verificar_configuracao(oferta, perfil, marco, derivado, esperado):
    """O que o efeito declara e a simulação não alcança: corte, cadastro, convocação, recurso,
    quadro e sequência de convocação.

    Cada chave é opcional, e só a declarada se confere — mas a declarada se confere contra o
    derivado, e não contra o arquivo: é o derivado que conduz o certame.
    """
    rotulo = f"{nome(oferta)}, Perfil {perfil['code']}, marco {marco.get('code')}"
    etapas = {str(e["id"]): e.get("name") for e in derivado["stages"]}
    corte = marco.get("cutRule") or {}
    declarado = esperado.get("corte") or {}
    obtido = {
        "tipo": corte.get("targetKind"),
        "governa": etapas.get(str(corte.get("governedStage")), corte.get("governedStage")),
        "continuacao": corte.get("continuation"),
    }
    for chave, valor in declarado.items():
        assert obtido[chave] == valor, (
            f"{rotulo}: o corte tem {chave}={obtido[chave]!r}, e a cláusula diz {valor!r}"
        )
    if "recurso" in esperado:
        janela = marco.get("appealWindow")
        obtida = (
            None
            if janela is None
            else {"admite": janela.get("admits"), "dias": janela.get("durationDays")}
        )
        assert obtida == esperado["recurso"], (
            f"{rotulo}: o recurso é {obtida}, e a cláusula diz {esperado['recurso']}"
        )
    for chave, campo in (("cadastro", "reserveType"), ("convocacao", "callForm")):
        if chave in esperado:
            assert perfil.get(campo) == esperado[chave], (
                f"{rotulo}: {campo} é {perfil.get(campo)!r}, e a cláusula diz {esperado[chave]!r}"
            )
    codigos = {str(m["id"]): m["code"] for m in perfil.get("competitionModalities") or []}
    if "quadro" in esperado:
        obtido = {
            codigos.get(str(linha.get("modalityId")), "AMPLA"): linha.get("immediateVacancies")
            for linha in perfil.get("vacancyTable") or []
        }
        assert obtido == esperado["quadro"], (
            f"{rotulo}: o quadro é {obtido}, e a cláusula diz {esperado['quadro']}"
        )
    if "sequencia" in esperado:
        sequencia = perfil.get("convocationSequence") or {}
        obtida = {
            "posicoes": [
                codigos[str(p)] if p else "AMPLA" for p in sequencia.get("positions") or []
            ],
            "fim": sequencia.get("endRule"),
        }
        assert obtida == esperado["sequencia"], (
            f"{rotulo}: a sequência de convocação é {obtida}, e a cláusula diz "
            f"{esperado['sequencia']}"
        )
    if "reversao" in esperado:
        obtida = (perfil.get("vacancyReversion") or {}).get("kind")
        assert obtida == esperado["reversao"], (
            f"{rotulo}: a reversão é {obtida!r}, e a cláusula diz {esperado['reversao']!r}"
        )


def verificar_etapas(oferta, edital):
    """As Etapas que o efeito declara: a quem alcançam e o que acontece a quem não passa."""
    derivado = edital_snapshot(edital)
    por_nome = {e["name"]: e for e in derivado["stages"]}
    campos = {
        "modalidades": "modalityCodes",
        "desfavoravel": "unfavorableOutcomeEffect",
        "ausencia": "absenceEffect",
        "eliminatoria": "eliminatory",
        "classificatoria": "classificatory",
    }
    for nome_da_etapa, declarado in (oferta.arquivo["verificacao"].get("etapas") or {}).items():
        etapa = por_nome.get(nome_da_etapa)
        assert etapa, f"{nome(oferta)}: a Etapa «{nome_da_etapa}» não está no derivado"
        for chave, valor in declarado.items():
            obtido = etapa.get(campos[chave])
            assert obtido == valor, (
                f"{nome(oferta)}, Etapa «{nome_da_etapa}»: {campos[chave]} é {obtido!r}, e a "
                f"cláusula diz {valor!r}"
            )


def verificar_classificacao(oferta, edital):
    derivado = edital_snapshot(edital)
    declarados = oferta.arquivo["verificacao"]["perfis"]
    for perfil in derivado["profiles"]:
        for marco in perfil.get("classificationMilestones") or []:
            do_perfil = declarados.get(perfil["code"])
            assert do_perfil, f"{nome(oferta)}: o Perfil {perfil['code']} não declara efeito"
            # O Perfil de dois marcos declara o efeito de cada um pelo código do marco.
            esperado = (
                {**do_perfil, **do_perfil["marcos"][marco["code"]]}
                if "marcos" in do_perfil
                else do_perfil
            )
            verificar_configuracao(oferta, perfil, marco, derivado, esperado)
            if marco.get("orderProduction") == "POR_SORTEIO":
                assert esperado["forma"] == "SORTEIO", f"{nome(oferta)}: {perfil['code']}"
                verificar_sorteio(oferta, perfil, marco, derivado, esperado)
            else:
                assert esperado["forma"] == "PONTUACAO", f"{nome(oferta)}: {perfil['code']}"
                verificar_pontuacao(oferta, perfil, marco, derivado, esperado)


# ---- os casos, por modelo -----------------------------------------------------------------------


def _como_se_lancou(oferta):
    """A versão lançada antes da `217` não diz onde se publica nem como se atende, e não se edita.

    Quem a usa responde às duas no derivado; aqui, a falta delas é perdoada, e o resto se confere.
    """
    if "callVenue" in oferta.conteudo:
        return nullcontext()
    return de_antes_da_pergunta_do_atendimento()


def test_aplica_numa_base_sem_publicacao_e_chega_a_submissao(oferta, vazio_sem_publicado, ator):
    """FR-10430, FR-10439: aplica, acusa só o que declara e, com a extração, submete."""
    with _como_se_lancou(oferta):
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
    verificar_etapas(oferta, edital)


def test_o_derivado_leva_os_grupos_com_identidade_propria(vazio_sem_publicado, ator, monkeypatch):
    """204, FR-10827: a lista na ordem, e nenhuma identidade do arquivo."""
    montado = sintetico.catalogo_com_grupos()
    assert montado.problemas() == [], "o arquivo com grupos passa no guardião de forma"
    monkeypatch.setattr(catalogo, "atual", lambda: montado)
    edital = aplicar(montado.oferta(sintetico.CHAVE_COM_GRUPOS), vazio_sem_publicado, ator)

    derivado = edital_snapshot(edital)
    campos = ("position", "name", "definition")
    assert [[g[c] for c in campos] for g in derivado["priorityGroups"]] == [
        [g[c] for c in campos] for g in sintetico.GRUPOS
    ]
    assert not {g["id"] for g in derivado["priorityGroups"]} & {g["id"] for g in sintetico.GRUPOS}
    assert [e["provesPriorityGroup"] for e in derivado["stages"]] == [True, False]


def test_o_modelo_anterior_aos_grupos_e_elevado_sem_eles():
    """204, SC-4603: o arquivo do primeiro sintético é de um esquema que não os conhecia."""
    conteudo = sintetico.arquivo()["conteudo"]
    assert "priorityGroups" not in conteudo
    assert elevar(conteudo)["priorityGroups"] == []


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

    assert "não leva as 10 primeiras" in str(falha.value)

"""A consulta do endereço, os sinais, as colunas, as contagens e as vizinhas (216), sem banco."""

import pytest
from django.http import QueryDict

from processo_seletivo.convocacao.domain import atendimento as a
from processo_seletivo.convocacao.domain import documentos as dominio
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import orientacao as o
from processo_seletivo.convocacao.domain import resposta as r
from processo_seletivo.interface import quadro_da_convocacao as q
from tests.fixtures import atendimento as f


def parcial(*, nome="Pessoa", estado=f.VENCIDA):
    """Enviou o diploma, falta o histórico, e só começou o Requerimento."""
    return f.linha(
        estado,
        f.item("diploma", f.RECEBIDO, ordem=1),
        f.item("historico", ordem=2),
        pedido=f.requerimento(r.COMECADO),
        nome=nome,
    )


def completa(*, nome="Pessoa", estado=f.VENCIDA):
    return f.linha(
        estado,
        f.item("diploma", f.RECEBIDO, ordem=1),
        f.item("historico", f.RECEBIDO, ordem=2),
        pedido=f.requerimento(r.ENVIADO),
        nome=nome,
    )


def nada(*, nome="Pessoa", estado=f.VENCIDA):
    return f.linha(estado, f.item("diploma", ordem=1), f.item("historico", ordem=2), nome=nome)


# --- O endereço (FR-12121) ------------------------------------------------------------------------


def test_a_consulta_vai_e_volta_pelo_endereco():
    consulta = q.Consulta(
        grupo=a.INDIVIDUAL,
        passos=(a.CONFERIR, a.PRONTA),
        entrega=q.PARTE,
        falta="historico",
        requerimento=q.COMECADO,
        q="Ana & Zé",
        ordem=q.POR_DOCUMENTOS,
        pagina=3,
    )
    url = q.endereco("/c", "lista-1", consulta)

    lida, avisos = q.ler(QueryDict(url.split("?")[1]))

    assert lida == consulta and not avisos
    assert url.startswith("/c?lista=lista-1&")


@pytest.mark.parametrize(
    "texto",
    ["grupo=x", "passo=x", "entrega=x", "requerimento=x"],
)
def test_o_filtro_que_nao_existe_e_ignorado_e_dito(texto):
    consulta, avisos = q.ler(QueryDict(texto))

    assert consulta == q.Consulta()
    assert len(avisos) == 1 and "foi ignorado" in avisos[0]


@pytest.mark.parametrize("pagina", ["0", "-1", "abc", "9999999999", "", "²"])
def test_pagina_que_nao_e_numero_e_a_primeira(pagina):
    assert q.ler(QueryDict(mutable=True))[0].pagina == 1
    dados = QueryDict(mutable=True)
    dados["pagina"] = pagina
    assert q.ler(dados)[0].pagina == 1


# --- Os sinais (FR-12113, FR-12114) ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("item", "esperado"),
    [
        (f.item("x"), q.NAO_ENVIADO),
        (f.item("x", situacao=dominio.FACULTATIVO), q.FACULTATIVO),
        (f.item("x", condicional=True), q.A_VERIFICAR),
        (f.item("x", f.RECEBIDO), q.ENVIADO),
        (f.item("x", f.RECEBIDO, arquivo=False), q.APROVEITADO),
        (f.item("x", nomes.ITEM_COMPLEMENTADO), q.REENVIADO),
        (f.item("x", f.PENDENTE), q.PENDENTE),
        (f.item("x", f.CONFORME), q.CONFORME),
        (f.item("x", nomes.ITEM_NAO_SE_APLICA), q.NAO_SE_APLICA),
        (f.item("x", situacao=dominio.NAO_SE_APLICA), q.NAO_EXIGIDO),
        (None, q.NAO_EXIGIDO),
    ],
)
def test_cada_situacao_tem_o_seu_sinal(item, esperado):
    assert q.sinal_do_item(item).codigo == esperado


def test_so_o_conforme_usa_a_marca_de_aceito():
    """Conferido ou não, "enviado" nunca se lê como aceito."""
    conforme = q.SINAIS[q.CONFORME]
    demais = [s for s in q.SINAIS.values() if s.codigo != q.CONFORME]

    assert conforme.marca not in {s.marca for s in demais}
    assert not [s for s in demais if "aceito" in s.explicacao or s.palavra == conforme.palavra]


# --- As colunas (FR-12111, FR-12112, FR-12115) ----------------------------------------------------


def test_o_cabecalho_conta_quem_deve_e_nao_enviou():
    linhas = [
        parcial(),
        completa(),
        f.linha(
            f.VENCIDA,
            f.item("diploma", f.PENDENTE, ordem=1),
            f.item("historico", condicional=True, ordem=2),
            f.item("laudo", situacao=dominio.FACULTATIVO, ordem=3),
            pedido=f.requerimento(r.ENVIADO),
        ),
    ]

    diploma, historico, laudo, requerimento = q.colunas(linhas)

    assert (diploma.sem_enviar, diploma.pendentes) == (0, 1)
    assert historico.sem_enviar == 1, "o que está sob condição não conta como falta"
    assert laudo.sem_enviar == 0, "nem o facultativo"
    assert requerimento.requerimento and requerimento.sem_enviar == 1


def test_o_pendente_sem_arquivo_nenhum_conta_nas_duas():
    [coluna] = q.colunas([f.linha(f.VENCIDA, f.item("diploma", f.PENDENTE, nunca_enviado=True))])

    assert (coluna.sem_enviar, coluna.pendentes) == (1, 1)


def test_a_coluna_atravessa_a_retificacao_pela_chave():
    """R-005: a mesma chave em duas versões é uma coluna, com o nome e a posição da mais nova."""
    antes = f.linha(f.VENCIDA, f.item("cpf", f.RECEBIDO, nome="CPF", ordem=9, gravada_em="1"))
    depois = f.linha(
        f.VENCIDA,
        f.item("cpf", f.RECEBIDO, nome="CPF ou comprovante", ordem=1, gravada_em="2"),
        f.item("diploma", f.RECEBIDO, ordem=5, gravada_em="2"),
    )

    assert [c.nome for c in q.colunas([antes, depois])] == ["CPF ou comprovante", "Diploma"]


@pytest.mark.parametrize(("documentos", "modo"), [(1, q.MATRIZ), (6, q.MATRIZ), (7, q.O_QUE_FALTA)])
def test_acima_de_sete_colunas_a_matriz_da_lugar_ao_que_falta(documentos, modo):
    linha = f.linha(
        f.VENCIDA,
        *(f.item(f"doc{i}", f.RECEBIDO, ordem=i) for i in range(documentos)),
        pedido=f.requerimento(r.ENVIADO),
    )

    quadro = q.montar([linha], q.Consulta())

    assert quadro.modo == modo
    # E não depende do filtro: a troca é do grupo (FR-12112).
    assert q.montar([linha], q.Consulta(grupo=a.INDIVIDUAL, q="ninguém")).modo == modo


def test_sem_item_pedido_nao_ha_matriz():
    assert q.montar([f.linha(f.VENCIDA)], q.Consulta()).modo == q.SITUACAO


def test_a_lista_incompleta_se_diz_no_lugar_dos_sinais():
    linhas = [completa(), f.linha(f.VENCIDA, lista_completa=False)]

    quadro = q.montar(linhas, q.Consulta())

    assert {c["sinal"].codigo for c in quadro.linhas[1]["celulas"][:2]} == {q.SEM_REGISTRO}
    assert quadro.colunas[0].sem_enviar == 0


def test_quem_atende_por_outro_meio_nao_tem_a_lista_incompleta():
    """214, FR-11879: a resposta é indeterminada pela orientação, e não por falha do registro."""
    linhas = [completa(), f.linha(f.VENCIDA, f.item("outro"), orientacao=o.PRESENCIAL)]

    quadro = q.montar(linhas, q.Consulta())

    assert q.SEM_REGISTRO not in {c["sinal"].codigo for c in quadro.linhas[1]["celulas"]}


# --- Os grupos e os filtros -----------------------------------------------------------------------


def test_os_grupos_somam_todas_e_o_primeiro_com_gente_vem_aberto():
    """FR-12100, FR-12103, SC-5900."""
    linhas = [nada(), nada(estado=f.NAO_INICIADO), completa(estado=f.EM_CURSO)]

    quadro = q.montar(linhas, q.Consulta())

    assert sum(g["quantas"] for g in quadro.grupos) == 3
    assert [g["codigo"] for g in quadro.grupos] == list(a.GRUPOS)
    assert quadro.consulta.grupo == a.SEM_ENVIO, "ninguém a decidir: abre o seguinte"
    em_curso = next(g for g in quadro.grupos if g["codigo"] == a.EM_CURSO)
    assert em_curso["por_conferir"] == 1, "documento a conferir com o prazo correndo"


def test_os_filtros_se_somam():
    ana, bia, caio = parcial(nome="Ana"), completa(nome="Bia"), parcial(nome="Caio")
    linhas = [ana, bia, caio]

    def nomes_de(**filtros):
        consulta = q.Consulta(grupo=a.INDIVIDUAL, **filtros)
        return [x["inscricao"]["nome"] for x in q.filtrar(linhas, consulta)]

    assert nomes_de(falta="historico") == ["Ana", "Caio"]
    assert nomes_de(entrega=q.TUDO) == ["Bia"]
    assert nomes_de(entrega=q.PARTE) == ["Ana", "Caio"]
    assert nomes_de(requerimento=q.ENVIADO) == ["Bia"]
    assert nomes_de(requerimento=q.NAO_ENVIADO) == ["Ana", "Caio"]
    assert nomes_de(requerimento=q.COMECADO, q="cai") == ["Caio"]
    assert nomes_de(falta="diploma") == []
    assert nomes_de(q=ana["inscricao"]["protocolo"].lower()) == ["Ana"]


def test_o_filtro_de_pendencia_acha_quem_tambem_tem_documento_a_conferir():
    """R-002: a pendência convive com qualquer passo, e por isso é filtro."""
    linha = f.linha(f.EM_CURSO, f.item("diploma", f.PENDENTE), f.item("historico", f.RECEBIDO))

    assert a.classificar(linha).passo == a.CONFERIR
    assert q.filtrar([linha], q.Consulta(grupo=a.EM_CURSO, pendente=q.QUALQUER)) == [linha]
    assert q.filtrar([linha], q.Consulta(pendente="historico")) == []


def test_o_passo_sem_grupo_vale_para_o_recorte_inteiro():
    """FR-12124."""
    linhas = [completa(), completa(estado=f.EM_CURSO), nada()]

    quadro = q.montar(linhas, q.Consulta(passos=(a.CONFERIR,)))

    assert quadro.filtradas == linhas[:2]
    assert not [g for g in quadro.grupos if g["aberto"]]


def test_o_filtro_por_documento_que_ninguem_tem_sai_com_aviso():
    quadro = q.montar([completa()], q.Consulta(grupo=a.INDIVIDUAL, falta="extinto"))

    assert quadro.consulta.falta == "" and len(quadro.filtradas) == 1
    assert "não vale mais" in quadro.avisos[0]


def test_a_pagina_alem_da_ultima_mostra_a_ultima():
    """FR-12119."""
    linhas = [completa() for _ in range(30)]

    quadro = q.montar(linhas, q.Consulta(grupo=a.INDIVIDUAL, pagina=9))

    assert (quadro.pagina, quadro.paginas, len(quadro.linhas)) == (2, 2, 5)
    assert quadro.total == 30


def test_a_entrega_diz_o_que_falta_pelo_nome():
    entrega = q.montar([parcial()], q.Consulta()).linhas[0]["entrega"]

    assert (entrega["enviados"], entrega["devidos"]) == (1, 3)
    assert entrega["faltam"] == ["Historico", "Requerimento de Matrícula (só começado)"]
    assert entrega["a_conferir"] == 1


# --- As vizinhas (FR-12132, FR-12133) -------------------------------------------------------------


def test_as_vizinhas_sao_as_da_relacao():
    linhas = [completa(nome="A"), nada(nome="B"), completa(nome="C"), completa(nome="D")]
    consulta = q.Consulta(grupo=a.INDIVIDUAL)

    v = q.vizinhas(linhas, consulta, linhas[2]["convocacao"].id)

    assert v["anterior"] is linhas[0] and v["seguinte"] is linhas[3]
    assert (v["posicao"], v["total"]) == (2, 3)


def test_quem_saiu_da_relacao_segue_adiante_e_nao_do_comeco():
    linhas = [completa(nome="A"), f.linha(nomes.DESFECHADO, desfecho="d"), completa(nome="C")]
    consulta = q.Consulta(grupo=a.INDIVIDUAL)

    v = q.vizinhas(linhas, consulta, linhas[1]["convocacao"].id)

    assert v["seguinte"] is linhas[2] and v["posicao"] is None


def test_a_proxima_fixada_resiste_a_mudanca_de_ordem():
    """R-004: a pessoa decidida foi para o fim; a próxima é a que a página mostrava."""
    decidida = f.linha(nomes.DESFECHADO, desfecho="d")
    proxima, outra = completa(nome="P"), completa(nome="O")
    linhas = [outra, proxima, decidida]
    consulta = q.Consulta(grupo=a.INDIVIDUAL, ordem=q.POR_DOCUMENTOS)
    aqui = decidida["convocacao"].id

    assert q.vizinhas(linhas, consulta, aqui)["seguinte"] is None
    fixada = q.vizinhas(linhas, consulta, aqui, proxima_id=proxima["convocacao"].id)
    assert fixada["seguinte"] is proxima


def test_pessoa_fora_das_linhas_nao_tem_vizinha():
    assert q.vizinhas([completa()], q.Consulta(), "outra")["seguinte"] is None


def _encerrada(*itens, requerimento=None, **como):
    """Renunciou, ou tem desfecho: sem resposta a derivar, e com os documentos na linha."""
    linha = f.linha(f.VENCIDA, *itens, **como)
    linha["documentos"] = f.linha(f.VENCIDA, *itens)["resposta"].documentos
    linha["requerimento"] = requerimento
    return linha


def test_quem_renunciou_mostra_o_que_enviou_e_nao_conta_como_devedor():
    itens = (f.item("diploma", f.CONFORME), f.item("historico"))
    renunciou = _encerrada(*itens, renuncia="r", requerimento=f.requerimento(r.ENVIADO))
    outra = f.linha(f.VENCIDA, f.item("diploma", f.RECEBIDO), f.item("historico"))

    quadro = q.montar([renunciou, outra], q.Consulta(grupo=a.INDIVIDUAL))

    palavras = [celula["sinal"].palavra for celula in renunciou["celulas"]]
    assert palavras == ["Conforme", "Não enviado", "Enviado"]
    historico = next(coluna for coluna in quadro.colunas if coluna.chave == "historico")
    assert historico.sem_enviar == 1
    assert q.filtrar([renunciou, outra], q.Consulta(falta="historico")) == [outra]


def test_a_decidida_continua_listando_o_requerimento_pedido():
    decidida = _encerrada(
        f.item("diploma", f.CONFORME), desfecho="d", requerimento=f.requerimento(r.ENVIADO)
    )

    nomes_dos_itens = [item["nome"] for item in q.itens_da_pessoa(decidida)]

    assert nomes_dos_itens == ["Diploma", "Requerimento de Matrícula (formulário do GPS)"]


@pytest.mark.parametrize(
    ("linha", "caso"),
    [
        (f.linha(f.VENCIDA), "nada exigido pelo sistema"),
        (f.linha(f.VENCIDA, f.item("x"), lista_completa=False), "lista de documentos incompleta"),
        (
            f.linha(f.VENCIDA, f.item("x", condicional=True)),
            "exigência sob condição, por verificar",
        ),
        (
            f.linha(f.VENCIDA, f.item("x", f.CONFORME), f.item("y")),
            "entrega incompleta",
        ),
        (
            f.linha(f.VENCIDA, f.item("x"), orientacao=o.OUTRO_CANAL),
            "atendimento por outro meio, por verificar",
        ),
    ],
)
def test_decidir_diz_sempre_por_que(linha, caso):
    q.classificar([linha])
    acao = q.acao(linha, pode_emitir=True, confere=True, da_pessoa="p", dos_documentos="d")
    assert (acao["rotulo"], acao["caso"]) == ("Decidir", caso)


@pytest.mark.parametrize("estado", [f.EM_CURSO, f.VENCIDA])
def test_nada_a_fazer_leva_ao_registro_do_resultado(estado):
    """214, FR-11882: ninguém espera nada da pessoa, antes ou depois do prazo."""
    linha = f.linha(estado, orientacao=o.NADA_A_FAZER)
    q.montar([linha], q.Consulta())

    acao = q.acao(linha, pode_emitir=True, confere=True, da_pessoa="p", dos_documentos="d")

    assert (acao["rotulo"], acao["caso"]) == (
        "Registrar desfecho",
        "nada a fazer, pela convocação",
    )
    assert linha["passo_do_quadro"] == "Registrar o resultado"


def test_as_prontas_tem_grupo_proprio_sem_matriz_nem_filtro():
    """251, FR-15530, UX-4401: com o prazo correndo ou não, e antes de todos os outros."""
    linhas = [
        completa(estado=f.EM_CURSO),
        *(f.linha(estado, f.item("diploma", f.CONFORME)) for estado in (f.EM_CURSO, f.VENCIDA)),
    ]

    quadro = q.montar(linhas, q.Consulta())

    assert quadro.consulta.grupo == a.PRONTAS == a.GRUPOS[0]
    assert quadro.modo == q.CONFIRMAR and not quadro.filtravel
    assert len(quadro.linhas) == 2


def test_a_pronta_fora_do_lote_diz_por_que_se_decide_uma_a_uma():
    """251, FR-15503."""
    linha = f.linha(f.EM_CURSO, f.item("diploma", f.CONFORME))
    linha["impedimentoDoRecorte"] = a.OUTRA_LISTA
    q.classificar([linha])

    acao = q.acao(linha, pode_emitir=True, confere=True, da_pessoa="/p", dos_documentos="/d")

    assert linha["atendimento"].grupo == a.INDIVIDUAL
    assert acao["rotulo"] == "Registrar desfecho"
    assert acao["caso"] == "tem aceite por outra lista do curso"


def test_o_requerimento_anexado_e_o_formulario_nao_se_confundem():
    """251, FR-15532: no Edital que pede os dois, eram duas colunas com o mesmo nome, e o formulário
    dizia "ainda não foi conferido"."""
    linha = f.linha(
        f.EM_CURSO,
        f.item("req", f.RECEBIDO, nome="Requerimento de Matrícula"),
        pedido=f.requerimento(r.ENVIADO),
    )

    quadro = q.montar([linha], q.Consulta(grupo=a.EM_CURSO))

    assert [c.nome for c in quadro.colunas] == [
        "Requerimento de Matrícula (arquivo anexado)",
        "Requerimento de Matrícula (formulário do GPS)",
    ]
    assert [c["sinal"].codigo for c in quadro.linhas[0]["celulas"]] == [q.ENVIADO, q.FORMULARIO]
    assert "não passa por conferência" in q.SINAIS[q.FORMULARIO].explicacao

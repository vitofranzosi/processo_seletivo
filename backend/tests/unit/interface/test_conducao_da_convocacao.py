"""O passo da chamada, a situação do aviso da pendência e o índice do recorte, sem banco (143).

As leituras são de estados que já existem (o prazo da `019`, os documentos da `115`, o aviso da
`066`); o que se prova aqui é a precedência do passo, que nenhuma frase trata pendência como
comunicação, e que o índice não escolhe providência.
"""

from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.avisos.application import pendencias
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.domain import vocabulario_do_canal as canal
from processo_seletivo.interface import conducao_da_convocacao as c

AGORA = datetime(2026, 11, 10, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


def documentos(estado, *, houve_apresentacao=True, **contagens):
    base = {
        "recebidos": 0,
        "complementados": 0,
        "pendentes": 0,
        "conformes": 0,
        "nao_se_aplica": 0,
        "a_apresentar": 0,
        "obrigatorios": 0,
        "total": 2,
    }
    return SimpleNamespace(
        estado=estado,
        contagens={**base, **contagens},
        # O item pendente, que é o que o filtro de pendência do quadro procura (216, R-002).
        pedidos=[
            SimpleNamespace(
                estado=nomes.ITEM_PENDENTE,
                item=SimpleNamespace(chave="doc", situacao="OBRIGATORIO"),
            )
        ]
        if contagens.get("pendentes")
        else [],
        houve_apresentacao=houve_apresentacao,
        recebe_arquivo=True,
        recebimento=None,
    )


def resposta(situacao=respostas.SEM_RESPOSTA, **fatos):
    """A situação da `211` como o passo e o índice a leem, sem montar os documentos."""
    base = {
        "situacao": situacao,
        "entra_no_lote": situacao == respostas.SEM_RESPOSTA,
        "pronta": False,
        "entrega_incompleta": False,
        "documentacao_desconforme": False,
        "condicao_a_verificar": False,
        "requerimento": respostas.SEM_REQUERIMENTO,
        "documentos": SimpleNamespace(pedidos=[1], recebimento=None),
    }
    return SimpleNamespace(**{**base, **fatos})


def desfecho(especie="ACEITE", rotulo="Aceite"):
    return SimpleNamespace(especie=especie, get_especie_display=lambda: rotulo, renuncia_id=None)


# --- O passo (FR-5011, D-007) ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("estado", "docs", "codigo", "acao"),
    [
        (nomes.CONVOCADO_PRAZO_NAO_INICIADO, None, c.SEM_COMUNICACAO, c.EMITIR),
        (
            nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=1),
            # Vencida com documento por conferir pede a conferência (211, FR-11555).
            c.A_CONFERIR,
            c.CONFERIR,
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=2),
            c.A_CONFERIR,
            c.CONFERIR,
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=1, complementados=1),
            c.REENVIADO,
            c.CONFERIR,
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA, pendentes=1),
            c.PENDENCIA,
            "",
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA),
            c.REFAZER_CONFERENCIA,
            c.CONFERIR,
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_AGUARDANDO, a_apresentar=2),
            c.AGUARDANDO_DOCUMENTOS,
            "",
        ),
        (
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_PRONTA, conformes=2),
            c.PRONTA,
            c.DESFECHO,
        ),
        (nomes.CONVOCADO_PRAZO_EM_CURSO, None, c.AGUARDANDO_RESPOSTA, ""),
    ],
)
def test_a_precedencia_do_passo(estado, docs, codigo, acao):
    """FR-5011, FR-11555 da `211`: desfecho → comunicação → conferência → vencimento → prazo."""
    passo = c.passo_da_chamada(
        estado=estado,
        desfecho=None,
        documentos=docs,
        vencimento=AGORA + timedelta(days=3),
        resposta=resposta(pronta=codigo == c.PRONTA),
    )

    assert (passo.codigo, passo.acao) == (codigo, acao)


@pytest.mark.parametrize(
    ("quantos", "frase"),
    [
        (1, "Conferir de novo: 1 documento reenviado — aguardando nova conferência."),
        (2, "Conferir de novo: 2 documentos reenviados — aguardando nova conferência."),
    ],
)
def test_o_passo_do_reenvio_nomeia_o_estado_como_a_pagina_de_documentos(quantos, frase):
    """154, FR-6212, R-009: o nome do item; o código e a ação não mudam."""
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_PRAZO_EM_CURSO,
        desfecho=None,
        documentos=documentos(nomes.DOCUMENTOS_PARA_CONFERIR, complementados=quantos),
        vencimento=AGORA + timedelta(days=3),
    )

    assert (passo.codigo, passo.acao, passo.frase) == (c.REENVIADO, c.CONFERIR, frase)


VENCEU = AGORA - timedelta(days=1)
QUANDO = c._quando(VENCEU)


@pytest.mark.parametrize(
    ("lida", "frase"),
    [
        (
            resposta(),
            f"O prazo venceu em {QUANDO} sem nenhum envio pelo sistema. O desfecho que descreve "
            "isso é o não atendimento à convocação.",
        ),
        (
            resposta(respostas.ENVIOU, entrega_incompleta=True),
            f"Decidir: o prazo venceu em {QUANDO} com a entrega incompleta.",
        ),
        (
            resposta(respostas.ENVIOU, documentacao_desconforme=True),
            f"Decidir: o prazo venceu em {QUANDO} com a documentação desconforme.",
        ),
        (
            resposta(respostas.ENVIOU, entrega_incompleta=True, documentacao_desconforme=True),
            f"Decidir: o prazo venceu em {QUANDO} com a entrega incompleta e a documentação "
            "desconforme.",
        ),
        (
            resposta(respostas.SEM_EXIGENCIA),
            f"Decidir: o prazo venceu em {QUANDO}, e o Edital nada exigiu desta pessoa pelo "
            "sistema.",
        ),
    ],
)
def test_vencida_diz_o_que_a_pessoa_fez(lida, frase):
    """211, FR-11525, FR-11555 (RT-41): só quem nada enviou é apontado ao não atendimento."""
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
        desfecho=None,
        documentos=documentos(nomes.DOCUMENTOS_AGUARDANDO, a_apresentar=2),
        vencimento=VENCEU,
        resposta=lida,
    )

    assert (passo.codigo, passo.tom, passo.acao) == (c.VENCIDA, "alerta", c.DESFECHO)
    assert passo.frase == frase


def test_vencida_com_documento_a_conferir_manda_conferir():
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
        desfecho=None,
        documentos=documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=5),
        vencimento=VENCEU,
        resposta=resposta(respostas.ENVIOU),
    )

    assert (passo.codigo, passo.tom, passo.acao) == (c.A_CONFERIR, "alerta", c.CONFERIR)
    assert passo.frase == (
        f"Conferir 5 documentos recebidos. O prazo venceu em {QUANDO}, e o desfecho depende da "
        "conferência."
    )


def test_a_condicao_que_so_a_comissao_verifica_nao_abre_o_desfecho():
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
        desfecho=None,
        documentos=documentos(nomes.DOCUMENTOS_AGUARDANDO, a_apresentar=1),
        vencimento=VENCEU,
        resposta=resposta(respostas.NA_COMISSAO, condicao_a_verificar=True),
    )

    assert (passo.codigo, passo.acao) == (c.VENCIDA, c.CONFERIR)


@pytest.mark.parametrize("vencida", [False, True])
def test_documentos_conformes_sem_o_requerimento_nao_e_pronta(vencida):
    """211, FR-11537: o cartão dizia "pronta", e o aceite ali fechava o envio do requerimento."""
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_VENCIMENTO_DECORRIDO if vencida else nomes.CONVOCADO_PRAZO_EM_CURSO,
        desfecho=None,
        documentos=documentos(nomes.DOCUMENTOS_PRONTA, conformes=2),
        vencimento=VENCEU,
        resposta=resposta(
            respostas.ENVIOU,
            entrega_incompleta=True,
            requerimento=respostas.Requerimento(
                exigido=True, pedido_na_chamada=True, situacao=respostas.COMECADO
            ),
        ),
    )

    if vencida:
        assert passo.frase == f"Decidir: o prazo venceu em {QUANDO} com a entrega incompleta."
    else:
        assert passo.codigo == c.AGUARDANDO_REQUERIMENTO
        assert passo.frase == (
            "Aguardando o candidato enviar o Requerimento de Matrícula, já começado."
        )


def test_com_desfecho_o_passo_e_a_situacao_e_nao_ha_acao():
    passo = c.passo_da_chamada(
        estado=nomes.DESFECHADO,
        desfecho=desfecho(),
        documentos=documentos(nomes.DOCUMENTOS_DECIDIDA),
    )

    assert (passo.codigo, passo.tom, passo.acao) == (c.DESFECHADA, "feito", "")
    assert passo.frase == "Desfecho registrado: Aceite."


def test_por_publicacao_o_passo_diz_registrar_a_publicacao():
    """FR-4000 da `125`: a palavra do canal, e não "emitir a comunicação"."""
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_PRAZO_NAO_INICIADO,
        desfecho=None,
        documentos=None,
        canal=canal.PUBLICACAO,
    )

    assert passo.frase.startswith("Registrar a publicação:")
    assert "comunicação" not in passo.frase.split(":")[0]


def test_sem_vencimento_o_passo_diz_que_o_edital_nao_publica_prazo():
    passo = c.passo_da_chamada(
        estado=nomes.CONVOCADO_PRAZO_EM_CURSO, desfecho=None, documentos=None, vencimento=None
    )

    assert "não publica prazo" in passo.frase


# --- O aviso da pendência (FR-5015 a FR-5018) ---------------------------------------------------


def _lido(estado, *, conferido_em=None, apresentado_em=None):
    return SimpleNamespace(
        estado=estado,
        conferencia=SimpleNamespace(conferido_em=conferido_em) if conferido_em else None,
        vigente=SimpleNamespace(apresentado_em=apresentado_em) if apresentado_em else None,
    )


def _com_pendencia(instante=AGORA):
    return SimpleNamespace(pedidos=[_lido(nomes.ITEM_PENDENTE, conferido_em=instante)])


def _aviso(solicitado_em, estado, aceito_em=None):
    return (SimpleNamespace(aviso=SimpleNamespace(solicitado_em=solicitado_em)), estado, aceito_em)


PALAVRAS_DE_COMUNICACAO = ("avisad", "comunicad", "entregue", "recebid", "lid")


def test_sem_aviso_a_pendencia_nao_e_comunicacao():
    """FR-5017, FR-5018: nenhuma palavra diz que o candidato soube por e-mail."""
    situacao = c.situacao_do_aviso(_com_pendencia(), motivo="")
    texto = (situacao.frase_da_pendencia + " " + situacao.frase_do_aviso).lower()

    assert "Nenhum aviso desde esta pendência" in situacao.frase_do_aviso
    assert "O aviso pode ser pedido agora" in situacao.frase_do_aviso
    assert situacao.oferece_o_aviso
    for palavra in PALAVRAS_DE_COMUNICACAO:
        assert palavra not in texto, palavra


def test_o_motivo_da_previa_diz_por_que_o_aviso_nao_alcanca():
    situacao = c.situacao_do_aviso(_com_pendencia(), motivo="já avisada hoje")

    assert "O aviso não a alcança agora: já avisada hoje." in situacao.frase_do_aviso
    assert not situacao.oferece_o_aviso


def test_quem_nao_confere_nao_le_sobre_o_gesto():
    """Sem a prévia (`motivo=None`), a tela não sabe se o gesto alcança: não diz nada sobre ele."""
    situacao = c.situacao_do_aviso(_com_pendencia(), motivo=None)

    assert "pode ser pedido" not in situacao.frase_do_aviso
    assert "não a alcança" not in situacao.frase_do_aviso
    assert not situacao.oferece_o_aviso


def test_envio_desabilitado_e_dito():
    situacao = c.situacao_do_aviso(_com_pendencia(), motivo="", habilitado=False)

    assert "desabilitado" in situacao.frase_do_aviso
    assert not situacao.oferece_o_aviso  # a seção não tem botão: o link seria um beco (#453)


@pytest.mark.parametrize(
    ("estado", "esperado"),
    [
        # Os três grupos da FR-6543 da `157` (UX-649), com as palavras da `066`.
        (avisos.PENDENTE, "Aviso solicitado em 10/11/2026 12:01; aguardando envio."),
        (avisos.EM_ENVIO, "Aviso solicitado em 10/11/2026 12:01; aguardando envio."),
        (avisos.ESTADO_FALHA_TEMPORARIA, "Aviso solicitado em 10/11/2026 12:01; aguardando envio."),
        (
            avisos.ESTADO_ACEITA,
            "Aviso enviado em 10/11/2026 12:05: aceito pelo servidor de correio.",
        ),
        (avisos.ESTADO_FALHA_DEFINITIVA, "Aviso não enviado: falha."),
        (avisos.ESTADO_INDETERMINADA, "Aviso não enviado: resultado indeterminado."),
        (avisos.SEM_ENDERECO, "Aviso não enviado: sem endereço."),
        (avisos.INTERROMPIDO_ANTES_DO_ENVIO, "Aviso não enviado: interrompido antes do envio."),
    ],
)
def test_o_aviso_depois_da_pendencia_diz_a_situacao_do_envio(estado, esperado):
    """FR-5016 da `143` e FR-6543 da `157`: aceita pelo servidor de correio, nunca entregue."""
    situacao = c.situacao_do_aviso(
        _com_pendencia(),
        aviso=_aviso(AGORA + timedelta(minutes=1), estado, AGORA + timedelta(minutes=5)),
        motivo="já avisada hoje",
    )

    assert situacao.frase_do_aviso == esperado
    assert "entregue" not in situacao.frase_do_aviso
    assert "lido" not in situacao.frase_do_aviso
    assert not situacao.oferece_o_aviso


def test_aviso_anterior_a_pendencia_nao_a_cobre():
    """Caso-limite: o aviso de ontem não fala da pendência de hoje."""
    situacao = c.situacao_do_aviso(
        _com_pendencia(AGORA),
        aviso=_aviso(AGORA - timedelta(days=1), avisos.ESTADO_ACEITA, AGORA - timedelta(days=1)),
        motivo="",
    )

    assert situacao.aviso_em is None
    assert "Nenhum aviso desde esta pendência" in situacao.frase_do_aviso


def test_documento_reenviado_pede_nova_conferencia_e_nao_oferece_o_aviso():
    reenviado = SimpleNamespace(pedidos=[_lido(nomes.ITEM_COMPLEMENTADO, apresentado_em=AGORA)])

    situacao = c.situacao_do_aviso(reenviado, motivo=pendencias.COMPLEMENTADA)

    # Quem e quando, sem paráfrase do estado: o passo já o nomeia (154, FR-6212, R-009).
    assert (
        situacao.frase_da_pendencia
        == "O candidato reenviou o documento pendente em 10/11/2026 12:00."
    )
    assert situacao.frase_do_aviso == ""
    assert not situacao.oferece_o_aviso


def test_sem_pendencia_nem_reenvio_nao_ha_situacao():
    assert c.situacao_do_aviso(SimpleNamespace(pedidos=[_lido(nomes.ITEM_CONFORME)])) is None
    assert c.situacao_do_aviso(None) is None


# --- O índice (FR-5001 a FR-5004, D-002) --------------------------------------------------------


def _linha(
    estado,
    docs=None,
    *,
    vencimento=None,
    n=1,
    desfecho_=None,
    apto=False,
    aviso=None,
    lida=None,
):
    """Uma linha já anotada (`anotar`): o índice lê a pendência e o aviso do cartão."""
    if desfecho_ is None:
        lida = lida or resposta()
        lida.documentos = docs or documentos(nomes.DOCUMENTOS_SEM_EXIGENCIA)
    return {
        "convocacao": SimpleNamespace(id=f"c{n}", vencimento=vencimento),
        "estado": estado,
        "desfecho": desfecho_,
        "documentos": docs,
        "apto": apto,
        "aviso": aviso,
        "resposta": lida if desfecho_ is None else None,
    }


def _aviso_alcancavel(habilitado=True):
    return c.SituacaoDoAviso(pendencia_em=AGORA, alcancavel=True, habilitado=habilitado)


def _leitura(linhas, **extra):
    por_estado = {
        estado: sum(1 for linha in linhas if linha["estado"] == estado)
        for estado in (
            nomes.CONVOCADO_PRAZO_NAO_INICIADO,
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
            nomes.DESFECHADO,
        )
    }
    return {
        "linhas": linhas,
        "porEstado": por_estado,
        "convocadas": len(linhas),
        "canal": canal.MENSAGEM,
        "vagasSemPessoa": (extra.get("ocupacao") or {}).get("faltando") or 0,
        **extra,
    }


def _indice(leitura, **opcoes):
    padrao = {
        "titulares": None,
        "pode_convocar": True,
        "pode_emitir": True,
        "confere": True,
        "sem_inscrito": False,
        "marco_intermediario": None,
        "secao_dos_pendentes": False,
        "destino": lambda consulta, pessoas: [x["convocacao"].id for x in pessoas],
    }
    return {p.chave: p for p in c.indice(leitura=leitura, **{**padrao, **opcoes})}


def test_o_indice_leva_as_pessoas_que_conta():
    linhas = [
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_AGUARDANDO, a_apresentar=2),
            vencimento=AGORA + timedelta(days=9),
            n=1,
        ),
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA, pendentes=1),
            vencimento=AGORA + timedelta(days=3),
            n=2,
            aviso=_aviso_alcancavel(),
        ),
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=2),
            n=3,
        ),
    ]
    perguntas = _indice(_leitura(linhas), titulares={"pessoas": []})

    assert perguntas["a_conferir"].url == ["c3"]
    assert perguntas["a_conferir"].trabalho
    assert perguntas["pendencia"].url == ["c2"]
    assert all(len(p.url) == p.quantas for p in perguntas.values() if p.url)
    assert perguntas["pendencia"].detalhe == "1 pode ser avisada agora"
    assert perguntas["pendencia"].detalhe_ancora == "avisar-pendencias"
    assert perguntas["pendencia"].trabalho  # o aviso é de quem confere
    assert perguntas["aguardando"].quantas == 3
    assert "13/11/2026" in perguntas["aguardando"].detalhe  # o primeiro vencimento
    assert perguntas["a_convocar"].quantas == 0 and perguntas["a_convocar"].ancora == ""
    assert not c.sem_providencia(list(perguntas.values()))


def test_a_ordem_do_indice_e_fixa():
    """D-002: as perguntas não mudam de lugar conforme o que há a fazer."""
    vazio = [p.chave for p in c.indice(leitura=_leitura([]), **_opcoes())]
    cheio = [
        p.chave
        for p in c.indice(
            leitura=_leitura(
                [
                    _linha(nomes.CONVOCADO_PRAZO_NAO_INICIADO, n=1),
                    _linha(nomes.CONVOCADO_VENCIMENTO_DECORRIDO, n=2),
                ]
            ),
            **_opcoes(),
        )
    ]

    assert [chave for chave in cheio if chave in vazio] == vazio
    assert cheio.index("sem_comunicacao") < cheio.index("convocadas")
    assert cheio.index("vencidas") < cheio.index("a_conferir")


def _opcoes(**extra):
    return {
        "titulares": {"pessoas": []},
        "pode_convocar": True,
        "pode_emitir": True,
        "confere": True,
        "sem_inscrito": False,
        "marco_intermediario": None,
        "secao_dos_pendentes": True,
        **extra,
    }


def test_quem_so_consulta_nao_tem_trabalho_marcado_nem_titulares():
    linhas = [_linha(nomes.CONVOCADO_PRAZO_NAO_INICIADO, n=1)]
    perguntas = {
        p.chave: p
        for p in c.indice(
            leitura=_leitura(linhas),
            **_opcoes(pode_convocar=False, pode_emitir=False, confere=False),
        )
    }

    assert perguntas["a_convocar"].ancora == ""
    assert not any(p.trabalho for p in perguntas.values())


def test_sem_providencia_quando_ninguem_tem_ato():
    linhas = [
        _linha(nomes.DESFECHADO, desfecho_=desfecho(), apto=True, n=1),
        _linha(nomes.CONVOCADO_PRAZO_EM_CURSO, n=2),
    ]
    perguntas = c.indice(leitura=_leitura(linhas), **_opcoes())

    assert c.sem_providencia(perguntas)
    com_desfecho = next(p for p in perguntas if p.chave == "com_desfecho")
    assert com_desfecho.detalhe == "1 apta para formalização"


def test_lista_que_ninguem_declarou_nao_tem_perguntas():
    assert c.indice(leitura=_leitura([]), **_opcoes(sem_inscrito=True)) == []


# --- As regressões da revisão do #453 ---------------------------------------------------------


def test_com_envio_desabilitado_o_aviso_nao_e_oferecido_nem_contado():
    """Achado 1: com `AVISOS_AOS_CANDIDATOS` desligado, nem o cartão nem o índice oferecem o
    gesto — a seção diz que está desabilitado e não tem botão."""
    situacao = c.situacao_do_aviso(_com_pendencia(), motivo="", habilitado=False)
    linhas = [
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA, pendentes=1),
            aviso=_aviso_alcancavel(habilitado=False),
        )
    ]
    perguntas = c.indice(leitura=_leitura(linhas), **_opcoes())
    pendencia = next(p for p in perguntas if p.chave == "pendencia")

    assert not situacao.oferece_o_aviso
    assert "desabilitado" in situacao.frase_do_aviso
    assert (pendencia.quantas, pendencia.detalhe, pendencia.detalhe_ancora) == (1, "", "")
    assert not pendencia.trabalho and not pendencia.ato
    assert c.sem_providencia(perguntas)


def test_titulares_com_o_gesto_impedido_nao_sao_trabalho_e_o_indice_diz_o_impedimento():
    """Achado 2: a prévia lista as pessoas mesmo com a apuração obsoleta; o índice não as conta
    como trabalho, não aponta para o gesto, e diz por quê."""
    titulares = {
        "pessoas": [{"id": 1}, {"id": 2}, {"id": 3}],
        "impedimento": {"codigo": "apuracao_obsoleta", "detalhe": "A apuração está obsoleta."},
    }
    perguntas = c.indice(leitura=_leitura([]), **_opcoes(titulares=titulares))
    a_convocar = next(p for p in perguntas if p.chave == "a_convocar")

    assert (a_convocar.quantas, a_convocar.ancora) == (0, "")
    assert not a_convocar.trabalho and not a_convocar.ato
    assert a_convocar.detalhe == "o gesto está impedido: A apuração está obsoleta."


def test_quem_nao_convoca_le_que_ha_titulares_por_outro_papel():
    """Achado 3 (a): a auditoria e quem só confere não leem "nenhum ato" com titulares esperando."""
    perguntas = c.indice(
        leitura=_leitura([]),
        **_opcoes(
            titulares={"pessoas": [{"id": 1}, {"id": 2}, {"id": 3}]},
            pode_convocar=False,
            pode_emitir=False,
            confere=False,
        ),
    )
    a_convocar = next(p for p in perguntas if p.chave == "a_convocar")

    assert a_convocar.quantas == 3
    assert a_convocar.texto == "titulares a convocar, por quem conduz a convocação"
    assert a_convocar.ancora == "" and not a_convocar.trabalho
    assert not c.sem_providencia(perguntas)


def test_o_aviso_alcancavel_e_ato_a_praticar():
    """Achado 3 (b): a única chamada tem pendência que o gesto alcança: há ato, e a frase de que
    não há nenhum não aparece ao lado de "1 pode ser avisada agora"."""
    linhas = [
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA, pendentes=1),
            aviso=_aviso_alcancavel(),
        )
    ]
    perguntas = c.indice(leitura=_leitura(linhas), **_opcoes())

    assert not c.sem_providencia(perguntas)


def test_pendencia_e_aviso_contam_o_mesmo_conjunto():
    """Achado 6: um documento pendente e outro recém-recebido — a chamada está "a conferir" pelo
    estado documental, e é também "com pendência", que é o que o gesto do aviso alcança."""
    linhas = [
        _linha(
            nomes.CONVOCADO_PRAZO_EM_CURSO,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=1, pendentes=1),
            aviso=_aviso_alcancavel(),
        )
    ]
    perguntas = {p.chave: p for p in c.indice(leitura=_leitura(linhas), **_opcoes())}

    assert perguntas["pendencia"].quantas == 1
    assert perguntas["pendencia"].detalhe == "1 pode ser avisada agora"
    assert perguntas["a_conferir"].quantas == 1


# --- A vaga reaberta (achado 03 do estudo de 11/11/2026) -----------------------------------------
#
# Depois de uma desistência, a apuração seguinte dá a vaga como faltando e o Centro do Edital manda
# chamar a próxima da fila; o índice não tinha a pergunta, e dizia "Nenhum ato a praticar".

ESTELA = {"id": "i5", "protocolo": "INS-2026-TE59VKDM", "nome": "Estela Treinamento C09-05"}


def _desfechada(n, especie=nomes.VAGA_INICIAL):
    linha = _linha(nomes.DESFECHADO, desfecho_=desfecho("DESISTENCIA_EXPRESSA"), n=n)
    linha["convocacao"] = SimpleNamespace(id=f"c{n}", vencimento=None, especie=especie)
    return linha


def test_a_vaga_reaberta_com_alguem_na_fila_e_ato_e_leva_a_fila():
    leitura = _leitura([_desfechada(1)], ocupacao={"faltando": 1}, fila=[ESTELA])
    perguntas = c.indice(leitura=leitura, **_opcoes())
    vaga = next(p for p in perguntas if p.chave == "vaga_sem_chamada")

    assert vaga.quantas == 1
    assert vaga.texto == "vaga a ocupar sem chamada em aberto"
    assert vaga.ancora == "fila" and vaga.trabalho and vaga.ato
    assert "INS-2026-TE59VKDM — Estela Treinamento C09-05" in vaga.detalhe
    assert not c.sem_providencia(perguntas)


def test_a_chamada_para_a_vaga_que_vagou_em_aberto_cobre_a_vaga():
    aberta = _linha(nomes.CONVOCADO_PRAZO_EM_CURSO, n=2)
    aberta["convocacao"] = SimpleNamespace(id="c2", vencimento=None, especie=nomes.SUPLENCIA)
    leitura = _leitura([_desfechada(1), aberta], ocupacao={"faltando": 1}, fila=[ESTELA])

    chaves = [p.chave for p in c.indice(leitura=leitura, **_opcoes())]

    assert "vaga_sem_chamada" not in chaves


def test_o_titular_que_a_faixa_trouxe_depois_da_apuracao_cobre_a_vaga():
    """A apuração ainda diz 1 a ocupar, e a pessoa já está lá: chamar outra a dobraria (FR-4547)."""
    aberta = _linha(nomes.CONVOCADO_PRAZO_EM_CURSO, n=2)
    aberta["convocacao"] = SimpleNamespace(id="c2", vencimento=None, especie=nomes.VAGA_INICIAL)
    leitura = _leitura([aberta], ocupacao={"faltando": 1}, fila=[ESTELA], vagasSemPessoa=0)

    chaves = [p.chave for p in c.indice(leitura=leitura, **_opcoes())]

    assert "vaga_sem_chamada" not in chaves


def test_a_vaga_reaberta_sem_ninguem_na_fila_e_contada_e_nao_e_ato():
    leitura = _leitura([_desfechada(1)], ocupacao={"faltando": 1}, fila=[])
    perguntas = c.indice(leitura=leitura, **_opcoes())
    vaga = next(p for p in perguntas if p.chave == "vaga_sem_chamada")

    assert not vaga.ato and vaga.detalhe == "não há mais quem chamar na fila"


def test_quem_nao_convoca_le_a_vaga_reaberta_como_trabalho_de_outro_papel():
    leitura = _leitura([_desfechada(1)], ocupacao={"faltando": 1}, fila=[ESTELA])
    perguntas = c.indice(leitura=leitura, **_opcoes(pode_convocar=False, pode_emitir=False))
    vaga = next(p for p in perguntas if p.chave == "vaga_sem_chamada")

    assert vaga.ato and not vaga.trabalho
    assert vaga.detalhe.endswith(", por quem conduz a convocação")


def test_as_vencidas_se_separam_e_nenhuma_aguarda_o_candidato():
    """211, FR-11556 (RT-42): o envio fechou, e a pendência dela é decisão da comissão."""
    vencida = nomes.CONVOCADO_VENCIMENTO_DECORRIDO
    linhas = [
        _linha(vencida, documentos(nomes.DOCUMENTOS_AGUARDANDO, a_apresentar=2), n=1),
        _linha(
            vencida,
            documentos(nomes.DOCUMENTOS_COM_PENDENCIA, pendentes=1),
            n=2,
            aviso=c.SituacaoDoAviso(pendencia_em=AGORA),
            lida=resposta(respostas.ENVIOU, documentacao_desconforme=True),
        ),
        _linha(
            vencida,
            documentos(nomes.DOCUMENTOS_PARA_CONFERIR, recebidos=2),
            n=3,
            lida=resposta(respostas.ENVIOU),
        ),
    ]
    perguntas = _indice(_leitura(linhas))

    assert (perguntas["vencidas"].quantas, perguntas["vencidas"].url) == (1, ["c1"])
    assert perguntas["vencidas"].texto == "vencida sem nenhum envio"
    a_decidir = perguntas["vencidas_a_decidir"]
    assert (a_decidir.quantas, a_decidir.url) == (2, ["c2", "c3"])
    assert a_decidir.detalhe == "1 tem documento a conferir"
    assert perguntas["pendencia"].quantas == 0
    assert "aguardando_documentos" not in perguntas

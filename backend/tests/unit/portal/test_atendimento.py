"""O atendimento da convocação: a situação, o que fazer e os passos (214, FR-11801 a FR-11811)."""

import re
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from processo_seletivo.convocacao.domain import nomes, o_que_fazer
from processo_seletivo.convocacao.domain.orientacao import (
    NADA_A_FAZER,
    OUTRO_CANAL,
    PRESENCIAL,
    Orientacao,
)
from processo_seletivo.editais.domain import secoes
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.portal import atendimento as a
from processo_seletivo.portal import obrigacoes as o
from processo_seletivo.portal.situacao import DESFECHOS
from processo_seletivo.requerimentos.domain import nomes as req
from tests.unit.portal.test_obrigacoes_da_convocacao import VENCIMENTO, disp, lido, projetar

EM_CURSO = nomes.CONVOCADO_PRAZO_EM_CURSO
NAO_INICIADO = nomes.CONVOCADO_PRAZO_NAO_INICIADO
VENCIDO = nomes.CONVOCADO_VENCIMENTO_DECORRIDO
INSCRICAO = SimpleNamespace(id=uuid.uuid4(), edital_id=uuid.uuid4(), protocolo="INS-0801")
FALTA = nomes.ITEM_A_APRESENTAR
RECEBIDO = nomes.ITEM_RECEBIDO


def secao(chave, titulo, texto):
    return {"key": chave, "title": titulo, "order": 1, "type": "TEXTUAL", "content": texto}


CONTEUDO = {
    "sections": [
        secao("convocacao", "Da Convocação", "A convocação sai no portal."),
        secao("matricula", "Da Matrícula", "Compareça à secretaria."),
        secao("recursos", "Dos Recursos", "Cabe recurso em dois dias."),
    ]
}


CANAL = "selecao@exemplo.test"


def ler(
    itens=None,
    *,
    politica=None,
    estado=EM_CURSO,
    especie=None,
    final="",
    conteudo=None,
    canal=CANAL,
    **kwargs,
):
    """O atendimento, montado como a view o monta."""
    momento = o.ABERTA
    if especie:
        momento = o.DECIDIDA
    elif final:
        momento = o.ENCERRADA_PELO_PROCESSO
    elif estado == VENCIDO:
        momento = o.ENCERRADA_PELO_PRAZO
    aberta = momento == o.ABERTA
    requerimento = ""
    if politica is not None and politica.exigido:
        requerimento = "conferir" if politica.enviado else "preencher" if aberta else ""
    return a.do_candidato(
        inscricao=INSCRICAO,
        obrigacoes=projetar(itens, momento, requerimento=politica, estado=estado)
        if itens
        else None,
        politica=politica,
        requerimento=requerimento,
        estado=estado,
        desfecho=SimpleNamespace(especie=especie) if especie else None,
        vencimento=kwargs.get("vencimento", VENCIMENTO),
        status_do_processo=final,
        conteudo=conteudo,
        rotulo_do_desfecho=DESFECHOS[especie] if especie else "",
        canal=canal,
        orientacao=kwargs.get("orientacao"),
        fuso=ZoneInfo("America/Sao_Paulo"),
    )


PESSOALMENTE = Orientacao(tipo=PRESENCIAL, local="Secretaria", horario="9h às 12h")
NADA = Orientacao(tipo=NADA_A_FAZER)
ENVIADO = disp(status=req.ENVIADO)
#: Cada célula da matriz desta entrega: os argumentos, a situação e o estado de "Sua parte".
MATRIZ = {
    "documentos a enviar": (dict(itens=[lido(FALTA)]), a.TAREFA_NO_GPS, a.AGORA),
    "documento a corrigir": (
        dict(itens=[lido(nomes.ITEM_PENDENTE), lido(RECEBIDO)]),
        a.TAREFA_NO_GPS,
        a.AGORA,
    ),
    "documentos enviados, falta o Requerimento": (
        dict(itens=[lido(RECEBIDO)], politica=disp()),
        a.TAREFA_NO_GPS,
        a.AGORA,
    ),
    "só o Requerimento": (dict(politica=disp()), a.TAREFA_NO_GPS, a.AGORA),
    "nada pedido": ({}, a.SO_NO_EDITAL, a.AGORA),
    "Requerimento da inscrição, enviado": (
        dict(politica=disp(req.NA_INSCRICAO, status=req.ENVIADO)),
        a.SO_NO_EDITAL,
        a.AGORA,
    ),
    "orientada": (dict(orientacao=PESSOALMENTE), a.ORIENTADA, a.AGORA),
    "documentos e orientação": (
        dict(itens=[lido(FALTA)], orientacao=PESSOALMENTE),
        a.TAREFA_NO_GPS,
        a.AGORA,
    ),
    "documentos enviados, com orientação": (
        dict(itens=[lido(RECEBIDO)], orientacao=PESSOALMENTE),
        a.ORIENTADA,
        a.AGORA,
    ),
    "vencida, com orientação": (
        dict(estado=VENCIDO, orientacao=PESSOALMENTE),
        a.VENCIDA,
        a.SEM_REGISTRO,
    ),
    "vencida, tudo enviado e orientação": (
        dict(itens=[lido(RECEBIDO)], estado=VENCIDO, orientacao=PESSOALMENTE),
        a.VENCIDA,
        a.PRAZO_ENCERRADO,
    ),
    "resultado, com orientação": (
        dict(especie=nomes.ACEITE, orientacao=PESSOALMENTE),
        a.RESULTADO,
        a.NADA_PENDENTE,
    ),
    "nada a fazer": (dict(orientacao=NADA), a.NADA_A_FAZER, a.NADA_PEDIDO),
    "nada a fazer, e o prazo passou": (
        dict(estado=VENCIDO, orientacao=NADA),
        a.NADA_A_FAZER,
        a.NADA_PEDIDO,
    ),
    "nada a fazer, com resultado": (
        dict(especie=nomes.ACEITE, orientacao=NADA),
        a.RESULTADO,
        a.NADA_PEDIDO,
    ),
    "tudo enviado": (dict(itens=[lido(RECEBIDO)]), a.PARTE_FEITA, a.FEITO),
    "tudo conferido": (dict(itens=[lido(nomes.ITEM_CONFORME)]), a.PARTE_FEITA, a.FEITO),
    "Requerimento enviado": (dict(politica=ENVIADO), a.PARTE_FEITA, a.FEITO),
    "só opcional": (
        dict(itens=[lido(FALTA, obrigatorio=False)]),
        a.PARTE_FEITA,
        a.NADA_OBRIGATORIO,
    ),
    "vencida, faltou": (
        dict(itens=[lido(FALTA)], estado=VENCIDO),
        a.VENCIDA,
        a.PRAZO_ENCERRADO,
    ),
    "vencida, tudo enviado": (dict(itens=[lido(RECEBIDO)], estado=VENCIDO), a.VENCIDA, a.FEITO),
    "vencida, nada pedido": (dict(estado=VENCIDO), a.VENCIDA, a.SEM_REGISTRO),
    "Processo encerrado, faltou": (
        dict(itens=[lido(FALTA)], final="ENCERRADO"),
        a.FECHADA,
        a.ENVIO_ENCERRADO,
    ),
    "Processo cancelado, nada pedido": (dict(final="CANCELADO"), a.FECHADA, a.SEM_REGISTRO),
    "Processo encerrado vence o prazo": (
        dict(estado=VENCIDO, final="ENCERRADO"),
        a.FECHADA,
        a.SEM_REGISTRO,
    ),
    "vaga confirmada, nada pedido": (dict(especie=nomes.ACEITE), a.RESULTADO, a.NADA_PENDENTE),
    # O aceite passa por cima do que não chegou pelo portal, e nada mais se cobra (241, FR-14307).
    "vaga confirmada, faltou enviar": (
        dict(itens=[lido(FALTA)], especie=nomes.ACEITE),
        a.RESULTADO,
        a.NADA_PENDENTE,
    ),
    "indeferida, nada pedido": (dict(especie=nomes.INDEFERIMENTO), a.RESULTADO, a.SEM_REGISTRO),
    "indeferida, faltou enviar": (
        dict(itens=[lido(FALTA)], especie=nomes.INDEFERIMENTO),
        a.RESULTADO,
        a.ENVIO_ENCERRADO,
    ),
    "resultado vence o Processo encerrado": (
        dict(especie=nomes.ACEITE, final="ENCERRADO"),
        a.RESULTADO,
        a.NADA_PENDENTE,
    ),
}


@pytest.fixture(params=MATRIZ, ids=list(MATRIZ))
def celula(request):
    argumentos, situacao, sua_parte = MATRIZ[request.param]
    return ler(**argumentos), situacao, sua_parte


def frases(lido_):
    passos = " ".join(f"{p.nome} {p.estado} {p.detalhe}" for p in lido_.passos)
    elos = " ".join(e.rotulo for e in (lido_.acao, *lido_.secundarios) if e)
    return " ".join(
        (lido_.titulo_do_bloco, *lido_.frases, *lido_.depois, lido_.proximo_passo, passos, elos)
    )


def test_a_situacao_e_sua_parte(celula):
    """FR-11801 e FR-11805, pela primeira linha que vale."""
    lido_, situacao, sua_parte = celula
    assert lido_.situacao == situacao
    assert lido_.passos[1].estado.removesuffix(a.COM_VOCE) == sua_parte


def test_quatro_passos_e_no_maximo_um_atual(celula):
    lido_, _, _ = celula
    nomes_dos_passos = [p.nome for p in lido_.passos]
    assert [nomes_dos_passos[0], *nomes_dos_passos[2:]] == [
        "Convocação",
        "Análise pela comissão",
        "Resultado da convocação",
    ]
    assert "Sua parte" not in nomes_dos_passos, "o segundo passo tem o nome da ação (FR-11818)"
    assert sum(p.atual for p in lido_.passos) == (0 if lido_.situacao == a.FECHADA else 1)
    assert all(p.estado for p in lido_.passos), "o estado é palavra (FR-11805)"


def test_sempre_ha_um_caminho_que_nao_e_desistir(celula):
    """FR-11811: ação onde há tarefa no GPS; nas demais, link (FR-11820)."""
    lido_, situacao, _ = celula
    assert (lido_.acao is not None) == (situacao == a.TAREFA_NO_GPS)
    assert lido_.acao or lido_.secundarios or lido_.proximo_passo_no_edital


def test_nenhuma_frase_diz_o_que_o_gps_nao_sabe(celula):
    """FR-11804, FR-11805."""
    lido_, _, _ = celula
    texto = frases(lido_).lower()
    assert not re.search(r"\bgps\b", " ".join((lido_.titulo_do_bloco, texto))), "a sigla (FR-11823)"
    assert not re.search(r"concluíd|aprovad|ocupada|tudo certo|enviou tudo|%", texto)
    assert "siga as instruções" not in texto


def test_o_que_nao_foi_pedido_nao_e_feito_nem_dispensado():
    """FR-11803, FR-11804: a página diz o que sabe, e não que não há nada a fazer."""
    aberta, vencida = ler(canal=""), ler(estado=VENCIDO)
    assert aberta.frases == (o_que_fazer.SEM_PEDIDO, o_que_fazer.FACA_NO_PRAZO)
    assert aberta.acao.rotulo == a.VER_O_EDITAL
    for lido_ in (aberta, vencida):
        assert a.FORA_DO_GPS_NAO_APARECE in frases(lido_)
        assert a.FEITO not in [p.estado for p in lido_.passos[1:]]


def test_vencida_sem_pedido_nao_manda_atender_nem_fala_de_envio():
    """FR-11808."""
    texto = " ".join((*ler(estado=VENCIDO).frases, ler(estado=VENCIDO).contato))
    assert "enviou" not in texto and "atenda" not in texto.lower()
    assert o.NUCLEO_DO_PRAZO in texto and a.SE_ATENDEU_FORA in texto


@pytest.mark.parametrize("final", ["ENCERRADO", "CANCELADO"])
def test_processo_encerrado_nao_promete_conferencia_nem_resultado(final):
    """D-015 da `118`: em estado final, ninguém confere nem registra."""
    lido_ = ler(final=final)
    participio = o.ENCERRADO_OU_CANCELADO[final]
    assert f"foi {participio}" in lido_.frases[0]
    assert lido_.passos[2].estado == f"Processo {participio}"
    assert a.AINDA_VAI_REGISTRAR not in frases(lido_) and a.APARECE_AQUI not in frases(lido_)


def test_a_consequencia_so_com_o_que_fazer_e_prazo_correndo(celula):
    lido_, situacao, _ = celula
    assert lido_.cabe_a_consequencia is (situacao in a.A_FAZER)


@pytest.mark.parametrize(
    "argumentos", [dict(estado=NAO_INICIADO), dict(vencimento=None)], ids=["não iniciado", "sem"]
)
def test_sem_prazo_correndo_a_frase_nao_fala_de_prazo(argumentos):
    """FR-11810, e o caso sem vencimento: a página não aponta um prazo que não mostra."""
    assert not ler(**argumentos).cabe_a_consequencia
    assert ler(canal="", **argumentos).frases == (o_que_fazer.SEM_PEDIDO,)
    assert ler(conteudo=CONTEUDO, **argumentos).frases == (o_que_fazer.SEM_PEDIDO,)
    assert o_que_fazer.ESCREVA_JA not in ler(**argumentos).frases


def test_as_contagens_vao_aos_passos_sem_zeros():
    """FR-3865 da `121`, revista: sem barra, sem percentual, e só o que conta algo."""
    lido_ = ler([lido(FALTA), lido(FALTA), lido(nomes.ITEM_PENDENTE), lido(RECEBIDO)])
    assert lido_.passos[1].detalhe == "A corrigir: 1. A enviar: 2."
    assert (lido_.passos[2].estado, lido_.passos[2].detalhe) == (
        a.EM_PARALELO + a.COM_A_COMISSAO,
        "Aguardando conferência: 1.",
    )


def test_o_requerimento_recebido_diz_quando():
    em = datetime(2026, 12, 23, 13, 5, tzinfo=UTC)
    politica = SimpleNamespace(enviado_em=em)
    assert a.requerimento_recebido(politica).startswith(
        "Recebemos o seu Requerimento de Matrícula em 23/12/2026, às 10h05."
    )


def test_a_ressalva_so_fala_do_que_enviar_a_quem_algo_foi_pedido():
    assert ler().ressalva == a.RESSALVA_SEM_PEDIDO
    assert ler(politica=disp()).ressalva == o.RESSALVA_DA_MATRICULA
    assert ler(estado=VENCIDO).ressalva == ""


FACULTATIVO = lido(FALTA, obrigatorio=False)
CONDICIONAL = lido(FALTA)
CONDICIONAL.requisito["requiredWhen"] = "se tiver concluído no exterior"
#: Os argumentos, o rótulo, o título e o nome do segundo passo (Entrega A2, FR-11816, FR-11818).
TITULOS = {
    "enviar": (
        dict(itens=[lido(FALTA), lido(FALTA)]),
        "Seu próximo passo",
        "Enviar 2 documentos",
        "Enviar documentos",
    ),
    "corrigir e enviar": (
        dict(itens=[lido(nomes.ITEM_PENDENTE), lido(FALTA)]),
        "Seu próximo passo",
        "Corrigir 1 documento e enviar 1 documento",
        "Corrigir e enviar documentos",
    ),
    "documento e Requerimento": (
        dict(itens=[lido(FALTA)], politica=disp()),
        "Seu próximo passo",
        "Enviar 1 documento e preencher o Requerimento de Matrícula",
        "Enviar documento e preencher o Requerimento",
    ),
    "só o Requerimento": (
        dict(politica=disp()),
        "Seu próximo passo",
        "Preencher e enviar o Requerimento de Matrícula",
        "Preencher e enviar o Requerimento",
    ),
    "só o Requerimento, com os documentos enviados": (
        dict(itens=[lido(RECEBIDO)], politica=disp()),
        "Seu próximo passo",
        "Preencher e enviar o Requerimento de Matrícula",
        "Preencher e enviar o Requerimento",
    ),
    "só condicional": (
        dict(itens=[CONDICIONAL]),
        "Seu próximo passo",
        "Enviar 1 documento, se for o seu caso",
        "Enviar documento, se for o seu caso",
    ),
    "condicional e outro": (
        dict(itens=[CONDICIONAL, lido(FALTA)]),
        "Seu próximo passo",
        "Enviar 2 documentos",
        "Enviar documentos",
    ),
    "o Edital diz, com canal": (
        dict(conteudo=CONTEUDO),
        "Seu próximo passo",
        "Ver no Edital se há algo a fazer",
        "Ver no Edital se há algo a fazer",
    ),
    "sem informação, com canal": (
        {},
        "Seu próximo passo",
        "Perguntar à equipe de seleção como atender",
        "Perguntar como atender",
    ),
    "sem informação nem canal": (
        dict(canal=""),
        "Seu próximo passo",
        "Ver no Edital se há algo a fazer",
        "Ver no Edital se há algo a fazer",
    ),
    "pessoalmente, sem dizer o quê": (
        dict(orientacao=PESSOALMENTE),
        "Seu próximo passo",
        "Comparecer pessoalmente",
        "Comparecer pessoalmente",
    ),
    "por outro meio": (
        dict(orientacao=Orientacao(tipo=OUTRO_CANAL, o_que_fazer="Assinar a ficha")),
        "Seu próximo passo",
        "Assinar a ficha",
        "Assinar a ficha",
    ),
    "nada a fazer": (
        dict(orientacao=NADA),
        "Seu próximo passo",
        "Você não precisa fazer nada",
        "Atendimento à convocação",
    ),
    "tudo enviado": (
        dict(itens=[lido(RECEBIDO)]),
        "Seu próximo passo",
        "Aguardar a análise da comissão",
        "Enviar os documentos",
    ),
    "tudo conferido": (
        dict(itens=[lido(nomes.ITEM_CONFORME)]),
        "Seu próximo passo",
        "Aguardar o resultado",
        "Enviar os documentos",
    ),
    "Requerimento enviado": (
        dict(politica=ENVIADO),
        "Seu próximo passo",
        "Aguardar a análise da comissão",
        "Preencher e enviar o Requerimento",
    ),
    "só opcional": (
        dict(itens=[FACULTATIVO]),
        "Seu próximo passo",
        "Nada obrigatório a enviar",
        "Enviar documento opcional",
    ),
    "vencida": (
        dict(itens=[lido(FALTA)], estado=VENCIDO),
        "E agora?",
        "Aguardar o resultado",
        "Envio dos documentos",
    ),
    "vencida, nada pedido": (
        dict(estado=VENCIDO),
        "E agora?",
        "Aguardar o resultado",
        "Atendimento à convocação",
    ),
    "Processo encerrado": (
        dict(final="ENCERRADO"),
        "E agora?",
        "Nada mais a enviar por aqui",
        "Atendimento à convocação",
    ),
    "resultado": (
        dict(especie=nomes.ACEITE),
        "",
        "Próximos passos",
        "Atendimento à convocação",
    ),
    "resultado que encerra": (
        dict(especie=nomes.INDEFERIMENTO),
        "",
        "Resultado registrado: Indeferido na convocação",
        "Atendimento à convocação",
    ),
}


@pytest.mark.parametrize("caso", TITULOS)
def test_o_titulo_e_a_acao_e_o_segundo_passo_tem_o_nome_dela(caso):
    """FR-11816, FR-11818, FR-11819, FR-11820; SC-5610."""
    argumentos, rotulo, titulo, passo = TITULOS[caso]
    lido_ = ler(**argumentos)
    assert (lido_.rotulo_do_bloco, lido_.titulo_do_bloco) == (rotulo, titulo)
    assert lido_.passos[1].nome == passo


def test_o_que_vem_depois_diz_onde_e_como_se_sabe_que_terminou():
    """FR-11817: toda situação aberta com fonte diz o que vem depois."""
    for argumentos in (
        dict(itens=[lido(FALTA)]),
        dict(politica=disp()),
        dict(itens=[lido(RECEBIDO)]),
    ):
        depois = " ".join(ler(**argumentos).depois)
        assert "resultado aparece nesta página" in depois
    assert "esta página avisa" in " ".join(ler([lido(FALTA)]).depois)
    assert "esta página avisa" in " ".join(ler(politica=disp()).depois)


def test_o_estado_diz_com_quem_esta(celula):
    """FR-11818: em curso ou por vir, o passo diz de quem é a vez."""
    lido_, _, _ = celula
    for passo, de_quem in ((lido_.passos[1], a.COM_VOCE), (lido_.passos[2], a.COM_A_COMISSAO)):
        em_curso = passo.estado.startswith((a.AGORA, a.DEPOIS, a.EM_PARALELO))
        assert passo.estado.endswith(de_quem) == em_curso, passo


def test_o_condicional_diz_o_que_faz_quem_nao_esta_no_caso():
    """FR-11819."""
    assert o_que_fazer.SE_NAO_FOR_O_SEU_CASO in ler([CONDICIONAL]).frases
    assert o_que_fazer.SE_NAO_FOR_O_SEU_CASO not in ler([CONDICIONAL, lido(FALTA)]).frases


def test_a_quem_nao_precisa_enviar_a_pagina_nao_adverte():
    """O não atendimento de quem só tinha condicional é recusado (211): seria aviso falso."""
    assert not ler([CONDICIONAL]).cabe_a_consequencia
    assert ler([CONDICIONAL, lido(FALTA)]).cabe_a_consequencia


def test_com_o_trecho_o_edital_e_o_centro_e_perguntar_e_para_a_duvida():
    """FR-11820: em metade dos modelos, é o trecho que diz que não há nada a fazer."""
    lido_ = ler(conteudo=CONTEUDO)
    assert lido_.frases == (o_que_fazer.SEM_PEDIDO, o_que_fazer.FACA_NO_PRAZO)
    # Fora de `frases`, que o acompanhamento também lê, e lá não há trecho.
    assert lido_.convite_ao_trecho == o_que_fazer.LEIA_O_TRECHO and lido_.trechos
    assert (lido_.contato, lido_.ao_perguntar) == (a.DUVIDA, "Informe o protocolo INS-0801.")
    assert lido_.acao is None and lido_.secundarios[-1].rotulo == a.VER_O_EDITAL
    assert ler(conteudo=CONTEUDO, canal="").contato == "", "sem canal, não há com quem falar"


def test_sem_trecho_a_pagina_admite_e_manda_perguntar():
    """FR-11820: só quando o Edital também não diz nada, com o aviso de que o prazo corre."""
    lido_ = ler()
    assert lido_.frases == (o_que_fazer.SEM_ORIENTACAO, o_que_fazer.ESCREVA_JA)
    assert not lido_.trechos and lido_.convite_ao_trecho == ""
    assert lido_.contato == a.FALE_COM
    assert lido_.ao_perguntar.startswith("Informe o protocolo INS-0801. Perguntar não é atender")
    assert lido_.acao is None and lido_.secundarios[-1].rotulo == a.VER_O_EDITAL


def test_a_tarefa_vem_primeiro_e_a_orientacao_nao_a_dispensa():
    """FR-11802, FR-11883."""
    lido_ = ler([lido(FALTA)], orientacao=PESSOALMENTE)
    assert lido_.titulo_do_bloco == "Enviar 1 documento" and lido_.acao
    assert lido_.por_outro_meio.rotulo == a.ALEM_DO_ENVIO
    assert lido_.por_outro_meio.titulo == "Comparecer pessoalmente"
    assert ("Onde", "Secretaria") in lido_.por_outro_meio.linhas
    assert lido_.depois[-1] == a.NAO_APARECE_AQUI


def test_com_orientacao_a_consequencia_vale_mesmo_so_com_condicional():
    assert ler([CONDICIONAL], orientacao=PESSOALMENTE).cabe_a_consequencia


def test_a_orientacao_diz_o_que_guardar_e_recolhe_o_edital():
    lido_ = ler(orientacao=PESSOALMENTE, conteudo=CONTEUDO)
    assert lido_.depois == a.DEPOIS_DE_ATENDER and lido_.cabe_a_consequencia
    assert lido_.trechos and not lido_.trechos_abertos
    assert ler(conteudo=CONTEUDO).trechos_abertos


@pytest.mark.parametrize("estado", [EM_CURSO, VENCIDO])
def test_nada_a_fazer_nao_adverte_nem_fala_de_prazo(estado):
    """FR-11881, M-24 e M-25."""
    lido_ = ler(orientacao=NADA, estado=estado)
    assert lido_.acao is None and not lido_.cabe_a_consequencia
    assert "prazo" not in frases(lido_).lower()
    assert lido_.marca == "nada-a-fazer" and lido_.titulo == o.TITULO_SEM_PROVIDENCIA


class TestOTrechoDoEdital:
    """FR-11803, D-009."""

    def test_as_duas_secoes_com_o_titulo_do_edital(self):
        trechos = ler(conteudo=CONTEUDO).trechos
        assert [(t.titulo, t.texto) for t in trechos] == [
            ("Da Matrícula", "Compareça à secretaria."),
            ("Da Convocação", "A convocação sai no portal."),
        ]

    def test_vazia_nao_aparece(self):
        assert ler(conteudo={"sections": [secao("matricula", "Da Matrícula", " ")]}).trechos == ()

    def test_por_perguntas_as_partes_da_matricula_vem_juntas(self):
        """A instrução pode estar no acesso ao curso, sob o mesmo título da matrícula."""
        textos = {"matricula": "Compareça.", "acesso-ao-curso": "Use o ambiente virtual."}
        conteudo = {
            "sections": [
                {"key": s.key, "title": s.title, "order": s.order, "content": textos.get(s.key, "")}
                for s in secoes.CATALOGO_DA_069
            ]
        }
        (trecho,) = a.trechos_do_edital(conteudo)
        assert trecho.titulo == "Como será a matrícula?"
        assert trecho.texto.startswith("Compareça.\n\n")
        assert trecho.texto.endswith("\n\nUse o ambiente virtual.")

    def test_so_onde_nada_foi_pedido(self):
        assert ler([lido(FALTA)], conteudo=CONTEUDO).trechos == ()


class TestOProximoPasso:
    """FR-6410 a FR-6414 da `156`, por FR-11809."""

    @pytest.mark.parametrize("especie", [nomes.ACEITE, nomes.REGULARIZACAO])
    def test_o_trecho_da_matricula_ou_o_caminho_do_edital(self, especie):
        """241, FR-14302; FR-6412 da `156` sem seção nenhuma."""
        com = ler(especie=especie, conteudo=CONTEUDO)
        assert [t.titulo for t in com.trechos] == ["Da Matrícula"]
        assert (com.guia, com.contato) == (a.LEIA_O_EDITAL, a.FICOU_COM_DUVIDA)
        sem = ler(especie=especie)
        assert sem.trechos == ()
        assert (sem.guia, sem.contato) == (a.SEM_ORIENTACAO, a.PARA_SABER_O_QUE_VEM)
        for lido_ in (com, sem):
            assert a.VER_O_EDITAL in [e.rotulo for e in lido_.secundarios]

    def test_o_acesso_ao_curso_vem_primeiro(self):
        """FR-14302: é nele que o Edital diz em quantos dias se perde a vaga por não acessar."""
        textos = {"matricula": "M.", "acesso-ao-curso": "A.", "convocacao": "C."}
        conteudo = {
            "sections": [{"key": k, "title": k, "content": texto} for k, texto in textos.items()]
        }
        assert [t.texto for t in a.trechos_depois_da_vaga(conteudo)] == ["A.", "M."]
        assert ler(especie=nomes.ACEITE, conteudo=conteudo).guia == a.LEIA_E_ANOTE

    def test_sem_a_da_matricula_vem_a_da_convocacao(self):
        """O Edital de bolsista diz ali como virão as orientações."""
        conteudo = {"sections": [{"key": "convocacao", "title": "Da Convocação", "content": "C."}]}
        assert [t.texto for t in ler(especie=nomes.ACEITE, conteudo=conteudo).trechos] == ["C."]

    def test_os_modelos_do_sistema_tem_trecho_a_mostrar(self):
        """SC-7700."""
        ofertas = catalogo.do_pacote().ofertas
        assert len(ofertas) >= 6
        for chave, oferta in ofertas.items():
            trechos = a.trechos_depois_da_vaga(oferta.conteudo)
            assert trechos and all(t.titulo for t in trechos), chave
            # Nos de ingresso, o que abre é o prazo de acesso, e não as regras da matrícula.
            if chave.startswith("ingresso"):
                assert trechos[0].titulo == "Acesso ao curso", chave
                assert "será considerado desistente" in trechos[0].texto, chave

    def test_a_vaga_confirmada_diz_a_noticia_e_a_quem_perguntar(self):
        """241, FR-14300, FR-14301, FR-14303, FR-14304."""
        lido_ = ler(especie=nomes.ACEITE, conteudo=CONTEUDO)
        assert lido_.vaga_confirmada
        assert lido_.titulo == "Sua vaga está confirmada"
        assert lido_.titulo_do_bloco == a.PROXIMOS_PASSOS
        assert a.NADA_MAIS_POR_AQUI in lido_.frases
        assert "protocolo" in lido_.ao_perguntar

    @pytest.mark.parametrize(
        "especie", sorted(set(nomes.ESPECIES_DE_DESFECHO) - set(nomes.DESFECHOS_QUE_INCLUEM))
    )
    def test_os_outros_resultados_ficam_como_eram(self, especie):
        """SC-7701."""
        lido_ = ler(especie=especie, conteudo=CONTEUDO)
        assert not lido_.vaga_confirmada and lido_.trechos == ()
        assert lido_.titulo == "Resultado da sua convocação"
        assert lido_.titulo_do_bloco.startswith("Resultado registrado: ")

    def test_por_perguntas_o_titulo_e_o_do_documento(self):
        """R-003 da `156`; 241, FR-14302: cada parte com o nome que o documento lhe dá."""
        conteudo = {
            "sections": [
                {
                    "key": s.key,
                    "title": s.title,
                    "order": s.order,
                    "content": "Pelo portal." if s.key == "acesso-ao-curso" else "",
                }
                for s in secoes.CATALOGO_DA_069
            ]
        }
        (trecho,) = ler(especie=nomes.ACEITE, conteudo=conteudo).trechos
        assert (trecho.titulo, trecho.texto) == ("Acesso ao curso", "Pelo portal.")

    def test_o_indeferimento_aponta_o_recurso_que_o_edital_tem(self):
        com = ler(especie=nomes.INDEFERIMENTO, conteudo=CONTEUDO)
        assert com.proximo_passo_em_texto == ("O Edital diz se e como recorrer em «Dos Recursos».")
        assert ler(especie=nomes.INDEFERIMENTO).proximo_passo_em_texto == ""

    @pytest.mark.parametrize("especie", nomes.ESPECIES_DE_DESFECHO)
    def test_todo_resultado_tem_contato_e_caminho(self, especie):
        lido_ = ler(especie=especie)
        assert lido_.contato
        assert lido_.proximo_passo_no_edital or lido_.secundarios


@pytest.mark.parametrize("especie", nomes.ESPECIES_DE_DESFECHO)
def test_o_verde_e_so_de_quem_foi_incluido(especie):
    esperada = "nada-a-fazer" if especie in nomes.DESFECHOS_QUE_INCLUEM else "encerrado"
    assert ler(especie=especie).marca == esperada

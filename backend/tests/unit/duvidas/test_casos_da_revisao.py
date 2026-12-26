"""Os defeitos que a revisão de código de 12/10 achou na camada de conteúdo, um caso cada (070).

Nenhum deles aparecia no corpus como publicado: cada caso troca uma parte do conteúdo, vigente ou
futuro, pelo que a validação de publicação admite e o corpus não tem. As origens de cada defeito
estão nos comentários do código que o corrigiu.
"""

import copy
from dataclasses import replace

import pytest

from processo_seletivo.duvidas.domain import catalogo, leitura, rotulos
from processo_seletivo.duvidas.domain.estruturas import (
    AVISO_REDACAO_ALCANCA_MAIS,
    AVISO_RETIFICACAO_FUTURA,
    DADO,
    DEPENDE_DA_LEITURA,
    AtoPublicado,
    Desfecho,
)
from processo_seletivo.duvidas.domain.fontes import _situacao
from processo_seletivo.duvidas.domain.origem import acrescimos, origens
from processo_seletivo.duvidas.domain.respostas import responder
from tests.fixtures.corpus import contexto_do_corpus
from tests.unit.duvidas.conftest import em

ANTES_DA_VIGENCIA_FUTURA = em("2026-10-20T12:00:00-03:00")


def _perfil(conteudo, codigo):
    return next(perfil for perfil in conteudo["profiles"] if perfil["code"] == codigo)


def _com_futuro(contexto, mudar):
    """O contexto com a primeira versão futura alterada por `mudar(conteudo)`."""
    futura = contexto.futuras[0]
    conteudo = copy.deepcopy(futura.conteudo)
    mudar(conteudo)
    return replace(contexto, futuras=(replace(futura, conteudo=conteudo), *contexto.futuras[1:]))


def _aviso(resposta, tipo):
    return next(aviso for aviso in resposta.avisos if aviso.tipo == tipo)


def _dados(resposta):
    return {r.rotulo: r for r in resposta.referencias if r.natureza == DADO}


# ---- o valor futuro sai nas palavras do cartão (`FR-1414`) -----------------------------------


def test_o_valor_futuro_vem_nas_palavras_do_cartao_e_nao_cru():
    def mudar(conteudo):
        _perfil(conteudo, "DOC-INFO")["reserveType"] = "UNLIMITED"

    contexto = _com_futuro(contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), mudar)
    resposta = responder(contexto, "P-03", perfil="DOC-INFO")
    reserva = _dados(resposta)["Cadastro de reserva"]
    esperado = rotulos.em_palavras(rotulos.RESERVA, "UNLIMITED")
    assert [valor.valor for valor in reserva.futuro] == [esperado]
    aviso = _aviso(resposta, AVISO_RETIFICACAO_FUTURA).texto
    assert esperado in aviso
    assert "UNLIMITED" not in aviso


def test_requisito_acrescentado_no_inicio_nao_desloca_os_outros():
    def mudar(conteudo):
        perfil = _perfil(conteudo, "DOC-INFO")
        perfil["requirements"] = ["Requisito novo, no início", *perfil["requirements"]]

    contexto = _com_futuro(contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), mudar)
    resposta = responder(contexto, "P-04", perfil="DOC-INFO")
    aviso = _aviso(resposta, AVISO_RETIFICACAO_FUTURA).texto
    assert "passa a constar Requisito" in aviso and "Requisito novo, no início" in aviso
    assert "passa a ser" not in aviso
    assert "deixa de constar" not in aviso


def test_evento_acrescentado_no_futuro_nao_e_dito_como_sem_mudanca():
    def mudar(conteudo):
        evento = copy.deepcopy(conteudo["schedule"][-1])
        evento["id"] = "00000000-0000-4000-8000-0000000000e9"
        evento["type"] = "Evento acrescentado pela Retificação"
        evento["startAt"] = "2026-12-20T10:00:00-03:00"
        evento["endAt"] = "2026-12-21T10:00:00-03:00"
        conteudo["schedule"].append(evento)

    contexto = _com_futuro(contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), mudar)
    aviso = _aviso(responder(contexto, "P-02"), AVISO_RETIFICACAO_FUTURA).texto
    assert "Ela não altera o que esta resposta cita" not in aviso
    assert "passa a constar" in aviso and "20/12/2026" in aviso


def test_a_retificacao_futura_e_nomeada_pela_data_da_propria_retificacao():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    aviso = _aviso(responder(contexto, "P-01"), AVISO_RETIFICACAO_FUTURA).texto
    retificacao = contexto.futuras[0].atos[-1]
    assert f"por Retificação publicada em {leitura.instante_legivel(retificacao.publicado_em)}" in (
        aviso
    )


# ---- P-05: a redação que alcança mais (`R-008`) -----------------------------------------------


def test_o_documento_divergente_tem_cartao_e_aviso():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    ampla_do_doc_info = next(
        m for m in _perfil(conteudo, "DOC-INFO")["competitionModalities"] if m["code"] == "AC"
    )
    documento = conteudo["documentRequirements"][-1]
    documento.pop("profileId", None)
    documento["modalityId"] = ampla_do_doc_info["id"]
    resposta = responder(
        replace(contexto, conteudo=conteudo, futuras=()), "P-05", perfil="TEC-LAB", modalidade="AC"
    )
    assert resposta.tipo == DEPENDE_DA_LEITURA
    assert AVISO_REDACAO_ALCANCA_MAIS in [aviso.tipo for aviso in resposta.avisos]
    assert any(documento["name"] in r.localizacao for r in resposta.referencias)


def test_a_explicacao_dos_documentos_nao_diz_que_o_facultativo_e_exigido():
    resposta = responder(
        contexto_do_corpus("91", ANTES_DA_VIGENCIA_FUTURA),
        "P-05",
        perfil="INF-BJN",
        modalidade="nenhuma",
    )
    assert "facultativo" in [r.conteudo for r in resposta.referencias]
    assert "exige" not in resposta.explicacao.conteudo


# ---- P-02: desfecho e Eventos cancelados ------------------------------------------------------


def test_o_desfecho_do_edital_prevalece_sobre_o_cronograma():
    contexto = replace(
        contexto_do_corpus("92", ANTES_DA_VIGENCIA_FUTURA),
        desfecho=Desfecho("EDITAL", "CANCELADO", em("2026-10-15T12:00:00-03:00"), True),
    )
    explicacao = responder(contexto, "P-02").explicacao.conteudo
    assert "Em andamento" not in explicacao
    assert "desfecho" in explicacao


def test_eventos_cancelados_nao_sao_ditos_como_passados():
    contexto = contexto_do_corpus("92", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    for evento in conteudo["schedule"]:
        evento["status"] = "CANCELADO"
    explicacao = responder(replace(contexto, conteudo=conteudo), "P-02").explicacao.conteudo
    assert "passaram" not in explicacao


def test_o_evento_sem_o_ato_aguarda_publicacao_e_nao_esta_em_andamento():
    """225: a data chegou, o resultado não saiu, e o assistente o dizia "em andamento"."""
    contexto = contexto_do_corpus("92", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    evento = conteudo["schedule"][1]
    evento["startAt"] = contexto.instante.isoformat()
    evento["endAt"] = None
    contexto = replace(contexto, conteudo=conteudo)
    nome = evento["description"].rstrip(".")

    def frases(contexto):
        return responder(contexto, "P-02").explicacao.conteudo, _situacao(contexto)

    def em_andamento(texto):
        return texto.split("Em andamento: ")[1].split(".")[0]

    assert all(nome in em_andamento(texto) for texto in frases(contexto))
    for texto in frases(replace(contexto, sem_ato=frozenset({str(evento["id"])}))):
        assert f"Aguardando publicação: “{nome}”." in texto
        assert nome not in em_andamento(texto)


# ---- ausente não é zero nem "não" (`FR-1416`, `FR-1422`) --------------------------------------


def test_vagas_imediatas_ausentes_nao_viram_zero():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    del _perfil(conteudo, "DOC-INFO")["immediateVacancies"]
    resposta = responder(
        replace(contexto, conteudo=conteudo, futuras=()), "P-03", perfil="DOC-INFO"
    )
    assert _dados(resposta)["Vagas imediatas"].conteudo == "não declarado"
    assert "não tem vagas" not in resposta.explicacao.conteudo
    assert "não declara a quantidade de vagas imediatas" in resposta.explicacao.conteudo


def test_carater_da_etapa_ausente_nao_vira_nao():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    for etapa in conteudo["stages"]:
        etapa.pop("eliminatory", None)
    resposta = responder(
        replace(contexto, conteudo=conteudo, futuras=()), "P-07", perfil="DOC-INFO"
    )
    eliminatorias = [r.conteudo for r in resposta.referencias if r.rotulo == "Eliminatória"]
    assert eliminatorias and set(eliminatorias) == {"não declarado"}


def test_instante_inexistente_ou_sem_zona_nao_derruba_nem_usa_a_zona_da_maquina():
    assert leitura.instante_legivel("2026-02-30T10:00:00-03:00") == "“2026-02-30T10:00:00-03:00”"
    assert leitura.instante_legivel("2026-10-05T14:00:00") == leitura.instante_legivel(
        "2026-10-05T14:00:00-03:00"
    )


# ---- a oferta por Perfil (`FR-1417`) ----------------------------------------------------------


def test_sorteio_de_um_perfil_nao_e_oferecido_a_outro():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    _perfil(conteudo, "DOC-INFO")["classificationMilestones"][0]["orderProduction"] = "POR_SORTEIO"
    contexto = replace(contexto, conteudo=conteudo, futuras=())
    assert "P-09" in [pergunta.codigo for pergunta in catalogo.oferecidas(conteudo)]
    with pytest.raises(catalogo.ParametroRecusado, match="não se aplica ao Perfil TEC-LAB"):
        responder(contexto, "P-09", perfil="TEC-LAB")


def test_perfil_sem_marco_mostra_as_etapas_do_edital():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    _perfil(conteudo, "TEC-LAB")["classificationMilestones"] = []
    resposta = responder(replace(contexto, conteudo=conteudo, futuras=()), "P-07", perfil="TEC-LAB")
    nomes = {r.conteudo for r in resposta.referencias if r.rotulo == "Nome"}
    assert nomes == {etapa["name"] for etapa in conteudo["stages"]}
    assert "não as liga a um marco" in resposta.explicacao.conteudo


# ---- a mudança de versão nos dois sentidos (`FR-1415`) ----------------------------------------


def test_a_versao_anterior_mais_nova_diz_o_que_deixou_de_valer():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA, versao_anterior="01-v3")
    mudanca = responder(contexto, "P-01").mudanca
    assert mudanca.atos == ()
    assert [ato.publicacao_id for ato in mudanca.sem_efeito] == ["01-pub3"]


# ---- a origem da entidade acrescentada por Retificação (`FR-1437`, `SC-535`) ------------------


def _ato(identificador, ordem):
    data = em(f"2026-10-0{ordem}T12:00:00-03:00")
    return AtoPublicado(
        identificador,
        "ORIGINAL" if ordem == 1 else "RETIFICACAO",
        ordem,
        data,
        data,
        f"/doc/{identificador}",
        (identificador,),
    )


def test_o_perfil_acrescentado_leva_ao_ato_que_o_acrescentou():
    original, r1, r2 = _ato("O", 1), _ato("R1", 2), _ato("R2", 3)
    # O seletor `id=` da gramática da `004` só aceita UUID.
    A, B, C = (f"00000000-0000-4000-8000-00000000000{letra}" for letra in "abc")
    base = {"profiles": [{"id": A, "code": "A"}]}
    depois_r1 = {"profiles": [{"id": A, "code": "A"}, {"id": B, "code": "B"}]}
    depois_r2 = {"profiles": [*depois_r1["profiles"], {"id": C, "code": "C"}]}
    # `consolidate` guarda um registro por caminho: o de R1 em `/profiles/-` foi sobrescrito por R2.
    proveniencias = (("/profiles/-", "R2"),)
    atos = (original, r1, r2)
    novos = acrescimos(
        proveniencias, depois_r2, atos, {"O": base, "R1": depois_r1, "R2": depois_r2}
    )
    completas = proveniencias + novos
    assert [o.publicacao_id for o in origens(f"/profiles/id={A}/code", completas, atos)] == ["O"]
    assert [o.publicacao_id for o in origens(f"/profiles/id={B}/code", completas, atos)] == ["R1"]
    assert [o.publicacao_id for o in origens(f"/profiles/id={C}/code", completas, atos)] == ["R2"]


def test_sem_acrescimo_nao_ha_registro_novo():
    assert acrescimos((("/profiles/id=A/code", "R1"),), {"profiles": []}, (_ato("O", 1),), {}) == ()


# ---- o desfecho do Processo, que o fluxo real não alcança sozinho (`R-006`) -------------------


def test_o_desfecho_do_processo_e_dito_mas_nao_fecha_o_periodo():
    contexto = replace(
        contexto_do_corpus("91", ANTES_DA_VIGENCIA_FUTURA),
        desfecho=Desfecho("PROCESSO", "CANCELADO", em("2026-10-15T12:00:00-03:00"), False),
    )
    resposta = responder(contexto, "P-01")
    assert any("O Processo Seletivo deste Edital foi cancelado" in a.texto for a in resposta.avisos)
    assert resposta.explicacao.conteudo.startswith("As inscrições estão abertas")


def test_desfecho_sem_data_vale_so_para_o_presente(monkeypatch):
    """`R-006`: sem o ato encontrado, o desfecho não se data, e dizê-lo no passado afirmaria um
    cancelamento que pode ser posterior ao instante."""
    from datetime import timedelta
    from types import SimpleNamespace

    from django.utils import timezone

    from processo_seletivo.duvidas.application import consultar

    sem_data = SimpleNamespace(alcance="EDITAL", operacao="CANCELADO", em=None, do_edital=True)
    monkeypatch.setattr(consultar, "desfechos", lambda editais: {1: sem_data})
    edital = SimpleNamespace(id=1)
    assert consultar._desfecho(edital, timezone.now() - timedelta(days=3)) is None
    assert consultar._desfecho(edital, timezone.now()).do_edital is True


# ---- o cadastro de reserva e a reversão (`FR-1428`) -------------------------------------------


def test_cadastro_de_reserva_limite_e_reversao_vem_em_palavras():
    """A `FR-1428` citava o `CA-01`, que não confere nem a reserva nem a reversão."""
    doc_info = _dados(
        responder(contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), "P-03", perfil="DOC-INFO")
    )
    assert doc_info["Cadastro de reserva"].conteudo == rotulos.em_palavras(
        rotulos.RESERVA, "LIMITED"
    )
    assert doc_info["Limite do cadastro de reserva"].conteudo == "6"

    inf_bjn = responder(
        contexto_do_corpus("91", ANTES_DA_VIGENCIA_FUTURA), "P-03", perfil="INF-BJN"
    )
    reversao = _dados(inf_bjn)["Reverter vaga reservada não preenchida para a ampla concorrência"]
    assert reversao.conteudo == rotulos.em_palavras(rotulos.REVERSAO, "ON_EXHAUSTION")
    assert "não forma cadastro de reserva" in inf_bjn.explicacao.conteudo


# ---- a validação de correção e referências de 12/10 (verificacao.md §6) ----------------------


def test_sem_canal_nenhum_nao_encaminha_a_atendimento_que_nao_existe():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    sem_canal = responder(contexto, "P-08", perfil="TEC-LAB").explicacao.conteudo
    assert "atendimento institucional" not in sem_canal
    assert "Nem o Edital nem a implantação informam um canal para dúvidas." in sem_canal

    com_canal = responder(
        replace(contexto, canal_institucional="selecao@ifes.edu.br"), "P-08", perfil="TEC-LAB"
    ).explicacao.conteudo
    assert "procure o canal institucional (selecao@ifes.edu.br)" in com_canal


def test_o_evento_e_nomeado_como_o_documento_o_imprime():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    evento = next(e for e in contexto.conteudo["schedule"] if e["isRegistrationPeriod"])
    resposta = responder(contexto, "P-01")
    assert {r.localizacao for r in resposta.referencias} == {
        f"Cronograma — evento “{evento['description']}”"
    }


def test_a_etapa_decisoria_traz_os_rotulos_do_edital():
    contexto = contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA)
    decisoria = next(e for e in contexto.conteudo["stages"] if e.get("forma") == "DECISORIA")
    textos = {
        r.rotulo: r.conteudo
        for r in responder(contexto, "P-07", perfil="DOC-INFO").referencias
        if decisoria["name"] in r.localizacao
    }
    assert textos["Forma"] == "decisória"
    assert textos["Resultado favorável"] == decisoria["rotuloFavoravel"]
    assert textos["Resultado desfavorável"] == decisoria["rotuloDesfavoravel"]


def test_o_documento_de_cada_retificacao_diz_o_que_contem_sem_se_contar():
    contexto = contexto_do_corpus("01", em("2026-10-28T12:00:00-03:00"))
    conteudos = [
        r.conteudo for r in responder(contexto, "P-12").referencias if r.rotulo == "Publicado em"
    ]
    primeira = leitura.instante_legivel(contexto.atos[1].publicado_em)
    assert conteudos[1].endswith("contém a publicação original e esta Retificação")
    assert conteudos[2].endswith(
        f"contém a publicação original, a Retificação publicada em {primeira} e esta"
    )


def test_perfil_so_de_reserva_diz_que_a_selecao_forma_cadastro():
    resposta = responder(
        contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), "P-03", perfil="TEC-LAB"
    )
    assert resposta.explicacao.conteudo.startswith(
        "O Perfil TEC-LAB não tem vagas imediatas: a seleção forma cadastro de reserva."
    )


def test_a_explicacao_das_datas_nao_tem_ponto_duplo():
    explicacao = responder(contexto_do_corpus("01", ANTES_DA_VIGENCIA_FUTURA), "P-02").explicacao
    assert ".”" not in explicacao.conteudo


# ---- "Respondida" exige cobertura do enunciado (`D-011`) --------------------------------------


def test_a_selecao_que_remete_ao_anexo_iv_nao_e_respondida_como_completa():
    """A `P-07` do 92/2026: a prova de títulos é pontuada "conforme a Ficha de Avaliação do Anexo
    IV", e a ficha — os critérios e os pontos — não está no conteúdo publicado. Dizer
    "Respondida" apresentava a resposta parcial como completa."""
    contexto = contexto_do_corpus("92", ANTES_DA_VIGENCIA_FUTURA)
    resposta = responder(contexto, "P-07", perfil="TD-ADM")
    assert resposta.tipo == DEPENDE_DA_LEITURA

    explicacao = resposta.explicacao.conteudo
    # O que há continua dito; o que falta é nomeado, com o anexo, e encaminhado.
    assert explicacao.startswith("As Etapas e as regras de classificação do Perfil TD-ADM")
    assert "Esta resposta não está completa: Etapa “Prova de títulos" in explicacao
    assert "remete ao ANEXO IV — FICHA DE AVALIAÇÃO DA PROVA DE TÍTULOS" in explicacao
    assert explicacao.endswith(
        "Em caso de dúvida, procure o canal que o Edital informa "
        "(selecao.uab.demo@exemplo.ifes.edu.br)."
    )
    # Nada sobre o conteúdo do anexo (`FR-1430`), e o link para ele.
    assert "ponto" not in explicacao.lower()
    aviso = next(a for a in resposta.avisos if a.tipo == "DETALHE_EM_ANEXO")
    assert [link.rotulo for link in aviso.links] == [
        "ANEXO IV — FICHA DE AVALIAÇÃO DA PROVA DE TÍTULOS"
    ]


def test_remissao_a_anexo_fora_do_nucleo_nao_muda_o_tipo():
    """As datas do 92/2026 estão inteiras nos cartões, ainda que um Evento cite a ficha do Anexo IV;
    e na `P-05` do 91/2026 o anexo é o modelo do documento a enviar."""
    datas = responder(contexto_do_corpus("92", ANTES_DA_VIGENCIA_FUTURA), "P-02")
    assert any("Anexo IV" in r.conteudo for r in datas.referencias)
    assert datas.tipo != DEPENDE_DA_LEITURA
    assert "não está completa" not in datas.explicacao.conteudo

    documentos = responder(
        contexto_do_corpus("91", ANTES_DA_VIGENCIA_FUTURA),
        "P-05",
        perfil="INF-BJN",
        modalidade="PPI",
    )
    assert any("Anexo I" in r.conteudo for r in documentos.referencias)
    assert "não está completa" not in documentos.explicacao.conteudo


# ---- P-05: os documentos que só a convocação pede (115) ---------------------------------------


def test_a_p05_menciona_o_que_so_a_convocacao_pede():
    """Revisão do #369: calar os documentos da convocação fazia a pessoa descobri-los só quando
    chamada, e o Edital os publica numa seção própria."""
    contexto = contexto_do_corpus("91", ANTES_DA_VIGENCIA_FUTURA)
    conteudo = copy.deepcopy(contexto.conteudo)
    conteudo["documentRequirements"].append(
        {
            "id": "00000000-0000-0000-0000-0000000115d9",
            "key": "certidao-na-convocacao",
            "name": "Certidão de nascimento ou casamento",
            "instructions": "",
            "required": True,
            "order": 99,
            "profileId": None,
            "modalityId": None,
            "attachmentId": None,
            "modalityCode": None,
            "moment": "AT_CALL",
            "reusesRequirementId": None,
        }
    )

    resposta = responder(
        replace(contexto, conteudo=conteudo, futuras=()),
        "P-05",
        perfil="INF-BJN",
        modalidade="nenhuma",
    )

    assert "Certidão de nascimento ou casamento" in resposta.explicacao.conteudo
    assert "Se houver convocação, ela pedirá também" in resposta.explicacao.conteudo

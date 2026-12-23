"""O modelo de referência como dado: o deslocamento pela âncora e o guardião do arquivo (201).

Sem banco. O deslocamento é função pura (research T-006), e o guardião confere a forma de cada
arquivo do catálogo — o da entrega e o do modelo sintético (FR-10403, FR-10406, FR-10432,
FR-10452, FR-10457, FR-10459; SC-4206). O guardião prova compatibilidade de forma, e não adequação:
se o texto diz o que deve é da revisão de domínio (FR-10433).
"""

import copy
import hashlib
import json
import shutil
from dataclasses import replace
from datetime import date

import pytest

from processo_seletivo.editais.domain import modelos as dominio
from processo_seletivo.editais.domain import referencia
from processo_seletivo.editais.referencia import catalogo
from tests import referencia_sintetica as sintetico

HOJE = date(2027, 2, 1)


def conteudo():
    return sintetico.arquivo()["conteudo"]


def datas_por_evento(deslocado):
    return {
        evento["description"]: (
            referencia._local(evento["startAt"]),
            referencia._local(evento["endAt"]) if evento.get("endAt") else None,
        )
        for evento in deslocado["schedule"]
    }


# ---- o deslocamento -----------------------------------------------------------------------------


def test_a_data_nominal_e_o_inicio_das_inscricoes_do_arquivo():
    assert referencia.data_nominal(conteudo(), sintetico.ANCORA) == sintetico.DATA_NOMINAL


def test_a_ancora_cai_na_data_informada_e_a_hora_local_fica():
    deslocado = referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 8, 2))
    inicio, termino = datas_por_evento(deslocado)["Período de inscrições"]
    assert inicio.date() == date(2027, 8, 2)
    assert (inicio.hour, inicio.minute) == (0, 0)
    assert (termino.date(), termino.hour, termino.minute) == (date(2027, 8, 11), 23, 59)


def test_os_intervalos_e_a_ordem_entre_os_eventos_se_preservam():
    antes = datas_por_evento(conteudo())
    depois = datas_por_evento(
        referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 9, 14))
    )
    dias = (date(2027, 9, 14) - sintetico.DATA_NOMINAL).days
    for nome, (inicio, termino) in antes.items():
        novo_inicio, novo_termino = depois[nome]
        assert (novo_inicio.date() - inicio.date()).days == dias, nome
        assert novo_inicio.time() == inicio.time(), nome
        if termino is not None:
            assert novo_termino - novo_inicio == termino - inicio, nome


def test_o_evento_sem_termino_continua_sem_termino():
    deslocado = referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 5, 3))
    _, termino = datas_por_evento(deslocado)["Publicação do Edital"]
    assert termino is None


def test_a_virada_do_ano():
    deslocado = referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 12, 27))
    datas = datas_por_evento(deslocado)
    assert datas["Publicação do Edital"][0].date() == date(2027, 12, 20)
    assert datas["Resultado final"][0].date() == date(2028, 1, 21)


def test_a_data_no_passado_desloca_do_mesmo_modo():
    deslocado = referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=date(2020, 3, 2))
    assert datas_por_evento(deslocado)["Período de inscrições"][0].date() == date(2020, 3, 2)


def test_so_o_cronograma_se_move_e_a_vigencia_da_norma_fica():
    """FR-10445: a vigência de uma Regra Normativa é da norma citada, e não do certame."""
    base = copy.deepcopy(conteudo())
    regra = {"foundation": "Lei 12.711/2012", "effectiveFrom": "2012-08-29T00:00:00-03:00"}
    base["profiles"][0]["competitionModalities"][0]["normativeRule"] = regra

    deslocado = referencia.deslocar(base, ancora_id=sintetico.ANCORA, data=date(2027, 8, 2))

    assert deslocado["profiles"] == base["profiles"]
    assert {k: v for k, v in deslocado.items() if k != "schedule"} == {
        k: v for k, v in base.items() if k != "schedule"
    }


def test_deslocar_nao_altera_o_conteudo_recebido():
    base = conteudo()
    guardado = copy.deepcopy(base)
    referencia.deslocar(base, ancora_id=sintetico.ANCORA, data=date(2027, 8, 2))
    assert base == guardado


def test_a_janela_da_ancora_cobre_o_que_o_cronograma_alcanca():
    """Nas bordas da janela, o deslocamento não estoura o que `datetime` representa."""
    for data in (referencia.ANCORA_MINIMA, referencia.ANCORA_MAXIMA):
        assert referencia.ancora_aceitavel(data)
        referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=data)
    assert not referencia.ancora_aceitavel(date(9999, 12, 31))
    assert not referencia.ancora_aceitavel(date(1, 1, 1))


# ---- a conferência antes de aplicar (FR-10454) --------------------------------------------------


def test_a_ancora_proxima_marca_antes_de_hoje_o_evento_anterior_a_ela():
    datas = referencia.datas_calculadas(
        conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 2, 3), hoje=HOJE
    )
    por_nome = {data.descricao: data for data in datas}
    assert "antes de hoje" in por_nome["Publicação do Edital"].marcas
    assert "antes de hoje" not in por_nome["Período de inscrições"].marcas
    assert por_nome["Período de inscrições"].ancora


def test_o_fim_de_semana_e_marcado_em_palavras():
    # 06/03/2027 é sábado: as inscrições começam nele e terminam numa segunda.
    datas = referencia.datas_calculadas(
        conteudo(), ancora_id=sintetico.ANCORA, data=date(2027, 3, 6), hoje=HOJE
    )
    inscricoes = next(data for data in datas if data.ancora)
    assert inscricoes.dia_do_inicio == "sábado"
    assert "começa no sábado" in inscricoes.marcas


def test_as_datas_calculadas_sao_as_do_conteudo_deslocado():
    data = date(2027, 7, 5)
    calculadas = referencia.datas_calculadas(
        conteudo(), ancora_id=sintetico.ANCORA, data=data, hoje=HOJE
    )
    deslocado = datas_por_evento(
        referencia.deslocar(conteudo(), ancora_id=sintetico.ANCORA, data=data)
    )
    assert {c.descricao: (c.inicio, c.termino) for c in calculadas} == deslocado


def test_as_distancias_dizem_o_cronograma_sem_data():
    linhas = referencia.distancias(
        conteudo(), ancora_id=sintetico.ANCORA, da_ancora="do início das inscrições"
    )
    por_nome = {linha.descricao: linha for linha in linhas}
    assert por_nome["Publicação do Edital"].inicio == "7 dias antes do início das inscrições"
    assert por_nome["Período de inscrições"].inicio == "no dia do início das inscrições"
    assert por_nome["Período de inscrições"].termino == "9 dias depois do início das inscrições"


# ---- o guardião do catálogo ---------------------------------------------------------------------

CATALOGOS = {
    "da entrega": catalogo.do_pacote,
    "sintético": sintetico.catalogo_sintetico,
    "sintético com grupos": sintetico.catalogo_com_grupos,
}


@pytest.mark.parametrize("qual", CATALOGOS)
def test_todo_modelo_do_catalogo_passa_nas_dez_regras(qual):
    """O catálogo da entrega pode estar vazio, e a regra vale para o que ele tiver."""
    assert CATALOGOS[qual]().problemas() == []


def test_todo_modelo_da_entrega_com_versao_atual_e_oferecido():
    """O catálogo da entrega oferece cada modelo que tem versão atual (T051).

    Era, até a primeira leva, o caso que afirmava o catálogo vazio. Um modelo registrado e não
    oferecido é arquivo que não confere com o resumo — que o caso das dez regras acusa com o
    motivo —, e aqui se vê só o efeito: a biblioteca não o mostraria.
    """
    com_versao = {m.chave for m in catalogo.MODELOS if m.atual is not None}
    assert set(catalogo.do_pacote().ofertas) == com_versao


def _conferir(alterar):
    arquivo = sintetico.arquivo()
    alterar(arquivo)
    return referencia.conferir_arquivo(arquivo, ancora_id=sintetico.ANCORA).problemas


def _regras(problemas):
    return {problema.split(":")[0] for problema in problemas}


def test_regra_3_anexo_no_conteudo():
    assert _regras(_conferir(lambda a: a["conteudo"].update(attachments=[{"id": "x"}]))) == {
        "regra 3"
    }


def test_regra_3_documento_que_aponta_anexo():
    def alterar(arquivo):
        arquivo["conteudo"]["documentRequirements"][0]["attachmentId"] = "x"

    assert _regras(_conferir(alterar)) == {"regra 3"}


def test_regra_4_a_ancora_que_nao_existe():
    def alterar(arquivo):
        arquivo["conteudo"]["schedule"] = [
            evento for evento in arquivo["conteudo"]["schedule"] if evento["id"] != sintetico.ANCORA
        ]

    assert _regras(_conferir(alterar)) == {"regra 4"}


def test_regra_5_secao_sem_origem():
    assert "regra 5" in _regras(_conferir(lambda a: a.update(origem_das_secoes={})))


def test_regra_5_lista_de_trechos_nao_declarada():
    assert _regras(_conferir(lambda a: a.pop("trechos"))) == {"regra 5"}


def test_regra_5_a_lista_vazia_vale():
    assert _conferir(lambda a: a.update(trechos=[])) == []


def test_regra_5_trecho_que_nao_esta_onde_diz():
    def alterar(arquivo):
        arquivo["trechos"][0]["elemento"] = "profiles/code=PON/name"

    problemas = _conferir(alterar)
    assert _regras(problemas) == {"regra 5"}
    assert sintetico.PAGINA_DA_UNIDADE in problemas[0]


def test_regra_5_especie_fora_da_lista():
    def alterar(arquivo):
        arquivo["trechos"][0]["especie"] = "talvez"

    assert _regras(_conferir(alterar)) == {"regra 5"}


def test_regra_8_identificacao_de_edital():
    assert _regras(_conferir(lambda a: a["conteudo"].update(number="58", year=2026))) == {"regra 8"}


def test_regra_8_extracao_do_sorteio():
    def alterar(arquivo):
        arquivo["conteudo"]["drawMethod"]["occurrence"] = "5900"

    assert _regras(_conferir(alterar)) == {"regra 8"}


def test_regra_9_anexo_citado_que_nao_e_esperado():
    def alterar(arquivo):
        secao = next(s for s in arquivo["conteudo"]["sections"] if s["key"] == "inscricao")
        secao["content"] += " Veja também o Anexo IV."

    problemas = _conferir(alterar)
    assert _regras(problemas) == {"regra 9"}
    assert "ANEXO IV" in problemas[0]


def test_regra_9_o_nome_do_documento_tambem_e_texto_do_modelo():
    """O 58/2026 cita o Anexo II no nome do documento exigido, e não numa seção (FR-10448)."""

    def alterar(arquivo):
        arquivo["conteudo"]["documentRequirements"][0]["name"] = "Requerimento – Anexo V"

    problemas = _conferir(alterar)
    assert _regras(problemas) == {"regra 9"}
    assert "o documento exigido «Requerimento – Anexo V» cita o ANEXO V" in problemas[0]


def test_regra_9_o_fundamento_da_norma_cita_outro_ato_e_fica_de_fora():
    def alterar(arquivo):
        modalidade = arquivo["conteudo"]["profiles"][0]["competitionModalities"][0]
        modalidade["normativeRule"] = {"foundation": "Anexo III da Resolução CS nº 1/2020"}

    assert _conferir(alterar) == []


def test_regra_10_perfil_que_classifica_sem_efeito_esperado():
    def alterar(arquivo):
        del arquivo["verificacao"]["perfis"]["PON"]["clausula"]

    assert _regras(_conferir(alterar)) == {"regra 10"}


@pytest.fixture
def raiz_copiada(tmp_path):
    raiz = tmp_path / "modelos"
    shutil.copytree(sintetico.RAIZ, raiz)
    return raiz


def _caminho(raiz):
    return raiz / sintetico.CHAVE / "v1.json"


def test_regra_1_o_arquivo_alterado_nomeia_a_chave_e_a_versao(raiz_copiada):
    """SC-4206: mudar uma versão lançada sem lançar outra faz a suíte falhar."""
    caminho = _caminho(raiz_copiada)
    dados = json.loads(caminho.read_bytes())
    dados["trechos"][0]["motivo"] = "corrigido em silêncio"
    caminho.write_text(json.dumps(dados, ensure_ascii=False, sort_keys=True, indent=2) + "\n")

    problemas = sintetico.catalogo_sintetico(raiz=raiz_copiada).problemas()

    assert any(
        problema.startswith(f"{sintetico.CHAVE}, versão 1: regra 1") for problema in problemas
    ), problemas


def test_regra_2_o_resumo_do_conteudo_registrado():
    modelo = replace(
        sintetico.MODELO,
        versoes=(replace(sintetico.VERSAO, resumo_do_conteudo="0" * 64),),
    )
    problemas = sintetico.catalogo_sintetico(modelo).problemas()
    assert problemas == [
        f"{sintetico.CHAVE}, versão 1: regra 2: o resumo do conteúdo não é o registrado"
    ]


def test_regra_6_versao_registrada_sem_arquivo(raiz_copiada):
    _caminho(raiz_copiada).unlink()
    problemas = sintetico.catalogo_sintetico(raiz=raiz_copiada).problemas()
    assert any("regra 6" in problema for problema in problemas)


def test_regra_6_arquivo_sem_versao_no_registro(raiz_copiada):
    shutil.copy(_caminho(raiz_copiada), raiz_copiada / sintetico.CHAVE / "v2.json")
    problemas = sintetico.catalogo_sintetico(raiz=raiz_copiada).problemas()
    assert problemas == [f"{sintetico.CHAVE}, versão 2: o arquivo não está no registro"]


def test_regra_7_versao_sem_revisao_de_dominio():
    modelo = replace(
        sintetico.MODELO, versoes=(replace(sintetico.VERSAO, revisao_de_dominio=None),)
    )
    problemas = sintetico.catalogo_sintetico(modelo).problemas()
    assert any("regra 7" in problema for problema in problemas)


def test_a_chave_repetida_e_recusada():
    problemas = sintetico.catalogo_sintetico(sintetico.MODELO, sintetico.MODELO).problemas()
    assert f"{sintetico.CHAVE}: a chave se repete no catálogo" in problemas


def test_o_arquivo_que_nao_confere_nao_e_oferecido_e_vai_para_o_log(raiz_copiada, monkeypatch):
    """Research T-010: um arquivo corrompido no deploy não vira aplicação de conteúdo não revisto.

    O registro é lido do `logger` do módulo, e não do `caplog`: a configuração de log do projeto
    não propaga para a raiz.
    """
    caminho = _caminho(raiz_copiada)
    caminho.write_bytes(caminho.read_bytes() + b" ")
    registrados = []
    monkeypatch.setattr(
        catalogo.logger, "error", lambda mensagem, *args: registrados.append(mensagem % args)
    )

    ofertas = sintetico.catalogo_sintetico(raiz=raiz_copiada).ofertas

    assert ofertas == {}
    assert len(registrados) == 1
    assert "não confere com o resumo" in registrados[0]
    assert f"{sintetico.CHAVE}, versão 1" in registrados[0]


def test_o_modelo_retirado_deixa_de_ser_oferecido_e_continua_no_registro():
    retirado = replace(sintetico.MODELO, atual=None)
    catalogo_com_retirado = sintetico.catalogo_sintetico(retirado)
    assert catalogo_com_retirado.ofertas == {}
    assert catalogo_com_retirado.problemas() == []
    assert catalogo_com_retirado.modelo(sintetico.CHAVE).versao(1) is not None


def test_o_resumo_registrado_e_o_dos_bytes_do_arquivo():
    dados = _caminho(sintetico.RAIZ).read_bytes()
    assert hashlib.sha256(dados).hexdigest() == sintetico.VERSAO.resumo_do_arquivo


# ---- os itens a revisar -------------------------------------------------------------------------


def test_os_trechos_levam_a_etapa_do_elemento_e_os_anexos_esperados_vao_para_anexos():
    arquivo = sintetico.arquivo()
    itens = dominio.itens_a_revisar_da_referencia(
        arquivo["conteudo"], arquivo["trechos"], arquivo["anexos_esperados"]
    )
    trechos = [item for item in itens if item["categoria"] == "trechos"]
    assert {item["etapa"] for item in trechos} == {"conteudo", "perfis"}
    nome_do_curso = next(item for item in trechos if sintetico.NOME_DO_CURSO in item["rotulo"])
    assert "no nome do Perfil" in nome_do_curso["rotulo"]
    assert "exemplo a substituir" in nome_do_curso["rotulo"]
    anexos = [item["rotulo"] for item in itens if item["categoria"] == "anexos"]
    assert anexos == ["ANEXO II — Requerimento de atendimento especializado (a acrescentar)"]
    # O motivo é anotação de quem preparou o modelo, e não vai nem ao evento (FR-10451).
    assert not any("motivo" in item["rotulo"] for item in itens)


def test_os_grupos_dos_trechos_se_separam_por_etapa():
    arquivo = sintetico.arquivo()
    grupos = dominio.itens_por_categoria(
        dominio.itens_a_revisar_da_referencia(
            arquivo["conteudo"], arquivo["trechos"], arquivo["anexos_esperados"]
        )
    )
    dos_trechos = [grupo for grupo in grupos if grupo["chave"] == "trechos"]
    assert [(grupo["etapa"], grupo["rotulo"]) for grupo in dos_trechos] == [
        ("conteudo", "Trechos do edital de referência, na etapa Conteúdo"),
        ("perfis", "Trechos do edital de referência, na etapa Perfis de Vaga"),
    ]

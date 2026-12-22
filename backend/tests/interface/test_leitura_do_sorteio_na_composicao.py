"""O sorteio na etapa Classificação diz o que vai declarar (207).

A página, o fragmento que a acompanha e a porta dele. O conteúdo das leituras é provado sem banco em
`tests/unit/interface/test_leitura_do_sorteio.py`; aqui, onde cada uma aparece.
"""

import re
from html import unescape

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.processos.models import Edital
from tests.interface.conftest import identificar
from tests.interface.test_compor import PERFIL
from tests.interface.test_compor_classificacao import marco_form
from tests.interface.test_metodo_do_marco import METODO_COMUM_NO_FORMULARIO

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

COMUM = "edital-draw"
DO_MARCO = f"marco-{PERFIL}-0-draw"
POR_SORTEIO = {f"marco-{PERFIL}-0-orderProduction": "POR_SORTEIO"}
FRAGMENTO = "interface:fragmento-leitura-do-sorteio"


def _url(edital):
    return reverse("interface:compor-etapa", args=[edital.id, "classificacao"])


def _texto(html):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip()


def _lugar(corpo, identidade):
    """O texto de um lugar da leitura, na página ou na resposta do fragmento."""
    achado = re.search(
        rf'<(\w+)[^>]*(?:id="{identidade}"|hx-swap-oob="innerHTML:#{identidade}")[^>]*>(.*?)</\1>',
        corpo,
        re.S,
    )
    assert achado, identidade
    return _texto(achado.group(2))


def _gravado(client, edital, **campos):
    resposta = client.post(_url(edital), marco_form(**POR_SORTEIO, **campos))
    assert resposta.status_code == 302, resposta.content.decode()[:1500]
    return client.get(_url(edital)).content.decode()


def _pedir(client, edital, prefixo=COMUM, **campos):
    return client.get(reverse(FRAGMENTO), {"edital": str(edital.id), "prefixo": prefixo, **campos})


# --- A página -----------------------------------------------------------------------------------


def test_o_bloco_abre_vazio_dizendo_que_nada_foi_declarado(client, com_etapas):
    """Sem sorteio nenhum, o bloco abre; os sete campos das regras ficam a um clique (FR-11150)."""
    corpo = _gravado(client, com_etapas)

    assert re.search(r'open id="sorteio-do-edital"', corpo)
    assert _lugar(corpo, f"estado-{COMUM}") == "não declarado"
    assert _abertos(corpo) == {COMUM: False, DO_MARCO: True}


def _abertos(corpo):
    """Se os campos das regras vêm abertos, por sorteio."""
    return {
        prefixo: bool(
            re.search(rf'<details class="ajustar-regras" id="ajustar-{prefixo}" open', corpo)
        )
        for prefixo in (COMUM, DO_MARCO)
    }


def test_a_pagina_traz_as_partes_na_ordem_e_a_extracao_primeiro(client, com_etapas):
    """FR-11129, FR-11134: o bloco continua entre a tabela e os cartões (053, UX-127)."""
    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)

    ordem = [
        corpo.index(trecho)
        for trecho in (
            'id="visao-da-classificacao"',
            "Extração que define a ordem",
            "Regras do sorteio",
            "Ajustar campo a campo",
            "Como sairá no Edital",
            "O caminho do sorteio",
            'id="classificacao-perfis"',
        )
    ]
    assert ordem == sorted(ordem)
    assert _lugar(corpo, f"estado-{COMUM}").startswith("extração de ")
    assert "Data que vale:" in _lugar(corpo, f"data-{COMUM}")
    assert not _abertos(corpo)[COMUM]


def test_a_ajuda_e_visivel_no_bloco_do_edital_e_so_nele(client, com_etapas):
    """UX-2800, FR-11104: o dia em que a fonte extrai não é o dia em que a comissão sorteia."""
    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)

    assert re.search(rf'<span class="ajuda" id="ajuda-{COMUM}-occurrenceAt">', corpo)
    assert re.search(rf'<span class="oculto" id="ajuda-{DO_MARCO}-occurrenceAt">', corpo)
    cartao = corpo.split('id="classificacao-perfis"')[1]
    assert 'class="ajuda" id="ajuda-marco' not in cartao
    assert "não o do sorteio pela comissão" in _texto(corpo)


def test_a_data_que_vale_e_regiao_viva_ligada_ao_campo(client, com_etapas):
    """UX-2801: o anúncio é da linha, e o texto do Edital não é lido inteiro a cada mudança."""
    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)

    assert re.search(rf'id="data-{COMUM}" aria-live="polite"', corpo)
    assert re.search(rf'<input[^>]*id="{COMUM}-occurrenceAt"[^>]*data-{COMUM}"', corpo, re.S)
    assert not re.search(rf'id="documento-{COMUM}"[^>]*aria-live', corpo)


def test_o_campo_do_concurso_nao_traz_numero_para_copiar(client, com_etapas):
    """FR-11120: o exemplo era o 6115, já realizado."""
    corpo = _gravado(client, com_etapas)

    for campo in re.findall(r'<input[^>]*-occurrence"[^>]*>', corpo):
        assert "placeholder" not in campo
    assert "6115" not in corpo


def test_o_cartao_diz_qual_sorteio_usa_e_repete_o_estado(client, com_etapas):
    """FR-11132, FR-11112."""
    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)
    cartao = corpo.split('id="classificacao-perfis"')[1]

    uso = re.search(r"<p[^>]*data-usa-o-do-edital(.*?)</p>", cartao, re.S)
    assert " hidden" not in uso.group(0).split(">")[0]
    assert _lugar(corpo, f"estado-{COMUM}") in _texto(uso.group(0))
    assert "o substitui por inteiro" in _texto(uso.group(0))
    assert _lugar(corpo, f"estado-{DO_MARCO}") == "não tem: usa o deste Edital"


def test_a_frase_do_corte_aparece_junto_dos_campos_dele(client, com_etapas):
    """FR-11127."""
    base = f"marco-{PERFIL}-0"
    corpo = _gravado(
        client,
        com_etapas,
        **{
            f"{base}-cutTargetKind": "FIXED",
            f"{base}-cutTargetCount": "30",
            f"{base}-cutSurplusCount": "0",
            f"{base}-cutGovernedStage": "NONE",
            f"{base}-cutContinuation": "NONE",
        },
    )

    assert "Não serão chamadas pessoas além dessas." in _lugar(corpo, f"corte-{DO_MARCO}")


def test_somente_leitura_mostra_a_leitura_e_nao_pede_o_fragmento(client, com_etapas):
    """FR-11107."""
    _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)
    identificar(client, "bruno.homologador", ["homologador"])

    corpo = client.get(_url(com_etapas)).content.decode()

    assert "Data que vale:" in _lugar(corpo, f"data-{COMUM}")
    assert "fragmentos/leitura-do-sorteio" not in corpo


def test_o_como_preencher_explica_cada_campo_com_a_frase_dele(client, com_etapas):
    """FR-11133."""
    from processo_seletivo.editais.domain.nomes_do_sorteio import NOMES
    from processo_seletivo.interface.ajuda_do_sorteio import AJUDAS, completa

    corpo = _gravado(client, com_etapas)
    bloco = _texto(re.search(r'<details class="como-preencher">.*?</details>', corpo, re.S)[0])

    assert set(AJUDAS) == set(NOMES)
    # Inteira aqui e no cartão, onde é só para leitor de tela; no bloco do Edital, a frase.
    do_edital = corpo.split('id="sorteio-edital-draw"', 1)[1].split('id="caminho-edital-draw"')[0]
    for campo, (frase, _) in AJUDAS.items():
        assert f"{NOMES[campo]} {completa(campo)}" in bloco
        assert _texto(corpo).count(completa(campo)) >= 2, campo
        assert campo == "qualifyingStageId" or frase in _texto(do_edital), campo


def test_a_ajuda_a_vista_e_uma_frase_e_o_resto_fica_a_um_clique(client, com_etapas):
    """FR-11145: o que não cabe na frase está no detalhe ao lado e no "Como preencher"."""
    from processo_seletivo.interface.ajuda_do_sorteio import AJUDAS

    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)
    do_edital = corpo.split('id="sorteio-edital-draw"', 1)[1].split('id="caminho-edital-draw"')[0]
    a_vista = _texto(re.sub(r"<details.*?</details>", "", do_edital, flags=re.S))

    for campo in ("occurrenceAt", "occurrence"):
        frase, resto = AJUDAS[campo]
        assert frase in a_vista
        assert resto not in a_vista
    assert AJUDAS["occurrence"][1] in _texto(do_edital)


def test_a_previa_do_edital_vem_recolhida(client, com_etapas):
    """FR-11126, por decisão do usuário: abre quem quer conferir a redação."""
    corpo = _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)

    assert '<details class="frases-do-documento">' in corpo
    assert '<details class="frases-do-documento" open' not in corpo


# --- As regras usuais (FR-11150 a FR-11153) ------------------------------------------------------


def test_sem_regra_nenhuma_o_edital_recebe_a_sugestao_e_nada_vem_preenchido(client, com_etapas):
    """FR-11150: a sugestão se lê por inteiro, e os campos continuam vazios."""
    corpo = _gravado(client, com_etapas)
    regras = _lugar(corpo, f"regras-{COMUM}")

    assert "Regras usuais sugestão" in regras
    assert "A primeira extração da Loteria Federal" in regras
    assert "Servem quando a extração é a primeira depois do fim das inscrições" in regras
    assert re.search(rf'id="{COMUM}-derivation"[^>]*value=""', corpo)
    com_etapas.refresh_from_db()
    assert not com_etapas.metodo_de_sorteio_comum


def test_o_cartao_nao_oferece_a_sugestao(client, com_etapas):
    """FR-11150, FR-428: o sorteio próprio existe para divergir."""
    corpo = _gravado(client, com_etapas)

    assert corpo.count("data-usar-regras-usuais=") == 1
    assert "Regras usuais" not in corpo.split('id="classificacao-perfis"')[1]


def test_com_qualquer_regra_declarada_a_sugestao_some(client, com_etapas):
    """FR-11151: ela não concorre com o que alguém já escolheu, e diz só o que falta."""
    _gravado(client, com_etapas)
    pedido = _pedir(client, com_etapas, **{f"{COMUM}-source": "Loteria Federal"})
    corpo = pedido.content.decode()

    assert "data-usar-regras-usuais" not in corpo
    assert "Algoritmo do sorteio; Como o concurso é escolhido" in _texto(corpo)
    assert "Fonte dos números;" not in _texto(corpo).split("Falta:")[1].split(".")[0]


def test_somente_leitura_nao_recebe_a_sugestao(client, com_etapas):
    """FR-11152: quem não compõe não tem o que usar."""
    _gravado(client, com_etapas)
    identificar(client, "bruno.homologador", ["homologador"])

    corpo = client.get(_url(com_etapas)).content.decode()

    assert "data-usar-regras-usuais" not in corpo
    assert "data-desfazer-usuais" not in corpo
    assert _lugar(corpo, f"regras-{COMUM}") == "Nenhuma regra declarada."


def test_as_regras_usuais_enviadas_sao_gravadas_como_a_tela_as_mostrou(client, com_etapas):
    """FR-11153: os valores do botão, postos nos campos e salvos, são as regras oferecidas."""
    import json

    from processo_seletivo.editais.domain.regras_usuais_do_sorteio import REGRAS_USUAIS

    corpo = _gravado(client, com_etapas)
    valores = json.loads(unescape(re.search(r'data-valores="([^"]*)"', corpo)[1]))
    _gravado(client, com_etapas, **{f"{COMUM}-{campo}": v for campo, v in valores.items()})

    com_etapas.refresh_from_db()
    gravado = com_etapas.metodo_de_sorteio_comum
    assert {campo: gravado[campo] for campo in REGRAS_USUAIS} == REGRAS_USUAIS


def test_duas_datas_trazem_o_botao_que_resolve(client, com_etapas):
    """FR-11146: o digitado vale, e trocar pela data do Evento é um clique."""
    pagina = _gravado(client, com_etapas)
    evento = re.search(r'<optgroup.*?<option value="([^"]+)"', pagina, re.S)[1]
    datas = {f"{COMUM}-occurrenceAt": "2027-02-06T19:00", f"{COMUM}-occurrenceEvent": evento}

    corpo = _pedir(client, com_etapas, **datas).content.decode()
    so_o_evento = _pedir(client, com_etapas, **{**datas, f"{COMUM}-occurrenceAt": ""})

    assert "sábado, 06/02/2027, às 19h" in _lugar(corpo, f"data-{COMUM}")
    assert "não está sendo usado" in _lugar(corpo, f"data-{COMUM}")
    assert f'data-ficar-com-a-digitada="{COMUM}"' in corpo
    assert f'data-usar-a-data-do-evento="{COMUM}"' in corpo
    assert "data-usar-a-data-do-evento" not in so_o_evento.content.decode()


# --- O fragmento ----------------------------------------------------------------------------------


def test_o_fragmento_le_a_tela_e_nao_grava_nem_consulta_a_caixa(client, com_etapas, caixa):
    """FR-11103, FR-11114."""
    antes = (
        Edital.objects.get(id=com_etapas.id).metodo_de_sorteio_comum,
        RegistroAuditoria.objects.count(),
    )

    resposta = _pedir(
        client,
        com_etapas,
        **{f"{COMUM}-occurrenceAt": "2027-02-14T10:00", f"{COMUM}-source": "Loteria Federal"},
    )

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert not caixa.chamadas
    assert "domingo, 14/02/2027, às 10h" in _lugar(corpo, f"data-{COMUM}")
    assert _lugar(corpo, f"estado-{COMUM}") == "falta a extração"
    assert "Número do concurso" in _lugar(corpo, f"documento-{COMUM}")
    assert antes == (
        Edital.objects.get(id=com_etapas.id).metodo_de_sorteio_comum,
        RegistroAuditoria.objects.count(),
    )


def test_o_fragmento_do_marco_traz_o_corte_e_nao_o_caminho(client, com_etapas):
    corpo = _pedir(
        client,
        com_etapas,
        DO_MARCO,
        **{**marco_form(**POR_SORTEIO), f"{DO_MARCO}-occurrence": "6139"},
    ).content.decode()

    assert _lugar(corpo, f"estado-{DO_MARCO}") == "falta a extração"
    assert f"#corte-{DO_MARCO}" in corpo
    assert "#caminho-" not in corpo


def test_o_cartao_manda_so_o_que_a_leitura_le(client, com_etapas):
    """O pedido é GET, e o gunicorn recusa linha acima de 4.094 bytes: com o cartão inteiro, um
    sorteio próprio com dois critérios de desempate passava disso, e a leitura parava calada."""
    corpo = _gravado(client, com_etapas)
    marco = f"marco-{PERFIL}-0"
    campo = re.search(rf'<select[^>]*id="{marco}-cutTargetKind"[^>]*>', corpo).group(0)
    pedido = unescape(re.search(r'hx-include="([^"]*)"', campo).group(1))
    assert "fieldset" not in pedido
    assert f"[name='{marco}-id']" in pedido

    inteiro = marco_form(
        **POR_SORTEIO,
        **{
            f"{marco}-cutTargetKind": "FIXED",
            f"{marco}-cutTargetCount": "7",
            f"{DO_MARCO}-occurrence": "6139",
            f"{COMUM}-occurrence": "6140",
        },
    )
    lidos = ("-id", "-code", "-orderProduction")
    enviados = {
        nome: valor
        for nome, valor in inteiro.items()
        if nome.startswith((DO_MARCO, f"{marco}-cut", COMUM))
        or nome in {f"{marco}{fim}" for fim in lidos}
    }
    assert len(enviados) < len(inteiro)
    assert (
        _pedir(client, com_etapas, DO_MARCO, **enviados).content
        == _pedir(client, com_etapas, DO_MARCO, **inteiro).content
    )
    assert "7" in _lugar(
        _pedir(client, com_etapas, DO_MARCO, **enviados).content.decode(), f"corte-{DO_MARCO}"
    )


def test_o_sorteio_do_edital_apagado_na_tela_nao_volta_do_gravado(client, com_etapas):
    """O próprio só é "diferente do comum" se há comum **na tela**."""
    _gravado(client, com_etapas, **METODO_COMUM_NO_FORMULARIO)
    proprio = {
        nome.replace(COMUM, DO_MARCO): valor for nome, valor in METODO_COMUM_NO_FORMULARIO.items()
    } | {f"{DO_MARCO}-derivation": "Outra escolha."}
    dados = marco_form(**POR_SORTEIO, **proprio)

    com = _pedir(client, com_etapas, DO_MARCO, **dados, **METODO_COMUM_NO_FORMULARIO)
    sem = _pedir(client, com_etapas, DO_MARCO, **dados)

    assert "diferente" in _lugar(com.content.decode(), f"documento-{DO_MARCO}")
    assert "diferente" not in _lugar(sem.content.decode(), f"documento-{DO_MARCO}")


@pytest.mark.parametrize("prefixo", ["", "edital", "marco-x-draw", "edital-draw<script>"])
def test_prefixo_de_outro_formato_nao_existe(client, com_etapas, prefixo):
    assert _pedir(client, com_etapas, prefixo).status_code == 404


def test_a_porta_e_a_da_composicao(client, com_etapas):
    """Sem permissão de compor, 403; Edital que não existe, 404."""
    inexistente = {"edital": "00000000-0000-4000-8000-000000000000", "prefixo": COMUM}
    assert client.get(reverse(FRAGMENTO), inexistente).status_code == 404

    identificar(client, "bruno.homologador", ["homologador"])
    assert _pedir(client, com_etapas).status_code == 403


def test_a_opcao_do_evento_traz_o_dia_da_semana(client, com_etapas):
    """207, FR-11157: um domingo se vê antes de escolher, e não só depois."""
    corpo = _gravado(client, com_etapas)
    lista = corpo.split(f'id="{COMUM}-occurrenceEvent"', 1)[1].split("</select>", 1)[0]
    eventos = re.findall(r"<option[^>]*>([^<]* — [^<]*)</option>", lista)
    assert eventos
    for rotulo in eventos:
        assert re.search(
            r" — (segunda|terça|quarta|quinta|sexta)-feira, \d|— (sábado|domingo), \d", rotulo
        ), rotulo


def test_com_o_numero_em_branco_a_tela_oferece_o_ultimo_concurso(client, com_etapas):
    """207, FR-11154: dito no bloco do Edital, e não no cartão, que se repete (030, FR-428)."""
    corpo = _gravado(client, com_etapas)
    assert "Deixe em branco e confira" in _lugar(corpo, f"conferencia-do-concurso-{COMUM}")
    assert _lugar(corpo, f"conferencia-do-concurso-{DO_MARCO}") == ""

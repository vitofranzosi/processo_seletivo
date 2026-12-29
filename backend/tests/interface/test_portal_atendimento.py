"""A página da convocação diz o que fazer em toda situação, e as outras concordam (214)."""

import re
from collections import Counter
from datetime import timedelta
from uuid import uuid4

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.domain import o_que_fazer
from processo_seletivo.portal import atendimento, obrigacoes, situacao, views
from processo_seletivo.processos.models import Edital
from tests.fixtures import jornada_do_convocado as jornada
from tests.interface.test_portal_documentos_da_convocacao import entrar_como

pytestmark = pytest.mark.django_db(transaction=True)
ADVERTENCIA = situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def abrir(client, cenario, tela):
    with cenario.relogio():
        entrar_como(client, cenario.pessoa)
        argumentos = [] if tela == "inscricoes" else [cenario.pessoa.id]
        resposta = client.get(reverse(f"portal:{tela}", args=argumentos))
    assert resposta.status_code == 200
    return re.search(r"<main[^>]*>(.*)</main>", resposta.content.decode(), re.S).group(1)


def texto(pagina):
    return " ".join(re.sub(r"<[^>]+>", " ", pagina).split())


def secao(pagina, marca):
    return pagina.split(marca, 1)[1].split("</section>", 1)[0]


def test_vencida_sem_canal_nao_manda_falar_com_o_atendimento(client, fx, sem_contato_declarado):
    """FR-6416 da `156`: sem dizer qual, a frase não ajuda; com o canal, ela o diz."""
    from processo_seletivo.portal.obrigacoes import frase_do_atendimento

    assert frase_do_atendimento("") == ""
    assert frase_do_atendimento("selecao@exemplo.test").endswith(": selecao@exemplo.test.")
    pagina = abrir(client, jornada.montar("G", fx), "convocacao")
    assert "fale com o atendimento" not in pagina.split('class="desistencia"')[0]


def test_externo_diz_o_que_o_gps_sabe_e_mostra_o_edital(client, fx, sem_contato_declarado):
    """M-01, FR-11801, FR-11803 e FR-11804: era "siga as instruções", e o único botão, desistir.

    Sem canal cadastrado, o caminho é o Edital (FR-11820).
    """
    pagina = abrir(client, jornada.montar("externo", fx), "convocacao")
    fazer = secao(pagina, 'class="o-que-fazer"')

    assert o_que_fazer.SEM_PEDIDO in texto(fazer) and atendimento.VER_O_EDITAL in fazer
    assert 'class="principal"' not in fazer, "o trecho está na tela; o Edital inteiro é link"
    assert atendimento.DUVIDA not in fazer, "sem canal, não há com quem falar"
    assert fazer.index("Como será a matrícula?") < fazer.index("Como será a convocação?")
    assert "O que o Edital diz em «Como será a matrícula?»" in fazer
    assert "O que o Edital diz em «Como será a convocação?»" in fazer
    assert "Menores de idade comparecem com o responsável legal." in fazer
    assert texto(pagina).count(ADVERTENCIA) == 1
    assert "Siga as instruções" not in pagina
    assert atendimento.FORA_DO_GPS_NAO_APARECE in secao(pagina, 'id="onde-voce-esta"')


def test_o_trecho_do_edital_sai_escapado(client, fx, monkeypatch):
    """O texto é do Edital, e não marcação: nada dele vira HTML."""
    monkeypatch.setattr(jornada, "MATRICULA_NO_EDITAL", "Leve <script>x</script> & o RG.")
    pagina = abrir(client, jornada.montar("externo", fx), "convocacao")
    assert "&lt;script&gt;x&lt;/script&gt; &amp; o RG." in pagina


def test_externo_vencido_nao_manda_atender(client, fx):
    """M-02, FR-11808."""
    cenario = jornada.montar("externo-vencido", fx)
    pagina = abrir(client, cenario, "convocacao")
    fazer = texto(secao(pagina, 'class="o-que-fazer encerrado"'))
    assert obrigacoes.NUCLEO_DO_PRAZO in fazer and atendimento.SE_ATENDEU_FORA in fazer
    assert "enviou" not in fazer and "Siga" not in fazer
    assert "trecho-do-edital" not in pagina and ADVERTENCIA not in pagina
    assert 'class="principal"' not in pagina


def test_externo_aceito_diz_o_que_vem_depois(client, fx):
    """M-03, FR-11809; 241, FR-14300 a FR-14306."""
    cenario = jornada.montar("externo-aceito", fx)
    for tela in ("convocacao", "acompanhamento"):
        lido = texto(abrir(client, cenario, tela))
        assert atendimento.NADA_MAIS_POR_AQUI in lido, tela
        assert "Vaga confirmada" in lido and "Vaga aceita" not in lido, tela
    pagina = abrir(client, cenario, "convocacao")
    lido = texto(pagina)
    assert "painel-da-convocacao" in pagina and pagina.count("<h1") == 1
    assert "! Sua vaga está confirmada." in lido and "Parabéns, " in lido
    assert atendimento.LEIA_O_EDITAL in lido and atendimento.FICOU_COM_DUVIDA in lido
    # FR-14303: a ressalva fica com os dados do ato, longe dos próximos passos.
    ressalva = "A confirmação da vaga não substitui a matrícula"
    assert ressalva in texto(pagina.split('id="sobre-esta-convocacao"')[1])
    assert ressalva not in texto(secao(pagina, 'class="o-que-fazer'))
    assert cenario.pessoa.protocolo in lido
    assert "Nada pendente" in lido and atendimento.SEM_REGISTRO not in lido


def _com_evento(monkeypatch, dias):
    """O Cronograma do Edital com um Evento a `dias` de hoje, sem outra Retificação."""
    original = views.leitura.cronograma
    quando = timezone.now() + timedelta(days=dias)
    evento = {"id": str(uuid4()), "order": 99, "description": "Início das aulas"}
    evento |= {"status": "PLANEJADO", "startAt": quando.isoformat(), "endAt": None}

    def cronograma(conteudo, agora, **kwargs):
        conteudo = {**conteudo, "schedule": [*(conteudo.get("schedule") or []), evento]}
        return original(conteudo, agora, **kwargs)

    monkeypatch.setattr(views.leitura, "cronograma", cronograma)
    return quando


@pytest.mark.parametrize(("dias", "aparece"), [(20, True), (-20, False)])
def test_a_vaga_confirmada_mostra_so_as_datas_por_vir(client, fx, monkeypatch, dias, aparece):
    """241, FR-14305."""
    cenario = jornada.montar("externo-aceito", fx)
    quando = _com_evento(monkeypatch, dias)
    lido = texto(abrir(client, cenario, "convocacao"))
    data = timezone.localtime(quando).strftime("%d/%m/%Y")
    assert (f"Início das aulas {data}" in lido) is aparece


def test_com_o_edital_encerrado_nenhuma_data_se_anuncia(client, fx, monkeypatch):
    """241, FR-14305: como no Cronograma."""
    cenario = jornada.montar("externo-aceito", fx)
    _com_evento(monkeypatch, 20)
    Edital.objects.filter(pk=cenario.edital.pk).update(status=Edital.Status.ENCERRADO)
    lido = texto(abrir(client, cenario, "convocacao"))
    assert "Sua vaga está confirmada" in lido and "Próximas datas" not in lido


def test_antes_do_resultado_nenhuma_data_disputa_com_a_da_convocacao(client, fx, monkeypatch):
    cenario = jornada.montar("externo", fx)
    _com_evento(monkeypatch, 20)
    assert "Próximas datas" not in texto(abrir(client, cenario, "convocacao"))


def test_processo_encerrado_as_tres_telas_nao_chamam_a_atender(client, fx):
    """M-22, FR-11812: a lista ainda mostrava um prazo que ninguém mais registra."""
    cenario = jornada.montar("externo-encerrado", fx)
    for tela in ("convocacao", "acompanhamento"):
        lido = texto(abrir(client, cenario, tela))
        assert "Este Processo Seletivo foi encerrado, e o portal não recebe mais envios." in lido
        assert ADVERTENCIA not in lido and "Prazo desta convocação" not in lido
    lista = abrir(client, cenario, "inscricoes")
    assert "prazo-do-cartao" not in lista and "Convocação aberta" not in lista


def test_vencida_o_acompanhamento_diz_com_quem_falar(client, fx):
    """FR-3748 da `118`: também sem documento pedido."""
    lido = texto(abrir(client, jornada.montar("externo-vencido", fx), "acompanhamento"))
    assert "Se não conseguiu atender, fale com o atendimento." in lido


def test_so_opcional_vencida_nao_mostra_resumo_vazio(client, fx):
    cenario = jornada.montar("so-facultativo", fx)
    cenario.adiantar = jornada.CINCO_DIAS * 2
    pagina = abrir(client, cenario, "convocacao")
    assert "O prazo desta convocação terminou" in pagina
    assert "resumo-da-convocacao" not in pagina


@pytest.mark.parametrize(
    "letra",
    ["externo", "externo-vencido", "externo-encerrado", "B", "B2", "G0", "M0", "C1", "E", "H"],
)
def test_a_pagina_e_o_acompanhamento_dizem_a_mesma_obrigacao(client, fx, letra):
    """CA-F1, FR-11812, FR-11821: a mesma ação, com o mesmo nome, e a mesma advertência."""
    cenario = jornada.montar(letra, fx)
    pagina = texto(abrir(client, cenario, "convocacao"))
    acompanhamento = texto(
        secao(abrir(client, cenario, "acompanhamento"), 'class="situacao-da-inscricao"')
    )
    titulo = re.search(
        r'<h2 id="o-que-fazer-titulo">(.*?)</h2>', abrir(client, cenario, "convocacao"), re.S
    ).group(1)
    assert f"O que fazer {texto(titulo)}" in acompanhamento
    assert (ADVERTENCIA in pagina) == (ADVERTENCIA in acompanhamento)


@pytest.mark.parametrize("letra", list(jornada.CENARIOS))
def test_em_toda_situacao_ha_o_que_fazer_e_os_passos(client, fx, letra):
    """FR-11800, FR-11805, FR-11811, em todo cenário da jornada."""
    pagina = abrir(client, jornada.montar(letra, fx), "convocacao")
    marcas = [
        'id="titulo-da-chamada"',
        'class="motivo-da-chamada"',
        'id="o-que-fazer-titulo"',
        'id="onde-voce-esta"',
        'id="sobre-esta-convocacao"',
        "volta-da-convocacao",
    ]
    posicoes = [pagina.index(marca) for marca in marcas]
    assert posicoes == sorted(posicoes)
    assert pagina.count("<h1") == 1
    assert pagina.count('class="acao-da-chamada"') <= 1
    fazer = secao(pagina, 'class="o-que-fazer')
    assert "<a " in fazer, "sempre há um caminho que não é desistir"
    passos = secao(pagina, 'id="onde-voce-esta"')
    assert passos.count("<li") == passos.count('class="estado"') == 4
    assert passos.count('aria-current="step"') == (0 if letra in FECHADOS else 1)
    assert "atendimento institucional" not in pagina.split('class="desistencia"')[0]
    assert not re.search(r"\bGPS\b", texto(pagina)), "o candidato não sabe o que é (FR-11823)"


def test_orientada_diz_onde_quando_e_o_que_levar(client, fx):
    """M-04, FR-11876 e FR-11880: o texto da comissão, escapado, com o endereço em link."""
    cenario = jornada.montar("orientada", fx)
    pagina = abrir(client, cenario, "convocacao")
    fazer = secao(pagina, 'class="o-que-fazer"')
    assert jornada.PRESENCIAL.o_que_fazer in fazer.split("</h2>")[0]
    for rotulo in ("Quando", "Onde", "O que levar", "Outras instruções"):
        assert f"<dt>{rotulo}</dt>" in fazer
    assert "Atendimento: das 9h às 12h." in fazer and jornada.PRESENCIAL.local in fazer
    assert '<a href="https://www.ifes.edu.br/cefor" rel="noopener noreferrer">' in fazer
    assert '<details class="trecho-do-edital">' in fazer, "recolhido: quem responde é a comissão"
    assert texto(pagina).count(ADVERTENCIA) == 1
    acompanhamento = texto(abrir(client, cenario, "acompanhamento"))
    assert jornada.PRESENCIAL.o_que_fazer in acompanhamento
    assert situacao.VER_COMO_ATENDER in acompanhamento and ADVERTENCIA in acompanhamento


def test_o_texto_da_comissao_sai_escapado(client, fx, monkeypatch):
    from dataclasses import replace

    hostil = '<script>x</script> javascript:alert(1) https://a.test/"onclick="x'
    monkeypatch.setattr(jornada, "PRESENCIAL", replace(jornada.PRESENCIAL, o_que_levar=hostil))
    pagina = abrir(client, jornada.montar("orientada", fx), "convocacao")
    assert "<script>x" not in pagina and "&lt;script&gt;x&lt;/script&gt; javascript:alert" in pagina
    assert 'href="https://a.test/" rel=' in pagina and 'onclick="' not in pagina


def test_com_documentos_a_orientacao_vem_depois_da_tarefa(client, fx):
    """M-15, FR-11802, FR-11883."""
    pagina = abrir(client, jornada.montar("orientada-docs", fx), "convocacao")
    fazer = secao(pagina, 'class="o-que-fazer"')
    marcas = [
        "Enviar 4 documentos",
        'class="principal"',
        atendimento.ALEM_DO_ENVIO,
        "<dt>Onde</dt>",
    ]
    assert [fazer.index(m) for m in marcas] == sorted(fazer.index(m) for m in marcas)


@pytest.mark.parametrize("letra", ["nada-a-fazer", "nada-a-fazer-vencida"])
def test_nada_a_fazer_nao_pede_nem_adverte(client, fx, letra):
    """M-24, M-25, FR-11881: sem ação, consequência nem prazo em destaque, nas duas telas."""
    cenario = jornada.montar(letra, fx)
    pagina = abrir(client, cenario, "convocacao")
    fazer = secao(pagina, 'class="o-que-fazer nada-a-fazer"')
    assert "Você não precisa fazer nada" in fazer and 'class="principal"' not in pagina
    assert ADVERTENCIA not in pagina and "cartao-do-prazo" not in pagina
    acompanhamento = texto(abrir(client, cenario, "acompanhamento"))
    assert "Você não precisa fazer nada" in acompanhamento
    assert ADVERTENCIA not in acompanhamento and "Prazo desta convocação" not in acompanhamento


FECHADOS = {"M", "M0", "externo-encerrado"}


def test_o_contato_e_link_quando_ha_canal(client, fx):
    """FR-6415 da `156`."""
    cenario = jornada.montar("externo", fx)
    acompanhamento = texto(abrir(client, cenario, "acompanhamento"))
    assert o_que_fazer.VER_NO_EDITAL in acompanhamento
    assert situacao.VER_O_TRECHO in acompanhamento
    assert o_que_fazer.LEIA_O_TRECHO not in acompanhamento, "ali não há trecho abaixo"
    pagina = abrir(client, cenario, "convocacao")
    fazer = secao(pagina, 'class="o-que-fazer"')
    assert o_que_fazer.VER_NO_EDITAL in fazer and o_que_fazer.PERGUNTAR not in fazer
    duvida = f'{atendimento.DUVIDA} <a href="mailto:selecao@exemplo.test">'
    ordem = [o_que_fazer.LEIA_O_TRECHO, "Como será a matrícula?", duvida, atendimento.VER_O_EDITAL]
    assert [fazer.index(marca) for marca in ordem] == sorted(fazer.index(marca) for marca in ordem)
    assert o_que_fazer.ao_perguntar(cenario.pessoa.protocolo) in fazer, "o protocolo, escrito"
    assert 'class="principal"' not in fazer


@pytest.mark.parametrize("tela", ["convocacao", "acompanhamento"])
def test_nenhuma_consulta_se_repete_por_documento(client, fx, tela):
    """FR-11815, SC-5606: com quatro documentos pedidos, nenhuma consulta se repete quatro vezes."""
    cenario = jornada.montar("C1", fx)
    abrir(client, cenario, tela)
    with CaptureQueriesContext(connection) as capturadas:
        abrir(client, cenario, tela)
    formas = Counter(re.sub(r"'[^']*'|\d+", "?", c["sql"]) for c in capturadas)
    assert [forma for forma, vezes in formas.items() if vezes >= 4] == []

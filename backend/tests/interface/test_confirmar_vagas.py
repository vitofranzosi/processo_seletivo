"""A página que confirma vagas em lote (251): o que diz, o que não grava e o que recusa."""

import re
from datetime import timedelta
from html import unescape
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.confirmar_vagas import ARQUIVO, CONDICAO, IDENTIFICACAO, QUITACAO, Turma
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar
from tests.interface.test_portal_documentos_da_convocacao import entrar_como

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, seletor_ligado):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def endereco(turma, rota="confirmar-vagas-em-lote"):
    return reverse(f"interface:{rota}", args=[turma.edital.id, MARCO])


def ler(resposta):
    return re.sub(r"\s+", " ", unescape(resposta.content.decode()))


def caixas(pagina, nome):
    """`{valor: marcada}` das caixas de um dos dois grupos."""
    achadas = re.findall(
        rf'<input type="checkbox"[^>]*name="{nome}" value="([^"]+)"([^>]*)>', pagina
    )
    return {valor: " checked" in resto for valor, resto in achadas}


def pedido(pagina, **mais):
    """O que o navegador enviaria: os campos ocultos do painel e as caixas marcadas."""
    painel = pagina.split('id="confirmar-vagas"')[1].split("</form>")[0]
    dados = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', painel))
    for nome in ("encerrada", "no_prazo"):
        dados[nome] = [valor for valor, marcada in caixas(pagina, nome).items() if marcada]
    return {**dados, "etapa": "confirmar", **mais}


def test_as_cinco_do_relato_do_quadro_ao_portal(client, fx):
    """SC-8500, FR-15530, FR-15512: todas no prazo. O quadro as põe à frente, a página pede a
    ciência, e o ato confirma as cinco."""
    turma = Turma(fx, 5, prefixo="tela-251").aprontar()
    identificar(client, "carlos", ["gestor"])

    quadro = ler(client.get(endereco(turma, "convocacao")))
    assert "Prontas para confirmação</h3>" in quadro
    assert "<strong>5 pessoas já tiveram tudo conferido.</strong>" in quadro
    assert "Conferir confirmações" in quadro and "Confirmar 5 vagas" in quadro
    assert "Quem não enviou" not in quadro

    sessao = dict(client.session)
    pagina = ler(client.get(endereco(turma)))
    assert dict(client.session) == sessao, "ler não grava nada"
    assert "<h1>Confirmar vagas em lote</h1>" in pagina
    assert "Em curso para todas" in pagina and not caixas(pagina, "encerrada")
    assert list(caixas(pagina, "no_prazo").values()) == [True] * 5
    assert "Sei disso, e quero confirmar antes do fim do prazo." in pagina
    assert "Vaga confirmada. A comissão confirmou a sua vaga em" in pagina
    assert "ele não passa por conferência no GPS" in pagina

    sem_ciencia = client.post(endereco(turma), pedido(pagina))
    assert sem_ciencia.status_code == 422 and not DesfechoDaConvocacao.objects.exists()

    volta = client.post(endereco(turma), pedido(pagina, incluir_no_prazo="1"))
    depois = ler(client.get(volta["Location"]))
    assert "5 vagas confirmadas." in depois
    assert DesfechoDaConvocacao.objects.filter(especie=nomes.ACEITE).count() == 5

    entrar_como(client, turma.pessoas[0])
    portal = client.get(reverse("portal:convocacao", args=[turma.pessoas[0].id]))
    assert "Sua vaga está confirmada" in ler(portal)


def test_com_prazos_misturados_so_os_encerrados_entram_sem_a_opcao(client, fx):
    """US2, FR-15512."""
    turma = Turma(fx, 3, prefixo="misto-251").aprontar()
    # Só duas vencem: o prazo é do ato, e um cenário com três atos mediria outra coisa.
    vencer([c.id for c in turma.chamadas[:2]])
    identificar(client, "carlos", ["gestor"])

    pagina = ler(client.get(endereco(turma)))
    assert "2 encerrados, 1 em curso" in pagina
    assert len(caixas(pagina, "encerrada")) == 2 and len(caixas(pagina, "no_prazo")) == 1
    assert "Incluir também a pessoa que ainda está no prazo." in pagina

    client.post(endereco(turma), pedido(pagina))
    assert DesfechoDaConvocacao.objects.count() == 2
    assert not DesfechoDaConvocacao.objects.filter(convocacao=turma.chamadas[2]).exists()


def vencer(ids):
    """O prazo destas passou. Por baixo do gatilho: a convocação não se altera."""
    from django.db import connection, transaction

    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {Convocacao._meta.db_table} SET vencimento = %s WHERE id = ANY(%s)",
            [timezone.now() - timedelta(minutes=1), ids],
        )


def test_os_nao_aplicaveis_vem_com_a_condicao_e_o_motivo(client, fx):
    """FR-15513."""
    turma = Turma(fx, 2, com_condicional=True, prefixo="na-tela-251")
    for n, resultado, extra in ((0, "NAO_SE_APLICA", {"motivo": "Mulher."}), (1, "CONFORME", {})):
        turma.enviar(n, ARQUIVO, IDENTIFICACAO, *([QUITACAO] if n else []))
        turma.conferir(n, ARQUIVO)
        turma.conferir(n, IDENTIFICACAO)
        turma.conferir(n, QUITACAO, resultado, **extra)
    identificar(client, "carlos", ["gestor"])

    pagina = ler(client.get(endereco(turma)))

    trecho = pagina.split('class="nao-se-aplicam"')[1].split("</section>")[0]
    assert "Quitação militar" in trecho and CONDICAO in trecho and "Mulher." in trecho
    assert turma.pessoas[0].nome in trecho and turma.pessoas[1].nome not in trecho
    assert pagina.count("Recolhido em “Fundamento do registro”: 1 pessoa") == 2


def test_a_recusa_volta_com_a_escolha_e_quem_chegou_sem_marca(client, fx):
    """FR-15515, FR-15520."""
    turma = Turma(fx, 4, prefixo="volta-251").aprontar(0, 1, 2)
    identificar(client, "carlos", ["gestor"])
    pagina = ler(client.get(endereco(turma)))
    turma.conferir(
        1, IDENTIFICACAO, "PENDENTE", motivo="Falta o verso.", motivo_da_substituicao="Reli."
    )
    turma.aprontar(3)

    resposta = client.post(endereco(turma), pedido(pagina, incluir_no_prazo="1", avisar="1"))

    volta = ler(resposta)
    assert resposta.status_code == 409 and "Nada foi registrado." in volta
    assert turma.pessoas[1].nome in volta
    marcadas = {v.partition(":")[0]: m for v, m in caixas(volta, "no_prazo").items()}
    assert marcadas == {
        str(turma.chamadas[0].id): True,
        str(turma.chamadas[2].id): True,
        str(turma.chamadas[3].id): False,
    }
    assert re.search(r'name="incluir_no_prazo" value="1" checked', volta)
    client.post(endereco(turma), pedido(volta, incluir_no_prazo="1"))
    assert DesfechoDaConvocacao.objects.count() == 2


def test_o_complemento_digitado_e_mostrado_antes_de_valer(client, fx):
    """FR-15525."""
    turma = Turma(fx, 1, prefixo="frase-251").aprontar()
    identificar(client, "carlos", ["gestor"])
    pagina = ler(client.get(endereco(turma)))

    resposta = client.post(
        endereco(turma), pedido(pagina, incluir_no_prazo="1", complemento="Processo 23147.")
    )

    assert resposta.status_code == 422 and not DesfechoDaConvocacao.objects.exists()
    volta = ler(resposta)
    assert "O texto mudou." in volta and "Complemento: Processo 23147." in volta
    client.post(endereco(turma), pedido(volta, incluir_no_prazo="1", complemento="Processo 23147."))
    assert DesfechoDaConvocacao.objects.get().fundamento.endswith("Processo 23147.")


def test_o_duplo_clique_confirma_uma_vez(client, fx):
    turma = Turma(fx, 1, prefixo="duplo-251").aprontar()
    identificar(client, "carlos", ["gestor"])
    dados = pedido(ler(client.get(endereco(turma))), incluir_no_prazo="1")

    primeira, segunda = (client.post(endereco(turma), dados) for _ in range(2))

    assert primeira.status_code == segunda.status_code == 302
    assert DesfechoDaConvocacao.objects.count() == 1


def test_sem_ninguem_pronto_e_com_o_processo_encerrado_nao_ha_botao(client, fx):
    turma = Turma(fx, 1, prefixo="fim-251")
    identificar(client, "carlos", ["gestor"])
    vazia = client.get(endereco(turma))
    assert vazia.status_code == 302
    assert "Ninguém está pronto para confirmação nesta lista." in ler(client.get(vazia["Location"]))

    turma.aprontar()
    jornada.encerrar_o_processo(turma.edital)
    encerrado = client.get(endereco(turma))
    assert encerrado.status_code >= 400 and "data-botao" not in ler(encerrado)


def test_quem_so_le_ve_o_grupo_e_nao_o_ato(client, fx):
    turma = Turma(fx, 1, prefixo="auditoria-251").aprontar()
    identificar(client, "ana", ["auditor"])

    assert "Conferir confirmações" not in ler(client.get(endereco(turma, "convocacao")))
    assert client.get(endereco(turma)).status_code in (403, 404)


def test_a_atividade_o_indice_e_o_quadro_contam_as_mesmas(client, fx):
    """FR-15503: antes, a atividade prometia uma tarefa e abria cinco."""
    turma = Turma(fx, 3, prefixo="conta-251").aprontar(0, 1)
    identificar(client, "carlos", ["gestor"])

    tela = ler(client.get(endereco(turma, "convocacao")))
    centro = ler(client.get(reverse("interface:detalhe", args=[turma.edital.id])))

    assert "Confirmar 2 vagas" in tela and "2 vagas prontas para confirmação." in tela
    assert re.search(r"<strong>2</strong> <span class=\"titulo-do-grupo\">Prontas para conf", tela)
    assert re.search(r"<strong>1</strong> <span class=\"titulo-do-grupo\">Prazo em curso", tela)
    assert "Confirmar 2 vagas" in centro
    with mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=6)):
        depois = ler(client.get(endereco(turma, "convocacao")))
    assert re.search(r"<strong>2</strong> <span class=\"titulo-do-grupo\">Prontas para c", depois)

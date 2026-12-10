"""A jornada de partir de um arquivo de configuração, pela tela (183; FR-8500, FR-8501, FR-8535 a
FR-8540, FR-8552, FR-8555, FR-8557, FR-8560; UX-1050 a UX-1055, UX-1058).

O canal é o de quem elabora, e os papéis ficam separados como no reaproveitamento: quem cria o
Processo é o Gestor (aqui, pela fixture), quem importa é o Elaborador.
"""

import base64
import io
import json
import re
import zipfile

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.importacao import OPERACAO
from processo_seletivo.editais.importacao import ESQUEMA
from processo_seletivo.editais.models.perfis import PerfilVaga
from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.importacao.conftest import conteudo, decisoes_completas, novo_edital
from tests.interface.conftest import identificar
from tests.unit.editais.importacao.base import AUSENTE, arquivo_minimo, em_bytes

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("seletor_ligado")]


@pytest.fixture
def criador():
    return ator_institucional("ana.gestora", "processo:criar", "edital:criar")


@pytest.fixture
def elaborador():
    return ator_institucional("bruno", "edital:elaborar", "edital:submeter")


@pytest.fixture
def edital(criador):
    return novo_edital(criador)


def composicao(edital, etapa="identificacao"):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


def importar_url(edital):
    return reverse("interface:importar", args=[edital.id])


def enviar(client, edital, conteudo_bytes, nome="edital.json", **extras):
    arquivo = io.BytesIO(conteudo_bytes)
    arquivo.name = nome
    return client.post(importar_url(edital), {"arquivo": arquivo, **extras})


def campos_ocultos(html, formulario_acao):
    """Os campos do formulário que posta para `formulario_acao`, como o navegador os enviaria."""
    bloco = html.split(f'action="{formulario_acao}"', 1)[1].split("</form>", 1)[0]
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', bloco))


def confirmar(client, edital, resposta_da_conferencia, **troca):
    url = reverse("interface:importar-confirmar", args=[edital.id])
    campos = campos_ocultos(resposta_da_conferencia.content.decode(), url)
    campos.update(troca)
    return client.post(url, campos)


# ---- disponibilidade (FR-8500, FR-8501, UX-1050) ------------------------------------------------


def test_o_cartao_oferece_os_tres_pontos_de_partida_no_rascunho_vazio(client, edital):
    identificar(client, "bruno", ["elaborador"])
    corpo = client.get(composicao(edital)).content.decode()
    assert "Como começar este Edital" in corpo and "Compor do zero" in corpo
    assert importar_url(edital) in corpo
    assert reverse("interface:reaproveitar", args=[edital.id]) in corpo
    assert reverse("interface:arquivo-de-configuracao") in corpo


def test_sem_permissao_de_elaborar_nao_ha_cartao_nem_rota(client, edital):
    identificar(client, "hugo", ["homologador"])
    assert importar_url(edital) not in client.get(composicao(edital)).content.decode()
    assert client.get(importar_url(edital)).status_code == 404


def test_rascunho_cheio_nao_oferece_e_a_rota_responde_404(client, edital, elaborador):
    from tests.importacao.conftest import importar

    importar(edital, elaborador, conteudo("e76"))
    identificar(client, "bruno", ["elaborador"])
    assert importar_url(edital) not in client.get(composicao(edital)).content.decode()
    assert client.get(importar_url(edital)).status_code == 404


def test_fora_da_elaboracao_404(client, edital):
    Edital.objects.filter(pk=edital.pk).update(status=Edital.Status.EM_REVISAO)
    identificar(client, "bruno", ["elaborador"])
    assert client.get(importar_url(edital)).status_code == 404


def test_outro_escopo_404_mesmo_com_todas_as_capacidades(client, edital):
    identificar(client, "bruno", ["elaborador", "gestor"], escopo="outra-unidade")
    assert client.get(importar_url(edital)).status_code == 404


def test_sem_identidade_pede_identificacao(client, edital):
    resposta = client.get(importar_url(edital))
    assert resposta.status_code == 302 and "identificar" in resposta["Location"]


# ---- escolher e conferir (UX-1051 a UX-1054, UX-1058) -------------------------------------------


def test_a_tela_de_importar_diz_formato_e_limite(client, edital):
    identificar(client, "bruno", ["elaborador"])
    corpo = client.get(importar_url(edital)).content.decode()
    assert 'type="file"' in corpo and "até 1 MiB" in corpo and "Conferir o arquivo" in corpo


def test_sem_arquivo(client, edital):
    identificar(client, "bruno", ["elaborador"])
    resposta = client.post(importar_url(edital), {})
    assert resposta.status_code == 422
    assert "Escolha o arquivo de configuração" in resposta.content.decode()


def test_arquivo_grande_demais_e_recusado_antes_de_ler(client, edital, settings):
    settings.EDITAL_IMPORTACAO_LIMITE_BYTES = 1024
    identificar(client, "bruno", ["elaborador"])
    resposta = enviar(client, edital, b"x" * 4096)
    assert resposta.status_code == 422 and "passa de" in resposta.content.decode()


def test_arquivo_invalido_nao_pode_ser_importado(client, edital):
    identificar(client, "bruno", ["elaborador"])
    doc = arquivo_minimo()
    doc["perfis"][0]["publicar_automaticamente"] = True
    resposta = enviar(client, edital, em_bytes(doc))
    corpo = resposta.content.decode()
    assert resposta.status_code == 422
    assert "Este arquivo não pode ser importado" in corpo
    assert "«publicar_automaticamente» não faz parte do formato" in corpo
    assert "Importar para o rascunho" not in corpo


def test_recusa_do_dominio_aparece_com_a_referencia(client, edital):
    identificar(client, "bruno", ["elaborador"])
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"] = {"data": "2027-04-01", "hora": "08:00"}
    corpo = enviar(client, edital, em_bytes(doc)).content.decode()
    assert "O GPS recusa a configuração" in corpo and "ev-insc" in corpo


def test_conferencia_com_decisoes_nao_oferece_importar(client, edital):
    identificar(client, "bruno", ["elaborador"])
    corpo = enviar(client, edital, conteudo("e77")).content.decode()
    assert "Faltam 14 decisões para importar" in corpo
    assert "Importar para o rascunho" not in corpo
    # UX-1053: a decisão que muda norma é dita como tal, e não como confirmação operacional.
    assert "saem no documento publicado" in corpo
    assert "A identificação deste Edital não muda" in corpo
    assert not RegistroAuditoria.objects.filter(aggregate_id=edital.pk, operation=OPERACAO).exists()


def test_atalhos_preenchem_so_o_que_esta_sem_resposta(client, edital):
    identificar(client, "bruno", ["elaborador"])
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    doc["cronograma"][0]["fim"]["hora"] = AUSENTE
    resposta = enviar(
        client,
        edital,
        em_bytes(doc),
        atalho_hora_inicio="08:00",
        atalho_hora_fim="17:00",
        **{"hora:ev-insc:fim": "23:59"},
    )
    corpo = resposta.content.decode()
    assert "Pronto para importar" in corpo
    ocultos = campos_ocultos(corpo, reverse("interface:importar-confirmar", args=[edital.id]))
    assert ocultos["hora:ev-insc:inicio"] == "08:00" and ocultos["hora:ev-insc:fim"] == "23:59"


def test_a_omissao_do_evento_sobrevive_a_outra_decisao(client, edital):
    """O Evento omitido continua no formulário, marcado, e a omissão volta no envio seguinte."""
    identificar(client, "bruno", ["elaborador"])
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    doc["perfis"][0]["cadastro_de_reserva"] = {"estado": "ausente"}
    corpo = enviar(client, edital, em_bytes(doc), **{"omitir:ev-insc": "sim"}).content.decode()
    assert "Faltam 1 decisão" in corpo or "Falta 1 decisão" in corpo
    assert 'name="omitir:ev-insc" value="sim" checked' in corpo

    # A pessoa responde à reserva com o formulário como ele veio: a omissão vai junto.
    corpo = enviar(
        client, edital, em_bytes(doc), **{"omitir:ev-insc": "sim", "reserva:polo-a": "nenhum"}
    ).content.decode()
    assert "Pronto para importar" in corpo
    ocultos = campos_ocultos(corpo, reverse("interface:importar-confirmar", args=[edital.id]))
    assert ocultos["omitir:ev-insc"] == "sim"


def test_texto_hostil_aparece_escapado(client, edital):
    identificar(client, "bruno", ["elaborador"])
    doc = arquivo_minimo()
    doc["perfis"][0]["nome"] = "<script>alert('x')</script> {{ settings.SECRET_KEY }}"
    corpo = enviar(client, edital, em_bytes(doc)).content.decode()
    assert "<script>alert" not in corpo and "&lt;script&gt;alert" in corpo
    assert "{{ settings.SECRET_KEY }}" in corpo  # texto, e não template


# ---- confirmar (FR-8538 a FR-8540, UX-1055) -----------------------------------------------------


def _pronto(client, edital, nome="e77"):
    identificar(client, "bruno", ["elaborador"])
    decisoes = decisoes_completas(conteudo(nome))
    resposta = enviar(client, edital, conteudo(nome), nome=f"{nome}.json", **decisoes)
    assert "Pronto para importar" in resposta.content.decode()
    return resposta


def test_confirmar_grava_e_volta_a_identificacao_com_o_aviso(client, edital):
    resposta = confirmar(client, edital, _pronto(client, edital))
    assert resposta.status_code == 302
    assert resposta["Location"] == f"{composicao(edital)}?salvo=importacao"
    assert PerfilVaga.objects.filter(edital=edital).count() == 1
    corpo = client.get(resposta["Location"]).content.decode()
    assert "Configuração importada:" in corpo and 'id="da-importacao" open' in corpo


def test_clique_duplo_importa_uma_vez(client, edital):
    conferida = _pronto(client, edital)
    confirmar(client, edital, conferida)
    segunda = confirmar(client, edital, conferida)
    assert segunda.status_code == 302
    assert RegistroAuditoria.objects.filter(aggregate_id=edital.pk, operation=OPERACAO).count() == 1


def test_conteudo_adulterado_nao_e_gravado(client, edital):
    conferida = _pronto(client, edital)
    doc = json.loads(conteudo("e77"))
    doc["perfis"][0]["vagas_imediatas"] = 999
    adulterado = base64.b64encode(json.dumps(doc).encode()).decode()
    resposta = confirmar(client, edital, conferida, conteudo=adulterado)
    assert resposta.status_code == 200
    assert "não é o que foi conferido" in resposta.content.decode()
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_decisao_trocada_depois_da_conferencia_nao_e_gravada(client, edital):
    conferida = _pronto(client, edital)
    resposta = confirmar(client, edital, conferida, **{"reserva:publico-geral": "ilimitado"})
    assert "não é o que foi conferido" in resposta.content.decode()
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_vinculo_forjado_nao_e_gravado(client, edital):
    conferida = _pronto(client, edital)
    resposta = confirmar(client, edital, conferida, vinculo="forjado:abc")
    assert "não é o que foi conferido" in resposta.content.decode()
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_vinculo_expirado_confere_de_novo(client, edital, settings):
    conferida = _pronto(client, edital)
    settings.EDITAL_IMPORTACAO_VALIDADE_S = -1
    resposta = confirmar(client, edital, conferida)
    assert "A conferência expirou" in resposta.content.decode()
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_revisao_obsoleta_confere_de_novo(client, edital):
    conferida = _pronto(client, edital)
    Edital.objects.filter(pk=edital.pk).update(revision=edital.revision + 1)
    resposta = confirmar(client, edital, conferida)
    assert "O rascunho mudou desde a conferência" in resposta.content.decode()
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_rascunho_que_deixou_de_estar_vazio_e_conflito_explicado(client, edital, elaborador):
    from tests.importacao.conftest import importar

    conferida = _pronto(client, edital, nome="e77")
    importar(Edital.objects.get(pk=edital.pk), elaborador, conteudo("e76"))
    resposta = confirmar(client, edital, conferida)
    assert resposta.status_code == 409
    assert "Este rascunho já tem conteúdo" in resposta.content.decode()


def test_divergencia_sobre_rascunho_ja_preenchido_e_o_conflito(client, edital, elaborador):
    """Não a recusa genérica do domínio (revisão do PR 593)."""
    from tests.importacao.conftest import importar

    conferida = _pronto(client, edital)
    importar(Edital.objects.get(pk=edital.pk), elaborador, conteudo("e76"))
    resposta = confirmar(client, edital, conferida, vinculo="forjado:abc")
    assert resposta.status_code == 409
    assert "Este rascunho já tem conteúdo" in resposta.content.decode()


def test_arquivo_na_confirmacao_volta_a_escolha(client, edital, settings):
    """A confirmação não leva arquivo; um grande demais não vira erro do servidor."""
    conferida = _pronto(client, edital)
    settings.EDITAL_IMPORTACAO_LIMITE_BYTES = 10
    url = reverse("interface:importar-confirmar", args=[edital.id])
    campos = campos_ocultos(conferida.content.decode(), url)
    arquivo = io.BytesIO(b"x" * 100)
    arquivo.name = "grande.json"
    resposta = client.post(url, {**campos, "arquivo": arquivo})
    assert resposta.status_code == 302 and resposta["Location"] == importar_url(edital)
    assert not PerfilVaga.objects.filter(edital=edital).exists()


def test_processo_encerrado_nao_oferece_importar(client, edital):
    """O cartão faz a pergunta do porteiro: não oferece o que daria 404 (revisão do PR 593)."""
    from processo_seletivo.processos.models import ProcessoSeletivo

    ProcessoSeletivo.objects.filter(pk=edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    identificar(client, "bruno", ["elaborador"])
    assert importar_url(edital) not in client.get(composicao(edital)).content.decode()
    assert client.get(importar_url(edital)).status_code == 404


# ---- orientação e downloads (FR-8552, FR-8555) --------------------------------------------------


def test_a_orientacao_e_para_toda_identidade_da_gestao(client):
    identificar(client, "auditor", ["auditor"])
    corpo = client.get(reverse("interface:arquivo-de-configuracao")).content.decode()
    assert "Como obter o arquivo com a skill do GPS" in corpo and "Se der erro" in corpo
    assert "skill-gps-edital.zip" in corpo


def test_a_orientacao_esta_na_ajuda_da_barra_e_marcada_quando_aberta(client):
    """FR-8555: "na Documentação da gestão" — na ajuda da barra, e não só no cartão do Edital."""
    identificar(client, "auditor", ["auditor"])
    orientacao = reverse("interface:arquivo-de-configuracao")
    corpo = client.get(reverse("interface:lista")).content.decode()
    assert f'href="{orientacao}"' in corpo
    corpo = client.get(orientacao).content.decode()
    assert re.search(rf'href="{re.escape(orientacao)}"[^>]*aria-current="page"', corpo)


def test_o_zip_da_skill_traz_o_esquema_do_gps(client):
    identificar(client, "bruno", ["elaborador"])
    resposta = client.get(
        reverse("interface:arquivo-de-configuracao-baixar", args=["skill-gps-edital.zip"])
    )
    assert resposta.status_code == 200 and resposta["Content-Type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resposta.content)) as pacote:
        assert pacote.read("skill-gps-edital/esquema.json") == ESQUEMA.read_bytes()


def test_download_fora_da_lista_404(client):
    identificar(client, "bruno", ["elaborador"])
    url = reverse("interface:arquivo-de-configuracao-baixar", args=["NUCLEO.md"])
    assert client.get(url).status_code == 404

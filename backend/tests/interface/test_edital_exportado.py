"""Exportar um Edital e partir do arquivo dele, pela tela (255).

O canal é o de quem elabora. A origem é a base rica do `023`, publicada no Cefor; o destino, um
Edital vazio — no Cefor, quando o teste publica, e noutra Unidade, quando o que se confere é a
independência entre as duas.
"""

import io
import json
import re
import zipfile
from html.parser import HTMLParser

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.editais.application.reaproveitamento import rascunho_vazio
from processo_seletivo.editais.models.anexos import AnexoEdital, ArtefatoAnexo
from processo_seletivo.processos.models import Edital
from tests.conftest import ator_institucional
from tests.fixtures.arquivo_pdf import pdf_de
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("seletor_ligado")]

# As palavras que as telas não dizem a quem compõe (UX-4708).
JARGAO = ("esquema", "hash", "manifesto", "canônic", "schema", "sha256")


def exportar_url(edital):
    return reverse("interface:exportar-edital", args=[edital.id])


def importar_url(edital):
    return reverse("interface:importar", args=[edital.id])


def confirmar_url(edital):
    return reverse("interface:importar-exportado", args=[edital.id])


def composicao(edital, etapa="identificacao"):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


def baixar(client, edital):
    resposta = client.post(exportar_url(edital))
    assert resposta.status_code == 200, resposta.content[:300]
    return resposta.content


def enviar(client, edital, dados, *, nome="ensaio.gps", url=None, cabecalhos=None, **campos):
    arquivo = io.BytesIO(dados)
    arquivo.name = nome
    return client.post(
        url or importar_url(edital), {"arquivo": arquivo, **campos}, headers=cabecalhos or {}
    )


def vinculo_de(resposta):
    return re.search(r'name="vinculo" value="([^"]*)"', resposta.content.decode()).group(1)


def texto_visivel(resposta):
    corpo = resposta.content.decode().split("<main", 1)[-1]
    corpo = re.sub(r"<script.*?</script>|<[^>]+>", " ", corpo, flags=re.S)
    return re.sub(r"\s+", " ", corpo)


@pytest.fixture
def elaboradora(client):
    identificar(client, "elaboradora", ["elaborador"])
    return client


# ---- exportar -----------------------------------------------------------------------------------


def test_a_pagina_do_edital_publicado_oferece_exportar_a_quem_elabora(elaboradora, base_rica):
    pagina = elaboradora.get(reverse("interface:detalhe", args=[base_rica.id]))

    assert exportar_url(base_rica) in pagina.content.decode()
    assert "Exportar a configuração" in pagina.content.decode()


def test_quem_nao_elabora_nao_ve_a_oferta_e_a_rota_nao_existe_para_ele(client, base_rica):
    identificar(client, "auditora", ["auditor"])

    pagina = client.get(reverse("interface:detalhe", args=[base_rica.id]))
    assert exportar_url(base_rica) not in pagina.content.decode()
    assert client.get(exportar_url(base_rica)).status_code == 404
    assert client.post(exportar_url(base_rica)).status_code == 404


def test_a_tela_de_exportar_separa_o_que_contem_o_que_nao_se_aplica_e_o_que_nao_esta(
    elaboradora, base_rica
):
    pagina = elaboradora.get(exportar_url(base_rica))
    texto = texto_visivel(pagina)

    assert pagina.status_code == 200
    # As três listas (FR-15903): a tela não diz que o contato "não vai", porque ele vai.
    for titulo in (
        "O que o arquivo contém",
        "O que está no arquivo e não será aplicado no outro Edital",
        "O que não está no arquivo",
    ):
        assert titulo in texto
    nao_aplica = texto.split("não será aplicado no outro Edital", 1)[1].split(
        "O que não está no arquivo", 1
    )[0]
    assert "contato" in nao_aplica and "extração do sorteio" in nao_aplica
    assert "1 anexo" in texto
    assert "com tudo o que neles houver" in texto  # FR-15971
    assert not [palavra for palavra in JARGAO if palavra in texto.lower()]
    # Abrir a página não exporta nem registra.
    assert not RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_EXPORTACAO).exists()


def test_baixar_entrega_o_arquivo_e_registra_a_exportacao(elaboradora, base_rica):
    resposta = elaboradora.post(exportar_url(base_rica))

    assert resposta.status_code == 200
    assert resposta["Content-Disposition"] == (
        f'attachment; filename="gps-edital-{base_rica.number}-{base_rica.year}-cefor.gps"'
    )
    assert zipfile.ZipFile(io.BytesIO(resposta.content)).namelist()[:2] == [
        "manifesto.json",
        "conteudo.json",
    ]
    (evento,) = RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_EXPORTACAO)
    assert evento.actor_subject == "elaboradora"
    # A página passa a dizer quando foi a última.
    assert "A última exportação foi em" in texto_visivel(elaboradora.get(exportar_url(base_rica)))


def test_o_edital_em_elaboracao_nao_tem_pagina_de_exportar(elaboradora, vazio_do_cefor):
    assert elaboradora.get(exportar_url(vazio_do_cefor)).status_code == 404


def test_o_que_existia_depois_da_publicacao_vai_so_como_noticia(elaboradora, base_rica):
    from django.utils import timezone

    from processo_seletivo.agendamento.models import AgendaDaEtapa
    from processo_seletivo.publicacoes.application.selectors import effective_version

    etapa = effective_version(edital_id=base_rica.id).content["stages"][0]
    agora = timezone.now()
    AgendaDaEtapa.objects.create(
        edital=base_rica,
        etapa_id=etapa["id"],
        forma="PRESENCIAL",
        duracao_minutos=20,
        intervalo_minutos=5,
        orientacoes="Sala 12, falar com a servidora Fulana de Tal.",
        criada_por="maria",
        criada_em=agora,
        atualizada_por="maria",
        atualizada_em=agora,
    )

    dados = baixar(elaboradora, base_rica)

    manifesto = json.loads(zipfile.ZipFile(io.BytesIO(dados)).read("manifesto.json"))
    assert manifesto["depois_de_publicar"]["agendas"] == [etapa["name"]]
    # Nem a orientação, nem a pessoa, nem a duração (FR-15905, SC-8907).
    assert "Fulana" not in json.dumps(manifesto) and "maria" not in json.dumps(manifesto)


# ---- conferir -----------------------------------------------------------------------------------


def test_a_porta_partir_de_um_arquivo_diz_os_dois_tipos(elaboradora, base_rica, vazio_do_cefor):
    inicio = texto_visivel(elaboradora.get(composicao(vazio_do_cefor)))
    assert "Edital exportado de outra instalação do GPS" in inicio

    pagina = elaboradora.get(importar_url(vazio_do_cefor))
    assert 'accept=".gps,.json,application/json"' in pagina.content.decode()
    assert "importar-arquivo.js" in pagina.content.decode()


def test_a_conferencia_diz_o_que_entra_e_nao_grava(elaboradora, base_rica, vazio_do_cefor):
    dados = baixar(elaboradora, base_rica)
    trilha = RegistroAuditoria.objects.count()

    pagina = enviar(elaboradora, vazio_do_cefor, dados)
    texto = texto_visivel(pagina)

    assert pagina.status_code == 200
    assert "Pode importar" in texto or "Pronto para importar" in texto
    assert f"{base_rica.number}/{base_rica.year}" in texto
    assert "(declarado no arquivo)" in texto  # FR-15913
    assert "Isso não diz quem montou o arquivo" in texto
    assert "O que entra no rascunho" in texto
    assert "Está no arquivo e não será aplicado (4)" in texto
    assert "Não vem no arquivo, e se faz aqui" in texto
    assert "O que ainda faltará compor" in texto
    assert "Manter as datas do arquivo" in texto
    # Sem script, a página pede o mesmo arquivo de novo (UX-4707).
    assert "escolha de novo o mesmo arquivo" in texto
    assert vinculo_de(pagina)
    assert not [palavra for palavra in JARGAO if palavra in texto.lower()]
    vazio_do_cefor.refresh_from_db()
    assert rascunho_vazio(vazio_do_cefor)
    assert RegistroAuditoria.objects.count() == trilha


def test_com_o_script_a_conferencia_vem_como_pedaco_da_pagina(
    elaboradora, base_rica, vazio_do_cefor
):
    dados = baixar(elaboradora, base_rica)

    pedaco = enviar(
        elaboradora, vazio_do_cefor, dados, cabecalhos={"X-Sem-Recarregar": "1"}
    ).content.decode()

    assert pedaco.lstrip().startswith("<section") and "<html" not in pedaco
    assert "data-conferido" in pedaco
    assert f'formaction="{confirmar_url(vazio_do_cefor)}"' in pedaco
    # Com o arquivo ainda escolhido, não há por que pedi-lo de novo.
    assert "escolha de novo o mesmo arquivo" not in pedaco


def test_o_script_reconhece_o_pedaco_pelo_cabecalho_e_nao_pelo_200(
    elaboradora, base_rica, vazio_do_cefor
):
    """Só o pedaço da conferência leva o cabeçalho: o resto o script entrega ao envio comum."""
    from tests.unit.editais.importacao.base import arquivo_minimo, em_bytes

    script = {"X-Sem-Recarregar": "1"}
    dados = baixar(elaboradora, base_rica)

    pedaco = enviar(elaboradora, vazio_do_cefor, dados, cabecalhos=script)
    recusado = enviar(elaboradora, vazio_do_cefor, b"PK isto nao e um zip", cabecalhos=script)
    da_183 = enviar(
        elaboradora,
        vazio_do_cefor,
        em_bytes(arquivo_minimo()),
        nome="edital.gps",
        cabecalhos=script,
    )
    _importar(elaboradora, vazio_do_cefor, dados)
    fechada = enviar(elaboradora, vazio_do_cefor, dados, cabecalhos=script)

    assert pedaco.headers["X-Conferencia-Do-Exportado"] == "1"
    assert recusado.headers["X-Conferencia-Do-Exportado"] == "1"
    assert "não pode ser importado" in recusado.content.decode()
    # A conferência da `183` e a porta que fechou não são o pedaço.
    assert "X-Conferencia-Do-Exportado" not in da_183.headers
    assert fechada.status_code == 404 and "X-Conferencia-Do-Exportado" not in fechada.headers


def test_a_conferencia_em_pagina_inteira_fica_quando_o_arquivo_e_escolhido_de_novo(
    elaboradora, base_rica, vazio_do_cefor
):
    """A página pede o mesmo arquivo de novo; a marca diz ao script que não a apague."""
    pagina = enviar(elaboradora, vazio_do_cefor, baixar(elaboradora, base_rica)).content.decode()

    assert "escolha de novo o mesmo arquivo" in pagina
    assert re.search(r"<div data-conferencia[^>]* data-do-servidor>", pagina)
    vazia = elaboradora.get(importar_url(vazio_do_cefor)).content.decode()
    assert "data-do-servidor" not in vazia


def _regravar(dados, *, manifesto=None, conteudo=None):
    origem = zipfile.ZipFile(io.BytesIO(dados))
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as novo:
        for info in origem.infolist():
            corpo = origem.read(info.filename)
            if info.filename == "manifesto.json" and manifesto is not None:
                corpo = json.dumps(manifesto).encode()
            if info.filename == "conteudo.json" and conteudo is not None:
                corpo = json.dumps(conteudo).encode()
            novo.writestr(info.filename, corpo)
    return memoria.getvalue()


def test_a_conferencia_lista_os_anexos_como_serao_gravados_e_nao_como_o_manifesto_diz(
    elaboradora, base_rica, vazio_do_cefor
):
    dados = baixar(elaboradora, base_rica)
    pacote = zipfile.ZipFile(io.BytesIO(dados))
    manifesto = json.loads(pacote.read("manifesto.json"))
    rotulo = json.loads(pacote.read("conteudo.json"))["attachments"][0]["label"]
    manifesto["anexos"][0].update(rotulo="ANEXO QUE O MANIFESTO INVENTOU", tamanho="muito")
    # A data que não existe e o número que não é número: declarados, não derrubam a página.
    manifesto["origem"].update(exportado_em="2027-13-45T08:00:00-03:00", publicacoes="duas")

    pagina = enviar(elaboradora, vazio_do_cefor, _regravar(dados, manifesto=manifesto))

    assert pagina.status_code == 200
    texto = texto_visivel(pagina)
    assert rotulo in texto and "ANEXO QUE O MANIFESTO INVENTOU" not in texto


def test_o_conteudo_fora_de_forma_e_recusado_com_frase_e_nao_com_pagina_de_erro(
    elaboradora, base_rica, vazio_do_cefor
):
    from processo_seletivo.shared.canonical import canonical_sha256

    dados = baixar(elaboradora, base_rica)
    pacote = zipfile.ZipFile(io.BytesIO(dados))
    manifesto = json.loads(pacote.read("manifesto.json"))
    conteudo = {**json.loads(pacote.read("conteudo.json")), "profiles": ["um perfil"]}
    manifesto["resumo_do_conteudo"] = canonical_sha256(conteudo)
    trilha = RegistroAuditoria.objects.count()

    pagina = enviar(
        elaboradora, vazio_do_cefor, _regravar(dados, manifesto=manifesto, conteudo=conteudo)
    )

    assert pagina.status_code == 422
    assert "não descreve um Edital que o GPS consiga montar" in texto_visivel(pagina)
    assert RegistroAuditoria.objects.count() == trilha


def test_o_arquivo_da_183_segue_pela_conferencia_dele(elaboradora, vazio_do_cefor):
    from tests.unit.editais.importacao.base import arquivo_minimo, em_bytes

    pagina = enviar(elaboradora, vazio_do_cefor, em_bytes(arquivo_minimo()), nome="edital.json")

    # A tela da `183`, com o conteúdo devolvido em campo oculto, como sempre (FR-15920).
    assert "Conferir a importação" in pagina.content.decode()
    assert 'name="conteudo"' in pagina.content.decode()


@pytest.mark.parametrize(
    ("estrago", "frase"),
    [
        ("alterado", "foi alterado depois de exportado"),
        ("mais_novo", "mais nova que a desta instalação"),
        ("outro", "não é um Edital exportado do GPS"),
    ],
)
def test_o_arquivo_recusado_diz_por_que_e_nada_e_gravado(
    elaboradora, base_rica, vazio_do_cefor, estrago, frase
):
    from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
    from tests.integration.editais.test_exportacao import partes, regravar

    dados = baixar(elaboradora, base_rica)
    manifesto, conteudo = partes(dados)
    if estrago == "alterado":
        conteudo["profiles"][0]["immediateVacancies"] += 1
        ruim = regravar(dados, conteudo=conteudo)
    elif estrago == "mais_novo":
        conteudo["schemaVersion"] = SCHEMA_VERSION + 2
        manifesto["versao_do_conteudo"] = conteudo["schemaVersion"]
        manifesto["resumo_do_conteudo"] = canonical_sha256(conteudo)
        ruim = regravar(dados, conteudo=conteudo, manifesto=manifesto)
    else:
        memoria = io.BytesIO()
        with zipfile.ZipFile(memoria, "w") as outro:
            outro.writestr("leia-me.txt", "um zip qualquer")
        ruim = memoria.getvalue()
    trilha = RegistroAuditoria.objects.count()

    pagina = enviar(elaboradora, vazio_do_cefor, ruim)

    assert pagina.status_code == 422
    texto = texto_visivel(pagina)
    assert "não pode ser importado nesta instalação" in texto
    assert frase in texto
    assert 'name="vinculo"' not in pagina.content.decode()
    vazio_do_cefor.refresh_from_db()
    assert rascunho_vazio(vazio_do_cefor) and RegistroAuditoria.objects.count() == trilha


def test_o_arquivo_maior_que_o_limite_e_recusado_antes_de_ser_lido(
    elaboradora, base_rica, vazio_do_cefor, settings
):
    dados = baixar(elaboradora, base_rica)
    settings.EDITAL_EXPORTADO_LIMITE_BYTES = len(dados) - 1

    pagina = enviar(elaboradora, vazio_do_cefor, dados)

    assert pagina.status_code == 422
    assert "o GPS aceita até" in texto_visivel(pagina)


# ---- importar -----------------------------------------------------------------------------------


def _importar(client, edital, dados, **campos):
    conferencia = enviar(client, edital, dados)
    return enviar(
        client,
        edital,
        dados,
        url=confirmar_url(edital),
        vinculo=vinculo_de(conferencia),
        **campos,
    )


def test_importar_grava_o_rascunho_e_a_composicao_diz_de_onde_ele_partiu(
    elaboradora, base_rica, vazio_do_cefor
):
    dados = baixar(elaboradora, base_rica)

    resposta = _importar(elaboradora, vazio_do_cefor, dados, datas="manter")

    assert resposta.status_code == 302
    assert resposta["Location"] == f"{composicao(vazio_do_cefor)}?salvo=exportado"
    vazio_do_cefor.refresh_from_db()
    assert vazio_do_cefor.status == Edital.Status.EM_ELABORACAO
    assert vazio_do_cefor.perfis.count() == base_rica.perfis.count()
    assert AnexoEdital.objects.filter(edital=vazio_do_cefor).count() == 1
    texto = texto_visivel(elaboradora.get(resposta["Location"]))
    assert "Arquivo importado para o rascunho" in texto
    assert "Este Edital partiu de um arquivo exportado do GPS" in texto
    assert "como o arquivo declara" in texto
    assert f"Edital {base_rica.number}/{base_rica.year}" in texto
    assert "A extração do sorteio não se aplica do arquivo" in texto
    # Depois, a notícia some e a faixa fica.
    depois = texto_visivel(elaboradora.get(composicao(vazio_do_cefor, "perfis")))
    assert "Arquivo importado para o rascunho" not in depois
    assert "Este Edital partiu de um arquivo exportado do GPS" in depois


def test_reprogramar_leva_a_tela_do_cronograma(elaboradora, base_rica, vazio_do_cefor):
    dados = baixar(elaboradora, base_rica)

    resposta = _importar(elaboradora, vazio_do_cefor, dados, datas="reprogramar")

    assert resposta["Location"] == reverse(
        "interface:reprogramar-cronograma", args=[vazio_do_cefor.id]
    )


def test_o_arquivo_trocado_entre_conferir_e_importar_nao_e_gravado(
    elaboradora, base_rica, vazio_do_cefor
):
    from tests.integration.editais.test_exportacao import partes, regravar

    dados = baixar(elaboradora, base_rica)
    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    manifesto, _ = partes(dados)
    # Outro arquivo, também válido: o mesmo conteúdo, com outra descrição da origem.
    outro = regravar(
        dados, manifesto={**manifesto, "origem": {**manifesto["origem"], "titulo": "x"}}
    )

    resposta = enviar(
        elaboradora,
        vazio_do_cefor,
        outro,
        url=confirmar_url(vazio_do_cefor),
        vinculo=vinculo_de(conferencia),
    )

    # Nada gravado, e a conferência do que chegou (FR-15923).
    assert resposta.status_code == 200
    assert "não é o que foi conferido" in texto_visivel(resposta)
    vazio_do_cefor.refresh_from_db()
    assert rascunho_vazio(vazio_do_cefor)


def test_o_vinculo_de_outra_pessoa_nao_serve(client, elaboradora, base_rica, vazio_do_cefor):
    dados = baixar(elaboradora, base_rica)
    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    identificar(client, "outra.pessoa", ["elaborador"])

    resposta = enviar(
        client,
        vazio_do_cefor,
        dados,
        url=confirmar_url(vazio_do_cefor),
        vinculo=vinculo_de(conferencia),
    )

    assert "não é o que foi conferido" in texto_visivel(resposta)
    vazio_do_cefor.refresh_from_db()
    assert rascunho_vazio(vazio_do_cefor)


def test_o_segundo_clique_termina_onde_o_primeiro_terminou(elaboradora, base_rica, vazio_do_cefor):
    dados = baixar(elaboradora, base_rica)
    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    campos = {"url": confirmar_url(vazio_do_cefor), "vinculo": vinculo_de(conferencia)}

    primeiro = enviar(elaboradora, vazio_do_cefor, dados, **campos)
    segundo = enviar(elaboradora, vazio_do_cefor, dados, **campos)

    assert primeiro.status_code == segundo.status_code == 302
    assert primeiro["Location"] == segundo["Location"]
    assert RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_IMPORTACAO).count() == 1


def test_o_rascunho_que_ganhou_conteudo_depois_da_conferencia_e_conflito_explicado(
    elaboradora, base_rica, vazio_do_cefor
):
    dados = baixar(elaboradora, base_rica)
    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    Edital.objects.filter(pk=vazio_do_cefor.pk).update(solicita_municipio=True)

    resposta = enviar(
        elaboradora,
        vazio_do_cefor,
        dados,
        url=confirmar_url(vazio_do_cefor),
        vinculo=vinculo_de(conferencia),
    )

    assert resposta.status_code == 409
    assert "Este rascunho já tem conteúdo" in texto_visivel(resposta)


def test_a_importacao_de_outra_unidade_avisa_e_nao_muda_a_unidade(client, base_rica, campus):
    destino, _ = campus
    identificar(client, "elaboradora", ["elaborador"])
    dados = baixar(client, base_rica)
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")

    conferencia = enviar(client, destino, dados)

    assert "O arquivo veio de outra unidade" in texto_visivel(conferencia)
    resposta = enviar(
        client, destino, dados, url=confirmar_url(destino), vinculo=vinculo_de(conferencia)
    )
    assert resposta.status_code == 302
    destino.refresh_from_db()
    assert destino.institution_scope == "campus-a" and destino.perfis.exists()


def test_a_fonte_do_sorteio_que_nao_existe_aqui_e_escolhida_na_conferencia(
    elaboradora, base_rica, vazio_do_cefor, settings
):
    dados = baixar(elaboradora, base_rica)
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = False

    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    texto = texto_visivel(conferencia)

    assert "Falta escolher a fonte do sorteio para importar" in texto
    assert "Pede uma escolha para importar." in texto
    assert 'name="vinculo"' not in conferencia.content.decode()
    escolhida = enviar(elaboradora, vazio_do_cefor, dados, fonte_do_sorteio="Loteria Federal")
    assert "Falta escolher" not in texto_visivel(escolhida)
    resposta = enviar(
        elaboradora,
        vazio_do_cefor,
        dados,
        url=confirmar_url(vazio_do_cefor),
        vinculo=vinculo_de(escolhida),
        fonte_do_sorteio="Loteria Federal",
    )
    assert resposta.status_code == 302
    faixa = texto_visivel(elaboradora.get(composicao(vazio_do_cefor)))
    assert "A fonte do sorteio foi trocada, ao importar, por «Loteria Federal»" in faixa


def test_as_diferencas_entre_as_instalacoes_vem_em_tabela_com_o_nivel_em_palavras(
    elaboradora, base_rica, vazio_do_cefor, settings
):
    settings.RENUNCIA_A_VAGA = True
    dados = baixar(elaboradora, base_rica)
    settings.RENUNCIA_A_VAGA = False

    pagina = enviar(elaboradora, vazio_do_cefor, dados)
    texto = texto_visivel(pagina)

    assert "Em que esta instalação é diferente da de origem" in texto
    assert "Renúncia à vaga Habilitada Desabilitada Pede revisão." in texto
    assert "As configurações desta instalação não mudam com a importação." in texto
    assert 'class="diferencas-entre-instalacoes"' in pagina.content.decode()


# ---- depois de importar -------------------------------------------------------------------------


def test_a_revisao_diz_o_que_mudou_desde_a_importacao(elaboradora, base_rica, vazio_do_cefor):
    from datetime import timedelta

    from processo_seletivo.editais.models.cronograma import EventoCronograma

    dados = baixar(elaboradora, base_rica)
    _importar(elaboradora, vazio_do_cefor, dados)

    intacto = texto_visivel(elaboradora.get(composicao(vazio_do_cefor, "revisao")))
    assert "O que mudou desde a importação" in intacto
    assert "Mudou:" not in intacto

    evento = EventoCronograma.objects.filter(cronograma__edital=vazio_do_cefor).first()
    evento.start_at += timedelta(hours=1)
    evento.save()
    mexido = texto_visivel(elaboradora.get(composicao(vazio_do_cefor, "revisao")))
    assert "Cronograma Mudou: 1 Evento alterado" in mexido
    assert "Perfis de Vaga Como foi importado" in mexido


class _CamposRepetidos(HTMLParser):
    """Os campos do formulário como o navegador os envia: nome repetido é lista, e não o último.

    A etapa Classificação repete os mesmos nomes de campo em cada Perfil; lida num dicionário
    simples, só o último Perfil sobraria, e a gravação apagaria os marcos dos outros.
    """

    def __init__(self):
        super().__init__()
        self.pares = []
        self._textarea = self._select = None

    def handle_starttag(self, tag, atributos):
        atributos = dict(atributos)
        nome = atributos.get("name")
        if tag == "input" and nome and "form" not in atributos:
            marcavel = atributos.get("type") in ("radio", "checkbox")
            if atributos.get("type") in ("submit", "button", "file") or (
                marcavel and "checked" not in atributos
            ):
                return
            self.pares.append([nome, atributos.get("value") or ("on" if marcavel else "")])
        elif tag == "textarea" and nome:
            self._textarea = [nome, ""]
            self.pares.append(self._textarea)
        elif tag == "select" and nome:
            self._select = [nome, None]
            self.pares.append(self._select)
        elif tag == "option" and self._select is not None:
            # Sem opção marcada, o navegador envia a primeira.
            if "selected" in atributos or self._select[1] is None:
                self._select[1] = atributos.get("value") or ""

    def handle_endtag(self, tag):
        if tag == "textarea":
            self._textarea = None
        elif tag == "select":
            self._select = None

    def handle_data(self, dados):
        if self._textarea is not None:
            self._textarea[1] += dados


def campos_da_etapa(client, edital, etapa):
    corpo = client.get(composicao(edital, etapa)).content.decode()
    inicio = corpo.index('id="formulario"')
    leitor = _CamposRepetidos()
    leitor.feed(corpo[inicio : corpo.index("</form>", inicio)])
    campos = {}
    for nome, valor in leitor.pares:
        if nome != "csrfmiddlewaretoken":
            campos.setdefault(nome, []).append(valor or "")
    return campos


@pytest.mark.parametrize(
    "etapa", ["perfis", "cronograma", "etapas", "classificacao", "inscricao", "conteudo"]
)
def test_salvar_uma_etapa_sem_mudar_nada_nao_conta_como_mudanca(
    elaboradora, api_client, vazio_sem_publicado, etapa
):
    """A comparação é por identidade (D-006): o formulário de cada etapa tem de preservá-las.

    Num Edital rico — o modelo do GPS de títulos com reserva, com barema, cotas e desempate —,
    importado e regravado pela tela, etapa por etapa, sem tocar em campo nenhum.
    """
    from datetime import timedelta

    from django.utils import timezone

    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
    from tests.fixtures.modelos_de_edital import (
        ELABORADORA,
        _criar_edital,
        aplicar_referencia,
        declarar_extracao,
    )
    from tests.fixtures.publicacao import levar_a_publicacao

    quem = ator_institucional(*ELABORADORA)
    aplicar_referencia(
        vazio_sem_publicado,
        quem,
        chave="ingresso-por-titulos-com-reserva",
        ancora=timezone.localdate() + timedelta(days=20),
    )
    origem = levar_a_publicacao(
        api_client,
        vazio_sem_publicado,
        regravar_rascunho=False,
        antes_de_submeter=declarar_extracao,
    )
    destino = _criar_edital(api_client, "cefor", "PS-2027-REGRAVAR", "255", "253-regravar-destino")
    servico.importar_edital_exportado(
        actor=quem,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=servico.exportar_edital(actor=quem, edital_id=origem.id).dados,
        idempotency_key="253-regravar-importar",
    )

    resposta = elaboradora.post(
        composicao(destino, etapa), campos_da_etapa(elaboradora, destino, etapa)
    )

    assert resposta.status_code == 302, resposta.content[:500]
    destino.refresh_from_db()
    assert destino.revision > 2  # a etapa foi gravada de fato
    mudou = [
        linha
        for linha in servico.o_que_mudou(
            servico.importacao_do_exportado(destino), edital_snapshot(destino)
        )
        if not linha["preservado"]
    ]
    assert mudou == []


def test_o_que_refazer_aparece_na_conferencia_na_composicao_e_no_edital_publicado(
    elaboradora, base_rica, vazio_do_cefor, api_client
):
    from tests.integration.editais.test_exportacao import partes, regravar

    dados = baixar(elaboradora, base_rica)
    manifesto, _ = partes(dados)
    manifesto["depois_de_publicar"]["agendas"] = ["Prova Didática"]
    dados = regravar(dados, manifesto=manifesto)

    conferencia = enviar(elaboradora, vazio_do_cefor, dados)
    assert "A agenda da Etapa «Prova Didática»." in texto_visivel(conferencia)
    enviar(
        elaboradora,
        vazio_do_cefor,
        dados,
        url=confirmar_url(vazio_do_cefor),
        vinculo=vinculo_de(conferencia),
    )

    revisao = texto_visivel(elaboradora.get(composicao(vazio_do_cefor, "revisao")))
    assert "O que refazer aqui depois de publicar (1)" in revisao
    assert "A agenda da Etapa «Prova Didática»." in revisao
    # Não cria pendência nem impede (FR-15952).
    assert (
        "Prova Didática"
        not in revisao.split("O que falta para submeter", 1)[1].split(
            "O que mudou desde a importação", 1
        )[0]
    )


def test_nenhum_arquivo_fica_guardado_na_instalacao(elaboradora, base_rica, vazio_do_cefor):
    dados = baixar(elaboradora, base_rica)
    antes = ArtefatoAnexo.objects.count()

    enviar(elaboradora, vazio_do_cefor, dados)

    # A conferência não deixa nem o anexo: o arquivo só existe no computador de quem o baixou.
    assert ArtefatoAnexo.objects.count() == antes


def test_quem_nao_elabora_no_destino_nao_chega_a_porta(client, base_rica, vazio_do_cefor):
    identificar(client, "elaboradora", ["elaborador"])
    dados = baixar(client, base_rica)
    identificar(client, "auditora", ["auditor"])

    # O auditor lê o rascunho e não o compõe: a porta do não publicado (112) lhe responde com a
    # recusa explicada; a rota, em todo caso, não grava.
    assert enviar(client, vazio_do_cefor, dados).status_code in (403, 404)
    confirmacao = enviar(
        client, vazio_do_cefor, dados, url=confirmar_url(vazio_do_cefor), vinculo="x"
    )
    assert confirmacao.status_code in (403, 404)
    vazio_do_cefor.refresh_from_db()
    assert rascunho_vazio(vazio_do_cefor)


def test_dez_anexos_e_mais_de_vinte_megabytes_passam_pela_tela(
    elaboradora, api_client, manager_headers, process_payload
):
    """SC-8902: o arquivo grande é conferido e importado, e os anexos chegam com os mesmos bytes."""
    import hashlib
    import os

    from tests.fixtures.legado import publicar_como_acervo
    from tests.fixtures.modelos_de_edital import _criar_edital
    from tests.integration.editais.test_reaproveitamento import (
        _vincular_anexo_e_fechar_cronograma,
        rascunho_rico,
    )

    def engordar(edital):
        _vincular_anexo_e_fechar_cronograma(edital)
        for anexo in AnexoEdital.objects.filter(edital=edital).select_related("artefato"):
            corpo = pdf_de(os.urandom(2_200_000))
            ArtefatoAnexo.objects.filter(pk=anexo.artefato_id).update(
                bytes=corpo, tamanho=len(corpo), document_hash=hashlib.sha256(corpo).hexdigest()
            )

    origem = publicar_como_acervo(
        api_client,
        manager_headers,
        process_payload,
        draft=rascunho_rico(),
        anexos=10,
        antes_de_submeter=engordar,
    )
    destino = _criar_edital(api_client, "cefor", "PS-2027-GRANDE", "253", "253-arquivo-grande-01")

    dados = baixar(elaboradora, origem)
    assert len(dados) > 20 * 1024 * 1024
    conferencia = enviar(elaboradora, destino, dados)
    assert conferencia.status_code == 200
    assert "10 anexos" in texto_visivel(conferencia)
    resposta = enviar(
        elaboradora, destino, dados, url=confirmar_url(destino), vinculo=vinculo_de(conferencia)
    )

    assert resposta.status_code == 302
    da_origem = set(
        AnexoEdital.objects.filter(edital=origem).values_list("artefato__document_hash", flat=True)
    )
    do_destino = set(
        AnexoEdital.objects.filter(edital=destino).values_list("artefato__document_hash", flat=True)
    )
    assert len(da_origem) == 10 and do_destino == da_origem


def test_o_edital_publicado_lembra_o_que_a_origem_tinha_e_nao_cobra(
    elaboradora, api_client, vazio_sem_publicado
):
    """FR-15951: depois de publicado, a lista continua na página do Edital, como lembrete."""
    from datetime import timedelta

    from django.utils import timezone

    from tests.fixtures.modelos_de_edital import (
        ELABORADORA,
        _criar_edital,
        aplicar_referencia,
        declarar_extracao,
    )
    from tests.fixtures.publicacao import levar_a_publicacao

    quem = ator_institucional(*ELABORADORA)
    aplicar_referencia(
        vazio_sem_publicado,
        quem,
        chave="ingresso-por-titulos-com-reserva",
        ancora=timezone.localdate() + timedelta(days=20),
    )
    origem = levar_a_publicacao(
        api_client,
        vazio_sem_publicado,
        regravar_rascunho=False,
        antes_de_submeter=declarar_extracao,
    )
    exportado = servico.exportar_edital(
        actor=quem,
        edital_id=origem.id,
        depois_de_publicar={"agendas": ["Prova de Títulos"], "orientacoes_de_atendimento": True},
    )
    destino = _criar_edital(api_client, "cefor", "PS-2027-LEMBRETE", "254", "253-lembrete-destino")
    servico.importar_edital_exportado(
        actor=quem,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=exportado.dados,
        idempotency_key="253-lembrete-importar",
    )
    publicado = levar_a_publicacao(
        api_client,
        destino,
        regravar_rascunho=False,
        antes_de_submeter=declarar_extracao,
        chave="253-lembrete-publicar",
    )

    pagina = texto_visivel(elaboradora.get(reverse("interface:detalhe", args=[publicado.id])))

    assert "Do Edital de origem, a refazer aqui" in pagina
    assert "A agenda da Etapa «Prova de Títulos»." in pagina
    assert "As orientações para o atendimento da convocação." in pagina
    assert "nada aqui impede nem cobra" in pagina
    # O Edital que não partiu de arquivo não tem o cartão.
    da_origem = texto_visivel(elaboradora.get(reverse("interface:detalhe", args=[origem.id])))
    assert "Do Edital de origem, a refazer aqui" not in da_origem


def test_o_edital_que_nao_cabe_no_arquivo_nao_se_exporta_e_a_tela_diz_o_limite(
    elaboradora, base_rica, settings
):
    """FR-15909: o arquivo precisa caber no que a importação aceita."""
    settings.EDITAL_ANEXOS_LIMITE_BYTES = 10

    pagina = elaboradora.get(exportar_url(base_rica))
    assert "Este Edital não pode ser exportado." in texto_visivel(pagina)
    assert "Baixar o arquivo" not in texto_visivel(pagina)
    resposta = elaboradora.post(exportar_url(base_rica))
    assert resposta.status_code == 422
    assert "anexos de até" in texto_visivel(resposta)
    assert not RegistroAuditoria.objects.filter(operation=servico.OPERACAO_DE_EXPORTACAO).exists()


def test_o_ator_de_teste_nao_tem_mais_do_que_elaborar():
    # Os testes de comando usam só `edital:elaborar`; este prende que a porta não pede mais.
    assert servico.PERMISSAO == "edital:elaborar"
    assert ator_institucional("x", "edital:elaborar").can(servico.PERMISSAO)

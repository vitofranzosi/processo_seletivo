"""A verificação e o download do pacote (117, US4, FR-3682 a FR-3698, SC-1105, SC-1107, SC-1108).

O interior do pacote — pastas, nomes, relação e conferência técnica — é o da `220`.

Pelo cliente do Django, com as telas: a verificação mostra o resultado antes de qualquer download,
e o download serve exatamente o verificado. Cada uma das cinco mudanças da FR-3689b entre os dois
passos é verificação defasada, sem servir nada e sem registro (SC-1113).
"""

import copy
import re
from urllib.parse import unquote

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.formalizacao.domain import nomes
from processo_seletivo.formalizacao.infrastructure.pacote import CONFERENCIA, RELACAO
from processo_seletivo.formalizacao.models import (
    ExportacaoDeFormalizacao,
    RevogacaoDaDesignacao,
)
from tests.fixtures.documentos_da_convocacao import IDENTIDADE
from tests.fixtures.edital import PROFILE_ID, identificador
from tests.fixtures.formalizacao import (
    convocar_direto,
    definir_documentos,
    designar_direto,
    documentos_da_formalizacao,
    inscrever,
    servido,
    tornar_apta,
)
from tests.fixtures.publicacao import publish_original
from tests.integration.formalizacao.apoio import (
    abrir_zip,
    adulterar,
    apagar,
    baixar,
    comprovante_da,
    conferencia,
    contar_leituras,
    documentos_de,
    documentos_do,
    exportar_pessoa,
    guardar,
    pastas,
    relacao,
    restaurar,
    sha,
    verificar,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

#: O segundo Perfil do Edital de dois.
LOGISTICA = identificador(1220, 0)


@pytest.fixture
def pronto(cenario, gestor, client, seletor):
    """Definição do Cenário A, Rui designado sem restrição e identificado no cliente."""
    definir_documentos(cenario.edital, gestor)
    designar_direto(cenario.edital, "rui")
    identificar(client, "rui", ["formalizacao"])
    return cenario


def _verificado(client, cenario, **dados):
    resposta = verificar(client, cenario.edital, **dados)
    assert resposta.status_code == 200, resposta.content.decode()[:2000]
    return resposta, comprovante_da(resposta)


def test_a_lista_comeca_sem_marcacao(pronto, client):
    """FR-3683: nenhuma pessoa pré-selecionada."""
    corpo = client.get(
        reverse("interface:formalizacao-edital", args=[pronto.edital.id])
    ).content.decode()
    assert 'name="pessoa"' in corpo
    assert "checked" not in corpo


def test_completo_mostra_o_resultado_e_o_zip_tem_o_verificado(pronto, client):
    resposta, comprovante = _verificado(client, pronto)
    corpo = resposta.content.decode()
    assert "Pacote completo: 5 de 5 pessoas incluídas" in corpo
    assert "Baixar pacote (5 pessoas)" in corpo
    assert corpo.index("Pacote completo") < corpo.index("Incluídas")

    download = baixar(client, pronto.edital, comprovante)
    assert download.status_code == 200
    assert download["Content-Disposition"].startswith("attachment;")
    assert "-parcial" not in download["Content-Disposition"]
    assert "no-store" in download["Cache-Control"]
    pacote = abrir_zip(download)
    assert len(pastas(pacote)) == 5
    assert len(documentos_do(pacote)) == 20
    for ler, quantas in ((relacao, 5), (conferencia, 20)):
        cabecalho, colunas, linhas = ler(pacote)
        assert cabecalho["Resultado"] == "Pacote completo: 5 de 5 pessoas incluídas"
        assert "CPF" not in colunas
        assert len(linhas) == quantas
    registro = ExportacaoDeFormalizacao.objects.get()
    assert registro.resultado == nomes.COMPLETO
    assert registro.alcance == nomes.RECORTE
    # **Cada tamanho diz de que é** (problema novo N-06 da reavaliação de 12/11/2026): a
    # verificação soma os documentos, e o histórico mede o ZIP com o manifesto.
    assert re.search(r"20 documentos, \d+ (KB|MB) somados", corpo)
    historico = client.get(
        reverse("interface:formalizacao-edital", args=[pronto.edital.id])
    ).content.decode()
    assert re.search(
        r"20 arquivos · pacote de \d+ (KB|MB), com a relação dos documentos", historico
    )


def test_o_sha256_de_cada_arquivo_e_do_pacote_confere(pronto, client):
    """SC-1107: cada arquivo bate com a conferência técnica e o esperado; o pacote, com o registro.

    E toda entrada de documento tem exatamente uma linha nela (220, SC-5952).
    """
    _, comprovante = _verificado(client, pronto)
    download = baixar(client, pronto.edital, comprovante)
    conteudo = servido(download)
    import io
    import zipfile

    pacote = zipfile.ZipFile(io.BytesIO(conteudo))
    cabecalho, colunas, linhas = conferencia(pacote)
    caminho, resumo = colunas.index("Caminho no pacote"), colunas.index("SHA-256")
    assert sorted(linha[caminho] for linha in linhas) == sorted(documentos_do(pacote))
    for linha in linhas:
        assert sha(pacote.read(linha[caminho])) == linha[resumo]
    registro = ExportacaoDeFormalizacao.objects.get()
    assert sha(conteudo) == registro.hash_do_pacote
    assert len(conteudo) == registro.tamanho
    esperados = {d["sha256"] for d in registro.documentos}
    assert {linha[resumo] for linha in linhas} == esperados
    # O identificador inteiro está na conferência técnica, e o começo dele no nome do arquivo.
    assert cabecalho["Exportação"] == str(registro.id)
    assert f"-{str(registro.id)[:6]}.zip" in download["Content-Disposition"]
    documento = colunas.index("Identificador do documento")
    assert {linha[documento] for linha in linhas} == {d["id"] for d in registro.documentos}


def test_duas_exportacoes_iguais_dao_entradas_identicas(pronto, client):
    """SC-1108: sem mudança, as entradas de documento são idênticas byte a byte."""
    _, comprovante = _verificado(client, pronto)
    respostas = [baixar(client, pronto.edital, comprovante) for _ in range(2)]
    # Quase sempre no mesmo minuto, e nunca com o mesmo nome (220, FR-12300).
    assert respostas[0]["Content-Disposition"] != respostas[1]["Content-Disposition"]
    primeiro, segundo = (abrir_zip(resposta) for resposta in respostas)

    nomes_do_primeiro = documentos_do(primeiro)
    assert nomes_do_primeiro == documentos_do(segundo)
    for nome in nomes_do_primeiro:
        a, b = primeiro.getinfo(nome), segundo.getinfo(nome)
        assert (a.date_time, a.external_attr, a.compress_type, a.flag_bits) == (
            b.date_time,
            b.external_attr,
            b.compress_type,
            b.flag_bits,
        )
        assert primeiro.read(nome) == segundo.read(nome)
    assert ExportacaoDeFormalizacao.objects.count() == 2


def test_parcial_nomeia_os_excluidos_antes_do_download(pronto, client):
    """SC-1105: 1 ausente e 1 divergente em 5 — 3 de 5, os dois nomeados, ZIP `-parcial`."""
    ausente, divergente = pronto.aptas[0][0], pronto.aptas[1][0]
    apagar(documentos_de(pronto.edital, ausente)[0])
    adulterar(documentos_de(pronto.edital, divergente)[2])

    resposta, comprovante = _verificado(client, pronto)
    corpo = resposta.content.decode()
    assert "Pacote parcial: 3 de 5 pessoas incluídas" in corpo
    assert f"{ausente.protocolo} {ausente.nome}" in corpo
    assert "arquivo indisponível" in corpo
    assert f"{divergente.protocolo} {divergente.nome}" in corpo
    assert "arquivo diferente do conferido" in corpo
    assert "Baixar pacote parcial (3 pessoas)" in corpo

    download = baixar(client, pronto.edital, comprovante)
    assert download.status_code == 200
    assert download["Content-Disposition"].endswith('-parcial.zip"')
    pacote = abrir_zip(download)
    assert len(pastas(pacote)) == 3
    assert not any(ausente.protocolo in nome for nome in pacote.namelist())
    # Os dois arquivos da raiz trazem quem ficou de fora, sem arquivo e com o motivo.
    cabecalho, colunas, linhas = conferencia(pacote)
    assert cabecalho["Resultado"] == "Pacote parcial: 3 de 5 pessoas incluídas"
    situacao, caminho = colunas.index("Situação"), colunas.index("Caminho no pacote")
    protocolo = colunas.index("Protocolo")
    do_ausente = [linha for linha in linhas if linha[protocolo] == ausente.protocolo]
    assert len(do_ausente) == 4
    assert {linha[caminho] for linha in do_ausente} == {""}
    assert "arquivo indisponível" in {linha[situacao] for linha in do_ausente}
    do_divergente = [linha for linha in linhas if linha[protocolo] == divergente.protocolo]
    assert "arquivo diferente do conferido" in {linha[situacao] for linha in do_divergente}
    # Na relação, uma linha por pessoa, sem ✓ em quem não entrou (220, FR-12303).
    cabecalho, colunas, linhas = relacao(pacote)
    assert cabecalho["Resultado"] == "Pacote parcial: 3 de 5 pessoas incluídas"
    por_protocolo = {linha[2]: linha for linha in linhas}
    assert len(linhas) == len(por_protocolo) == 5
    assert sorted(linha[3] for linha in linhas) == ["não", "não", "sim", "sim", "sim"]
    for inscricao, motivo in (
        (ausente, "arquivo indisponível"),
        (divergente, "arquivo diferente do conferido"),
    ):
        linha = por_protocolo[inscricao.protocolo]
        assert linha[3] == "não"
        assert sorted(linha[4:]) == sorted([motivo] + ["pessoa não incluída"] * 3)

    registro = ExportacaoDeFormalizacao.objects.get()
    assert registro.resultado == nomes.PARCIAL
    motivos = {p["inscricao"]: p.get("motivo") for p in registro.nao_incluidas}
    assert motivos == {str(ausente.id): "INDISPONIVEL", str(divergente.id): "INTEGRIDADE"}
    historico = client.get(
        reverse("interface:formalizacao-edital", args=[pronto.edital.id])
    ).content.decode()
    assert "Pacote parcial: 3 de 5 pessoas incluídas" in historico


def test_a_selecao_exporta_so_as_marcadas(pronto, client):
    marcadas = [str(i.id) for i in pronto.inscricoes_aptas[:2]]
    resposta, comprovante = _verificado(client, pronto, alcance="selecao", pessoa=marcadas)
    assert "Pacote completo: 2 de 2 pessoas incluídas" in resposta.content.decode()

    pacote = abrir_zip(baixar(client, pronto.edital, comprovante))
    assert len(pastas(pacote)) == 2
    assert ExportacaoDeFormalizacao.objects.get().alcance == nomes.SELECAO


def test_o_recorte_por_perfil(pronto, client):
    resposta, _ = _verificado(client, pronto, alcance="todos", perfil=str(PROFILE_ID))
    assert "Pacote completo: 5 de 5" in resposta.content.decode()

    fora = verificar(
        client, pronto.edital, alcance="todos", perfil="00000000-0000-0000-0000-00000000abcd"
    )
    assert fora.status_code == 404


def test_post_forjado_com_pessoa_fora_do_alcance_recusa_tudo(pronto, client, monkeypatch):
    """FR-3682: um id que não é de pessoa apta derruba a operação inteira, sem ler nada."""
    lidas = contar_leituras(monkeypatch)
    indeferida = pronto.indeferidas[0][0]
    resposta = verificar(
        client,
        pronto.edital,
        alcance="selecao",
        pessoa=[str(pronto.inscricoes_aptas[0].id), str(indeferida.id)],
    )
    assert resposta.status_code == 404
    assert lidas == []
    assert not RegistroAuditoria.objects.filter(operation=nomes.VERIFICAR).exists()


def test_pessoa_unica_completa_sai_num_clique(pronto, client):
    inscricao = pronto.inscricoes_aptas[0]
    resposta = exportar_pessoa(client, pronto.edital, inscricao)

    assert resposta.status_code == 200
    pacote = abrir_zip(resposta)
    assert pastas(pacote) == [f"{inscricao.nome} ({inscricao.protocolo})"]
    registro = ExportacaoDeFormalizacao.objects.get()
    assert (registro.alcance, registro.resultado) == (nomes.PESSOA, nomes.COMPLETO)


# --- O pacote por dentro (220) --------------------------------------------------------------------


def _com_mais_um_perfil(api_client, manager_headers, process_payload, *, draft):
    """O Edital do cenário com um segundo Perfil, cópia do primeiro com identidades próprias."""
    outro = copy.deepcopy(draft["profiles"][0])
    outro.update(id=LOGISTICA, code="P2", name="Logística")
    outro["classificationMilestones"][0]["id"] = identificador(1222, 0)
    for numero, linha in enumerate(outro.get("vacancyTable") or []):
        linha["id"] = identificador(1221, numero)
    draft["profiles"].append(outro)
    return publish_original(api_client, manager_headers, process_payload, draft=draft)


@pytest.fixture
def com_dois_perfis(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, client, seletor
):
    """Zélia, Álvaro e um nome que parece fórmula no primeiro Perfil; Heitor no segundo."""
    from tests.fixtures import documentos_da_convocacao as cenarios

    edital, _, _ = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=documentos_da_formalizacao(),
        prefixo="pacote-220",
        publicar=_com_mais_um_perfil,
    )
    pessoas = {}
    for numero, (nome, perfil) in enumerate(
        [
            ("Zélia Prado", PROFILE_ID),
            ("Álvaro Reis", PROFILE_ID),
            ("=1+1", PROFILE_ID),
            ("Heitor Lima", LOGISTICA),
        ],
        start=1,
    ):
        inscricao = inscrever(edital, numero, nome=nome)
        convocacao = convocar_direto(edital, inscricao, perfil_id=perfil)
        tornar_apta(edital, gestor, inscricao, convocacao, numero=numero)
        pessoas[nome] = inscricao
    definir_documentos(edital, gestor)
    designar_direto(edital, "rui")
    identificar(client, "rui", ["formalizacao"])
    return edital, pessoas


def _pacote_de_todos(client, edital):
    comprovante = comprovante_da(verificar(client, edital))
    return abrir_zip(baixar(client, edital, comprovante))


def test_com_dois_perfis_cada_pessoa_fica_sob_o_seu(com_dois_perfis, client):
    """FR-12280 e FR-12284: `‹Perfil›/‹Nome› (‹protocolo›)/‹Nome› - ‹documento›.pdf`."""
    edital, _ = com_dois_perfis
    pacote = _pacote_de_todos(client, edital)

    assert pastas(pacote) == [
        "Logística/Heitor Lima (INS-2026-F0004)",
        "Perfil/=1+1 (INS-2026-F0003)",
        "Perfil/Zélia Prado (INS-2026-F0001)",
        "Perfil/Álvaro Reis (INS-2026-F0002)",
    ]
    assert {n for n in documentos_do(pacote) if "Heitor" in n} == {
        f"Logística/Heitor Lima (INS-2026-F0004)/Heitor Lima - {documento}.pdf"
        for documento in (
            "Documento de identificação",
            "Certificado do curso",
            "Certidão de nascimento",
            "Histórico escolar",
        )
    }


def test_a_pessoa_unica_sai_na_mesma_pasta_do_pacote_de_todos(com_dois_perfis, client):
    """FR-12281: quem decide o nível do Perfil é o Edital, e não o que há no pacote."""
    edital, pessoas = com_dois_perfis
    todos = _pacote_de_todos(client, edital)
    so_heitor = abrir_zip(exportar_pessoa(client, edital, pessoas["Heitor Lima"]))

    assert documentos_do(so_heitor) == [n for n in documentos_do(todos) if "Heitor" in n]


def test_a_relacao_e_para_trabalhar(com_dois_perfis, client):
    """FR-12295, FR-12296 e FR-12303: uma linha por pessoa, em ordem alfabética, sem fórmula."""
    edital, _ = com_dois_perfis
    pacote = _pacote_de_todos(client, edital)
    cabecalho, colunas, linhas = relacao(pacote)

    assert list(cabecalho) == [
        "Edital",
        "Resultado",
        "Alcance",
        "Gerado em",
        "Gerado por",
        "✓",
        "✓ sem conferência",
    ]
    assert colunas == [
        "Perfil",
        "Nome",
        "Protocolo",
        "No pacote",
        "Documento de identificação",
        "Certificado do curso",
        "Certidão de nascimento",
        "Histórico escolar",
    ]
    da_inscricao, da_convocacao = ["✓ sem conferência"] * 2, ["✓"] * 2
    assert linhas == [
        [perfil, nome, protocolo, "sim", *da_inscricao, *da_convocacao]
        for perfil, nome, protocolo in (
            ("Perfil", "'=1+1", "INS-2026-F0003"),
            ("Perfil", "Álvaro Reis", "INS-2026-F0002"),
            ("Perfil", "Zélia Prado", "INS-2026-F0001"),
            ("Logística", "Heitor Lima", "INS-2026-F0004"),
        )
    ]
    texto = pacote.read(RELACAO).decode()
    assert not re.search(r"[0-9a-f]{64}|[0-9a-f]{8}-[0-9a-f]{4}-|\.pdf", texto)
    # As pessoas saem na mesma ordem nos dois arquivos.
    _, _, da_conferencia = conferencia(pacote)
    assert [linha[2] for linha in linhas] == list(
        dict.fromkeys(linha[0] for linha in da_conferencia)
    )


def test_a_relacao_escreve_o_que_falta(pronto, client, gestor):
    """FR-12303: quem não enviou o documento facultativo tem a falta escrita, e não um vazio."""
    sem_certificado = inscrever(pronto.edital, 901, documentos=(IDENTIDADE,))
    tornar_apta(
        pronto.edital,
        gestor,
        sem_certificado,
        convocar_direto(pronto.edital, sem_certificado),
        numero=901,
    )
    _, colunas, linhas = relacao(_pacote_de_todos(client, pronto.edital))

    linha = next(linha for linha in linhas if linha[2] == sem_certificado.protocolo)
    assert dict(zip(colunas[3:], linha[3:], strict=True)) == {
        "No pacote": "sim",
        "Documento de identificação": "✓ sem conferência",
        "Certificado do curso": "não apresentado",
        "Certidão de nascimento": "✓",
        "Histórico escolar": "✓",
    }


def test_nenhum_dos_dois_arquivos_traz_cpf_contato_ou_nome_original(com_dois_perfis, client):
    """FR-12299: a varredura é do texto inteiro, e não só do nome das colunas."""
    edital, pessoas = com_dois_perfis
    pacote = _pacote_de_todos(client, edital)
    originais = {
        documento.nome_original
        for inscricao in pessoas.values()
        for documento in inscricao.documentos.all()
    }
    assert originais
    for nome in (RELACAO, CONFERENCIA):
        texto = pacote.read(nome).decode()
        assert "111.444.777-35" not in texto and "11144477735" not in texto
        assert "@exemplo.test" not in texto
        assert not [original for original in originais if original in texto]


def test_o_download_avulso_diz_de_quem_e_e_o_que_e(pronto, client):
    """FR-3677 e FR-12284, pela página do setor."""
    inscricao = pronto.inscricoes_aptas[0]
    documento = next(
        d for d in documentos_de(pronto.edital, inscricao) if d.nome == "Histórico escolar"
    )
    resposta = client.get(
        reverse(
            "interface:formalizacao-documento",
            args=[pronto.edital.id, inscricao.id, documento.origem, documento.objeto_id],
        ),
        {"baixar": "1"},
    )
    assert resposta.status_code == 200
    assert sha(servido(resposta)) == documento.hash_esperado
    nome = unquote(resposta["Content-Disposition"])
    assert nome.endswith(f"{inscricao.nome} - Histórico escolar.pdf")


def test_pessoa_unica_com_falha_recebe_pagina_e_nada_e_registrado(pronto, client):
    """FR-3685: com falha, uma página com o motivo, e não um ZIP; nenhum registro."""
    inscricao = pronto.inscricoes_aptas[0]
    apagar(documentos_de(pronto.edital, inscricao)[1])
    resposta = exportar_pessoa(client, pronto.edital, inscricao)

    assert resposta.status_code == 409
    assert resposta["Content-Type"].startswith("text/html")
    corpo = resposta.content.decode()
    assert "O pacote desta pessoa não foi gerado" in corpo
    assert "arquivo indisponível" in corpo
    assert not ExportacaoDeFormalizacao.objects.exists()
    recusa = RegistroAuditoria.objects.get(operation=nomes.RECUSAR)
    assert recusa.reason == nomes.RECUSA_PESSOA_INCOMPLETA


def test_verificacao_sem_pessoa_incluivel_nao_tem_botao(pronto, client):
    for inscricao in pronto.inscricoes_aptas:
        apagar(documentos_de(pronto.edital, inscricao)[0])
    resposta, comprovante = _verificado(client, pronto)

    corpo = resposta.content.decode()
    assert "Nenhuma pessoa pode entrar no pacote" in corpo
    assert "Baixar pacote" not in corpo
    assert comprovante is None
    assert not ExportacaoDeFormalizacao.objects.exists()


def _apta_sem_titulos(cenario, gestor):
    from tests.fixtures.formalizacao import (
        CERTIFICADO_DO_CURSO,
        convocar_direto,
        inscrever,
        tornar_apta,
    )

    inscricao = inscrever(cenario.edital, 900, documentos=(IDENTIDADE, CERTIFICADO_DO_CURSO))
    tornar_apta(
        cenario.edital, gestor, inscricao, convocar_direto(cenario.edital, inscricao), numero=900
    )
    return inscricao


def test_quem_nao_tem_documento_a_exportar_nao_entra_na_exportacao(pronto, client, gestor):
    """Revisão do PR #373: a apta sem documento definido aplicável não é "incluída" num pacote."""
    from tests.fixtures.formalizacao import TITULOS

    sem_titulos = _apta_sem_titulos(pronto, gestor)
    definir_documentos(pronto.edital, gestor, requisitos=[TITULOS], motivo="Só os títulos")
    apagar(documentos_de(pronto.edital, pronto.inscricoes_aptas[0])[0])

    resposta, comprovante = _verificado(client, pronto)
    corpo = resposta.content.decode()
    assert "Pacote parcial: 4 de 5 pessoas incluídas" in corpo
    assert sem_titulos.protocolo not in corpo

    download = baixar(client, pronto.edital, comprovante)
    assert download.status_code == 200
    abrir_zip(download)
    registro = ExportacaoDeFormalizacao.objects.get()
    assert str(sem_titulos.id) not in {p["inscricao"] for p in registro.pessoas}
    assert registro.quantidade_de_arquivos == 4


def test_so_quem_nao_tem_documento_sobra_e_nao_ha_o_que_baixar(pronto, client, gestor):
    """O caso que derrubava o download: as demais excluídas, e só a sem documento "incluída"."""
    from tests.fixtures.formalizacao import TITULOS

    _apta_sem_titulos(pronto, gestor)
    definir_documentos(pronto.edital, gestor, requisitos=[TITULOS], motivo="Só os títulos")
    for inscricao in pronto.inscricoes_aptas:
        apagar(documentos_de(pronto.edital, inscricao)[0])

    resposta, comprovante = _verificado(client, pronto)
    corpo = resposta.content.decode()
    assert "Pacote parcial: 0 de 5 pessoas incluídas" in corpo
    assert "Baixar pacote" not in corpo
    assert comprovante is None
    assert not RegistroAuditoria.objects.filter(operation=nomes.INTERROMPER).exists()


# --- A verificação defasada: as cinco mudanças da FR-3689b ---------------------------------------


def _defasada(client, cenario, comprovante):
    resposta = baixar(client, cenario.edital, comprovante)
    assert resposta.status_code == 409, resposta.status_code
    assert resposta["Content-Type"].startswith("text/html")
    corpo = resposta.content.decode()
    assert "Algo mudou desde a verificação" in corpo
    assert "Verificar de novo" in corpo
    assert not ExportacaoDeFormalizacao.objects.exists()
    assert RegistroAuditoria.objects.filter(
        operation=nomes.RECUSAR, reason=nomes.RECUSA_DEFASADA
    ).exists()


def test_defasada_pelo_desfecho(pronto, client, gestor):
    _, comprovante = _verificado(client, pronto)
    _, convocacao = pronto.aptas[2]
    desfechar(
        actor=gestor,
        processo_id=pronto.edital.processo_id,
        convocacao_id=convocacao.id,
        especie=nomes_da_convocacao.INDEFERIMENTO,
        fundamento="Correção.",
        motivo="Aceite registrado por engano",
        idempotency_key="defasa-117",
        correlation_id="teste-117",
    )
    _defasada(client, pronto, comprovante)


def test_defasada_pela_designacao_revogada_e_concedida_de_novo(pronto, client):
    _, comprovante = _verificado(client, pronto)
    designacao = pronto.edital.designacoes_da_formalizacao.get()
    RevogacaoDaDesignacao.objects.create(
        designacao=designacao,
        motivo="Troca",
        revogado_por="gil",
        unidade_de_atuacao="cefor",
        revogado_em=timezone.now(),
    )
    designar_direto(pronto.edital, "rui")
    _defasada(client, pronto, comprovante)


def test_defasada_pela_definicao(pronto, client, gestor):
    _, comprovante = _verificado(client, pronto)
    definir_documentos(pronto.edital, gestor, requisitos=[IDENTIDADE], motivo="Minimização")
    _defasada(client, pronto, comprovante)


def test_defasada_pelo_arquivo_trocado(pronto, client):
    _, comprovante = _verificado(client, pronto)
    adulterar(documentos_de(pronto.edital, pronto.inscricoes_aptas[3])[1])
    _defasada(client, pronto, comprovante)


def test_defasada_pelo_excluido_restaurado(pronto, client):
    """Caso-limite: a pessoa excluída por arquivo ausente teria o arquivo de volta (FR-3689b)."""
    documento = documentos_de(pronto.edital, pronto.inscricoes_aptas[0])[0]
    original = guardar(documento)
    apagar(documento)
    resposta, comprovante = _verificado(client, pronto)
    assert "Pacote parcial: 4 de 5" in resposta.content.decode()

    restaurar(documento, original)
    _defasada(client, pronto, comprovante)


def test_defasada_pelo_motivo_trocado(pronto, client):
    documento = documentos_de(pronto.edital, pronto.inscricoes_aptas[0])[0]
    original = guardar(documento)
    apagar(documento)
    _, comprovante = _verificado(client, pronto)

    restaurar(documento, original + b"diferente")
    _defasada(client, pronto, comprovante)


def test_a_revogacao_da_designacao_entre_os_passos_e_inexistente(pronto, client, monkeypatch):
    """A revogação dá a recusa da matriz, e não a defasada (US4, cenário 3)."""
    _, comprovante = _verificado(client, pronto)
    RevogacaoDaDesignacao.objects.create(
        designacao=pronto.edital.designacoes_da_formalizacao.get(),
        motivo="Saiu",
        revogado_por="gil",
        unidade_de_atuacao="cefor",
        revogado_em=timezone.now(),
    )
    lidas = contar_leituras(monkeypatch)
    assert baixar(client, pronto.edital, comprovante).status_code == 404
    assert lidas == []

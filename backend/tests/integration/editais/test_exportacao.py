"""Exportar um Edital e iniciar outro a partir do arquivo, pelos comandos (253).

A base é a origem rica do `023` (`base_rica`): sorteio, Modalidade com Regra Normativa, desempate
por Etapa e por fato, corte que governa Etapa e anexo vinculado a documento. É a que exercita as
referências que a gravação não confere — e a que mostrou, no estudo, que nenhuma identidade da
origem chega ao destino.
"""

import io
import json
import re
import zipfile
from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.editais.application.reaproveitamento import rascunho_vazio
from processo_seletivo.editais.exportacao import arquivo
from processo_seletivo.editais.models.anexos import AnexoEdital
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from tests.conftest import ator_institucional
from tests.fixtures.publicacao import create_retification, publish_retification

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
ELABORADORA = ator_institucional("elaboradora", "edital:elaborar")
# O que a cópia não aplica, por regra escrita: identificação (023, FR-007), contato (238,
# FR-14007), extração do sorteio (116, FR-3715) e a situação dos Eventos (023, FR-008a).
NAO_SE_APLICA = {
    "editalId",
    "processoId",
    "processoCode",
    "processoTitle",
    "number",
    "year",
    "title",
    "description",
    "contactEmail",
    "contactPhone",
    "contactPhoneIsWhatsapp",
    "contactHours",
    "occurrence",
    "occurrenceAt",
    "status",
}


def exportar(edital, ator=ELABORADORA, **campos):
    return servico.exportar_edital(actor=ator, edital_id=edital.id, correlation_id="253", **campos)


def importar(edital, dados, ator=ELABORADORA, *, chave="importar-253-0001"):
    edital.refresh_from_db()
    return servico.importar_edital_exportado(
        actor=ator,
        edital_id=edital.id,
        expected_revision=edital.revision,
        dados=dados,
        nome_do_arquivo="ensaio.gps",
        idempotency_key=chave,
        correlation_id="253",
    )


def regravar(dados, *, manifesto=None, conteudo=None, sem=(), mais=None):
    """O mesmo zip com um item trocado, retirado ou acrescentado — para as recusas."""
    origem = zipfile.ZipFile(io.BytesIO(dados))
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as novo:
        for info in origem.infolist():
            if info.filename.startswith(tuple(sem)) if sem else False:
                continue
            corpo = origem.read(info.filename)
            if info.filename == "manifesto.json" and manifesto is not None:
                corpo = json.dumps(manifesto).encode()
            if info.filename == "conteudo.json" and conteudo is not None:
                corpo = json.dumps(conteudo).encode()
            novo.writestr(info.filename, corpo)
        for nome, corpo in (mais or {}).items():
            novo.writestr(nome, corpo)
    return memoria.getvalue()


def partes(dados):
    zip_ = zipfile.ZipFile(io.BytesIO(dados))
    return json.loads(zip_.read("manifesto.json")), json.loads(zip_.read("conteudo.json"))


def comparar(a, b):
    """`(mapa de identidades, diferenças)` de dois conteúdos percorridos juntos."""
    mapa, diferencas = {}, []

    def andar(x, y, caminho):
        if isinstance(x, dict) and isinstance(y, dict):
            for chave in sorted(set(x) | set(y)):
                andar(x.get(chave), y.get(chave), f"{caminho}/{chave}")
        elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            for indice, (i, j) in enumerate(zip(x, y, strict=True)):
                andar(i, j, f"{caminho}[{indice}]")
        elif isinstance(x, str) and isinstance(y, str) and UUID.fullmatch(x) and UUID.fullmatch(y):
            if mapa.setdefault(x, y) != y:
                diferencas.append(caminho)
        elif x != y:
            diferencas.append(caminho)

    andar(a, b, "")
    return mapa, diferencas


def eventos(edital, operacao):
    return RegistroAuditoria.objects.filter(aggregate_id=edital.id, operation=operacao)


# ---- exportar -----------------------------------------------------------------------------------


def test_o_arquivo_leva_a_versao_que_vigora_fiel_e_com_os_anexos(base_rica):
    antes = Edital.objects.get(pk=base_rica.pk)
    exportado = exportar(base_rica)

    aberto = servico.abrir(exportado.dados)
    versao = effective_version(edital_id=base_rica.id)
    # Fiel (D-002): o conteúdo é o publicado, e o resumo é o da versão (FR-15702, FR-15708).
    assert aberto.conteudo == versao.content
    assert aberto.manifesto["resumo_do_conteudo"] == versao.content_hash
    assert exportado.resumo_do_conteudo == canonical_sha256(aberto.conteudo)
    anexo = AnexoEdital.objects.select_related("artefato").get(edital=base_rica)
    assert aberto.anexos == {anexo.artefato.document_hash: bytes(anexo.artefato.bytes)}
    assert exportado.nome == f"gps-edital-{base_rica.number}-{base_rica.year}-cefor.gps"
    # Exportar não muda o Edital (FR-15707).
    depois = Edital.objects.get(pk=base_rica.pk)
    assert (depois.status, depois.revision) == (antes.status, antes.revision)


def test_exportar_registra_quem_quando_e_o_resumo_sem_guardar_o_arquivo(base_rica):
    exportado = exportar(base_rica)

    (evento,) = eventos(base_rica, servico.OPERACAO_DE_EXPORTACAO)
    assert evento.actor_subject == "elaboradora"
    assert evento.reason == exportado.resumo_do_conteudo
    assert evento.detalhe["arquivo"] == {
        "nome": exportado.nome,
        "sha256": exportado.sha256,
        "bytes": len(exportado.dados),
    }
    # O registro guarda resumos, e não o arquivo (FR-15706).
    assert len(json.dumps(evento.detalhe)) < 1000


def test_o_manifesto_nao_leva_pessoa_nem_segredo(base_rica, settings):
    settings.SECRET_KEY = "segredo-que-nao-pode-sair"
    exportado = exportar(base_rica)
    manifesto, _ = partes(exportado.dados)

    assert set(manifesto) == {
        "contrato",
        "versao_do_conteudo",
        "resumo_do_conteudo",
        "origem",
        "instalacao",
        "depois_de_publicar",
        "anexos",
    }
    # Só as chaves da lista fechada, e só sim ou não (FR-15704, D-005).
    from processo_seletivo.editais.exportacao import instalacao

    assert set(manifesto["instalacao"]["recursos"]) == set(instalacao.CHAVES)
    assert all(isinstance(v, bool) for v in manifesto["instalacao"]["recursos"].values())
    texto = json.dumps(manifesto)
    for proibido in ("elaboradora", "segredo-que-nao-pode-sair", "localhost", "password"):
        assert proibido not in texto


@pytest.mark.parametrize("situacao", ["EM_ELABORACAO", "EM_REVISAO", "HOMOLOGADO", "CANCELADO"])
def test_so_o_publicado_e_o_encerrado_se_exportam(base_rica, situacao):
    Edital.objects.filter(pk=base_rica.pk).update(status=situacao)

    with pytest.raises(DomainError) as recusa:
        exportar(base_rica)
    assert recusa.value.status == 404
    assert not eventos(base_rica, servico.OPERACAO_DE_EXPORTACAO).exists()


def test_o_encerrado_se_exporta(base_rica):
    Edital.objects.filter(pk=base_rica.pk).update(status="ENCERRADO")

    assert servico.abrir(exportar(base_rica).dados).manifesto["origem"]["situacao"] == "ENCERRADO"


def test_quem_nao_elabora_e_quem_e_de_outra_unidade_nao_exportam(base_rica):
    with pytest.raises(DomainError) as sem_permissao:
        exportar(base_rica, ator_institucional("auditora", "trilha:ler"))
    assert sem_permissao.value.status == 403
    with pytest.raises(DomainError) as de_fora:
        exportar(base_rica, ator_institucional("de-fora", "edital:elaborar", escopo="campus-a"))
    assert de_fora.value.status == 404


def _retificar_as_vagas(api_client, edital, para, *, vigencia=None, sufixo="a"):
    versao = edital.versoes_consolidadas.latest("materialized_at")
    perfil = versao.content["profiles"][0]
    return publish_retification(
        api_client,
        create_retification(
            api_client,
            edital,
            [
                {
                    "targetPath": f"/profiles/id={perfil['id']}/requirements",
                    "operation": "REPLACE",
                    "newValue": [para],
                }
            ],
            effective_at=vigencia.isoformat() if vigencia else None,
            suffix=sufixo,
        ),
        suffix=sufixo,
    )


@pytest.mark.django_db(transaction=True)
def test_a_retificacao_em_vigor_vai_e_a_de_vigencia_futura_nao(api_client, base_rica):
    _retificar_as_vagas(api_client, base_rica, "Graduação em qualquer área.")
    futura = timezone.now() + timedelta(days=15)
    _retificar_as_vagas(
        api_client, base_rica, "Só entra daqui a quinze dias.", vigencia=futura, sufixo="b"
    )

    previa = servico.previa_da_exportacao(actor=ELABORADORA, edital_id=base_rica.id)
    _, conteudo = partes(exportar(base_rica).dados)

    # A vigente (FR-15701): com a primeira Retificação, sem a que ainda não vigora.
    assert conteudo["profiles"][0]["requirements"] == ["Graduação em qualquer área."]
    assert [instante.date() for instante in previa.retificacoes_futuras] == [futura.date()]


# ---- importar -----------------------------------------------------------------------------------


def test_o_importado_tem_a_configuracao_da_origem_com_identidades_novas(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados

    importar(destino, dados, elaboradora)

    origem = elevar(effective_version(edital_id=base_rica.id).content)
    importado = edital_snapshot(Edital.objects.get(pk=destino.pk))
    mapa, diferencas = comparar(origem, importado)
    inesperadas = [d for d in diferencas if d.rsplit("/", 1)[-1].split("[")[0] not in NAO_SE_APLICA]
    assert inesperadas == []
    # Nenhuma identidade da origem chega ao destino (FR-15724; 023, FR-009).
    assert len(mapa) > 20
    assert not set(mapa) & set(mapa.values())
    # Número, título e contato são os do destino (FR-15724, FR-15729).
    assert importado["number"] == destino.number
    assert importado["contactEmail"] == "selecao@exemplo.test"
    assert destino.institution_scope == "campus-a"


def test_o_anexo_nasce_no_destino_como_arquivo_proprio_com_os_mesmos_bytes(base_rica, campus):
    destino, elaboradora = campus
    original = AnexoEdital.objects.select_related("artefato").get(edital=base_rica)

    importar(destino, exportar(base_rica).dados, elaboradora)

    copia = AnexoEdital.objects.select_related("artefato").get(edital=destino)
    assert bytes(copia.artefato.bytes) == bytes(original.artefato.bytes)
    assert copia.artefato.document_hash == original.artefato.document_hash
    assert copia.artefato.nome_original == original.artefato.nome_original
    assert copia.artefato_id != original.artefato_id and copia.id != original.id
    # Em rascunho: o destino pode substituí-lo (023, D-007).
    assert copia.artefato.congelado_em is None
    assert copia.artefato.enviado_por == "elaboradora-a"


@pytest.mark.parametrize(
    "declarado",
    ["barema\r\nX-Outro: 1.pdf", 'bare"ma.pdf', "../../barema.pdf", "barema.exe", "", 7, None],
)
def test_o_nome_do_anexo_que_o_arquivo_declara_nao_e_gravado_sem_conferir(
    base_rica, campus, declarado
):
    """O manifesto não entra em resumo nenhum, e o nome vai ao cabeçalho que serve o anexo."""
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    manifesto = partes(dados)[0]
    manifesto["anexos"][0]["nome"] = declarado

    importar(destino, regravar(dados, manifesto=manifesto), elaboradora)

    copia = AnexoEdital.objects.select_related("artefato").get(edital=destino)
    assert copia.artefato.nome_original == "anexo.pdf"


def test_o_registro_da_importacao_e_a_memoria_dela(base_rica, campus):
    destino, elaboradora = campus
    exportado = exportar(base_rica)

    importar(destino, exportado.dados, elaboradora)

    (evento,) = eventos(destino, servico.OPERACAO_DE_IMPORTACAO)
    detalhe = evento.detalhe
    # O mesmo resumo dos dois lados (D-002, FR-15727).
    (da_origem,) = eventos(base_rica, servico.OPERACAO_DE_EXPORTACAO)
    assert evento.reason == da_origem.reason == exportado.resumo_do_conteudo
    assert detalhe["arquivo"] == {
        "nome": "ensaio.gps",
        "sha256": exportado.sha256,
        "bytes": len(exportado.dados),
    }
    assert detalhe["versao_do_conteudo"]["aplicada"] == SCHEMA_VERSION
    assert detalhe["origem"]["edital"] == f"{base_rica.number}/{base_rica.year}"
    assert detalhe["origem"]["unidade"]["codigo"] == "cefor"
    assert {item["categoria"] for item in detalhe["revisar"]} >= {"vagas", "datas", "anexos"}
    # O retrato guarda resumos, e não conteúdo (FR-15762).
    assert set(detalhe["retrato"]) == {
        "perfis",
        "vagas",
        "cronograma",
        "etapas",
        "barema",
        "classificacao",
        "documentos",
        "inscricao",
        "anexos",
        "texto",
        "ordem",
    }
    assert all(
        re.fullmatch(r"[0-9a-f]{16}", resumo)
        for chave, parte in detalhe["retrato"].items()
        if chave != "ordem"
        for resumo in parte.values()
    )
    # E a ordem, só as identidades do destino, por grupo: nenhum valor do Edital.
    assert all(
        UUID.fullmatch(identidade)
        for grupos in detalhe["retrato"]["ordem"].values()
        for sequencia in grupos.values()
        for identidade in sequencia
    )


def test_a_importacao_nao_cria_edital_nem_submete_nem_publica(base_rica, campus):
    destino, elaboradora = campus
    quantos = Edital.objects.count()

    importado = importar(destino, exportar(base_rica).dados, elaboradora)

    assert Edital.objects.count() == quantos
    assert importado.status == Edital.Status.EM_ELABORACAO
    assert not importado.versoes_consolidadas.exists()


def test_a_repeticao_do_mesmo_pedido_termina_onde_o_primeiro_terminou(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    revisao = destino.revision

    primeiro = importar(destino, dados, elaboradora)
    # A mesma chave e a revisão de antes, como o segundo clique do mesmo formulário.
    segundo = servico.importar_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=revisao,
        dados=dados,
        idempotency_key="importar-253-0001",
    )

    assert segundo.pk == primeiro.pk
    assert eventos(destino, servico.OPERACAO_DE_IMPORTACAO).count() == 1


def test_o_rascunho_com_conteudo_nao_recebe_a_importacao(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    importar(destino, dados, elaboradora)

    with pytest.raises(DomainError) as recusa:
        importar(destino, dados, elaboradora, chave="importar-253-0002")
    # Sem oferta de substituição (D-009, FR-15721).
    assert recusa.value.code == "draft_not_empty"


def test_quem_nao_elabora_no_destino_nao_importa(base_rica, campus):
    destino, _ = campus
    dados = exportar(base_rica).dados

    with pytest.raises(DomainError) as de_fora:
        importar(destino, dados, ELABORADORA)  # elabora no Cefor, e o destino é do campus
    assert de_fora.value.status == 404
    with pytest.raises(DomainError) as sem_permissao:
        importar(destino, dados, ator_institucional("auditora", "trilha:ler", escopo="campus-a"))
    assert sem_permissao.value.status == 403
    assert rascunho_vazio(Edital.objects.get(pk=destino.pk))


# ---- recusar ------------------------------------------------------------------------------------


def _arquivos_ruins(dados):
    manifesto, conteudo = partes(dados)
    mexido = json.loads(json.dumps(conteudo))
    mexido["profiles"][0]["immediateVacancies"] += 1
    futuro = {**conteudo, "schemaVersion": SCHEMA_VERSION + 3}
    antigo = {**conteudo, "schemaVersion": 2}
    orfao = json.loads(json.dumps(conteudo))
    orfao["stages"][0]["scheduleEventId"] = "00000000-0000-4000-8000-00000000dead"
    # O que só quem monta o arquivo à mão escreve, com o resumo refeito (revisão de código): a
    # forma errada, a data que não existe, o que o banco recusa e os níveis sem fim.
    perfil_em_texto = {**conteudo, "profiles": ["um perfil"]}
    data_que_nao_existe = json.loads(json.dumps(conteudo))
    data_que_nao_existe["schedule"][0]["startAt"] = "2027-13-45T08:00:00-03:00"
    ordens_repetidas = json.loads(json.dumps(conteudo))
    ordens_repetidas["attachments"].append(
        {**ordens_repetidas["attachments"][0], "id": "00000000-0000-4000-8000-0000000000a2"}
    )
    rotulo_que_nao_cabe = json.loads(json.dumps(conteudo))
    rotulo_que_nao_cabe["attachments"][0]["label"] = "ANEXO " + "I" * 300
    fundo = {"nivel": None}
    for _ in range(40):
        fundo = {"nivel": fundo}
    niveis_sem_fim = {**conteudo, "sobra": fundo}

    def com_resumo(conteudo_novo):
        return regravar(
            dados,
            conteudo=conteudo_novo,
            manifesto={
                **manifesto,
                "versao_do_conteudo": conteudo_novo["schemaVersion"],
                "resumo_do_conteudo": canonical_sha256(conteudo_novo),
            },
        )

    return {
        "vaga alterada sem refazer o resumo": (regravar(dados, conteudo=mexido), arquivo.ALTERADO),
        "versão mais nova do GPS": (com_resumo(futuro), arquivo.VERSAO_MAIS_NOVA),
        "versão antiga demais": (com_resumo(antigo), arquivo.VERSAO_ANTIGA),
        "um PDF qualquer": (b"%PDF-1.4 isto nao e um edital", arquivo.NAO_E_DO_GPS),
        "o JSON da 183": (b'{"contrato": "gps.edital.configuracao/1"}', arquivo.NAO_E_DO_GPS),
        "anexo retirado": (regravar(dados, sem=("anexos/",)), arquivo.ALTERADO),
        "item a mais": (regravar(dados, mais={"../fora.txt": b"x"}), arquivo.NAO_E_DO_GPS),
        "outro contrato": (
            regravar(dados, manifesto={**manifesto, "contrato": "gps.edital.exportacao/9"}),
            arquivo.NAO_E_DO_GPS,
        ),
        "referência que não leva a lugar nenhum": (com_resumo(orfao), servico.INCONSISTENTE),
        "Perfil que é texto": (com_resumo(perfil_em_texto), servico.INCONSISTENTE),
        "data que não existe": (com_resumo(data_que_nao_existe), servico.INCONSISTENTE),
        "dois anexos na mesma ordem": (com_resumo(ordens_repetidas), servico.INCONSISTENTE),
        "rótulo de anexo que não cabe": (com_resumo(rotulo_que_nao_cabe), servico.INCONSISTENTE),
        "níveis demais": (com_resumo(niveis_sem_fim), arquivo.NAO_E_DO_GPS),
    }


def test_nenhuma_recusa_grava_nada(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    trilha = RegistroAuditoria.objects.count()

    for caso, (ruim, esperado) in _arquivos_ruins(dados).items():
        conferencia = servico.conferir_edital_exportado(
            actor=elaboradora, edital_id=destino.id, expected_revision=destino.revision, dados=ruim
        )
        assert conferencia.recusa is not None, caso
        assert conferencia.recusa.codigo == esperado, caso
        with pytest.raises((arquivo.Recusa, DomainError)):
            importar(destino, ruim, elaboradora, chave=f"ruim-{abs(hash(caso))}")

    # Nem linha, nem evento, nem avanço de revisão (FR-15714, SC-8653).
    destino.refresh_from_db()
    assert rascunho_vazio(destino)
    assert destino.revision == 1
    assert RegistroAuditoria.objects.count() == trilha
    assert not AnexoEdital.objects.filter(edital=destino).exists()


def test_a_conferencia_diz_tudo_e_nao_deixa_nada(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    trilha = RegistroAuditoria.objects.count()
    vistos = []

    conferencia = servico.conferir_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=dados,
        nome_do_arquivo="ensaio.gps",
        depois=lambda edital: vistos.append(edital.perfis.count()) or ["pendência"],
    )

    assert conferencia.recusa is None
    assert conferencia.resumo["perfis"] == vistos[0] > 0
    assert conferencia.resumo["anexos"] == 1
    assert conferencia.pendencias_do_gps == ["pendência"]
    assert conferencia.datas["primeira"] <= conferencia.datas["ultima"]
    assert conferencia.convertido is False
    destino.refresh_from_db()
    assert rascunho_vazio(destino) and destino.revision == 1
    assert RegistroAuditoria.objects.count() == trilha


def test_o_zip_que_declara_menos_do_que_tem_e_recusado_pelo_que_foi_lido(base_rica, settings):
    dados = exportar(base_rica).dados
    # O teto do conteúdo abaixo do conteúdo real: a leitura para no limite, e não no declarado.
    settings.EDITAL_EXPORTADO_LIMITE_DO_CONTEUDO_BYTES = 1024

    with pytest.raises(arquivo.Recusa) as recusa:
        servico.abrir(dados)
    assert recusa.value.codigo == arquivo.GRANDE_DEMAIS


# ---- as diferenças entre as instalações ---------------------------------------------------------


def _conferir(destino, elaboradora, dados):
    return servico.conferir_edital_exportado(
        actor=elaboradora, edital_id=destino.id, expected_revision=destino.revision, dados=dados
    )


def test_a_renuncia_ligada_na_origem_e_desligada_no_destino_pede_revisao(
    base_rica, campus, settings
):
    destino, elaboradora = campus
    settings.RENUNCIA_A_VAGA = True
    dados = exportar(base_rica).dados
    settings.RENUNCIA_A_VAGA = False
    antes = {chave: getattr(settings, chave) for chave in ("RENUNCIA_A_VAGA",)}

    conferencia = _conferir(destino, elaboradora, dados)

    (renuncia,) = [d for d in conferencia.diferencas if d["chave"] == "renuncia_a_vaga"]
    assert (renuncia["origem"], renuncia["destino"]) == ("Habilitada", "Desabilitada")
    assert renuncia["nivel_legivel"] == "Pede revisão"
    # Nada da instalação mudou (FR-15743).
    assert {chave: getattr(settings, chave) for chave in antes} == antes


def test_a_fonte_que_o_destino_nao_tem_pede_a_escolha_ao_importar(base_rica, campus, settings):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = False
    trilha = RegistroAuditoria.objects.count()

    conferencia = _conferir(destino, elaboradora, dados)

    # O rascunho recusa fonte que a instalação não consulta (046): sem a escolha, nada se grava.
    assert conferencia.recusa is None and conferencia.falta_a_fonte
    assert conferencia.fontes_ausentes == ["Fonte de demonstração"]
    assert "Loteria Federal" in conferencia.fontes_daqui
    (fonte,) = [d for d in conferencia.diferencas if d["chave"] == "fonte_do_sorteio"]
    assert fonte["nivel_legivel"] == "Pede uma escolha para importar"
    assert conferencia.diferencas[0] == fonte  # a que mais pesa vem primeiro
    with pytest.raises(DomainError) as recusa:
        importar(destino, dados, elaboradora)
    assert recusa.value.code == servico.FALTA_A_FONTE
    assert RegistroAuditoria.objects.count() == trilha

    escolhida = servico.conferir_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=dados,
        fonte_do_sorteio="Loteria Federal",
    )
    assert escolhida.recusa is None and not escolhida.falta_a_fonte
    servico.importar_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=dados,
        idempotency_key="importar-253-fonte",
        fonte_do_sorteio="Loteria Federal",
    )

    importado = edital_snapshot(Edital.objects.get(pk=destino.pk))
    from processo_seletivo.editais.exportacao import instalacao

    assert instalacao.fontes_do_edital(importado) == ["Loteria Federal"]
    registro = servico.importacao_do_exportado(destino)
    assert registro.detalhe["fonte_trocada"] == {
        "de": ["Fonte de demonstração"],
        "para": "Loteria Federal",
    }


def test_a_fonte_que_a_instalacao_nao_oferece_nao_vale_como_escolha(base_rica, campus, settings):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = False

    conferencia = servico.conferir_edital_exportado(
        actor=elaboradora,
        edital_id=destino.id,
        expected_revision=destino.revision,
        dados=dados,
        fonte_do_sorteio="Fonte inventada",
    )

    assert conferencia.falta_a_fonte


def test_o_que_nao_alcanca_o_edital_nao_aparece(base_rica, campus, settings):
    destino, elaboradora = campus
    settings.VERIFICACAO_POR_VIDEO = True
    dados = exportar(base_rica).dados
    settings.VERIFICACAO_POR_VIDEO = False

    # A base não tem Etapa com vídeo: a diferença existe e não interessa a este Edital.
    assert "verificacao_por_video" not in {
        d["chave"] for d in _conferir(destino, elaboradora, dados).diferencas
    }


def test_sem_os_indicadores_a_comparacao_nao_se_faz(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(base_rica).dados
    manifesto, _ = partes(dados)
    sem = {chave: valor for chave, valor in manifesto.items() if chave != "instalacao"}

    # `None`, e não lista vazia: "não pude comparar" não é "não há diferença" (FR-15744).
    assert _conferir(destino, elaboradora, regravar(dados, manifesto=sem)).diferencas is None


# ---- o que se refaz depois de publicar ----------------------------------------------------------


def test_o_que_existia_na_origem_viaja_so_como_noticia(base_rica, campus):
    destino, elaboradora = campus
    dados = exportar(
        base_rica,
        depois_de_publicar={
            "agendas": ["Prova Didática", "Prova Didática", 7, "x" * 900],
            "orientacoes_de_atendimento": True,
            "textos_depois_da_vaga": ["Polo Serra"],
            "sequencias_transcritas": [],
            "documentos_da_formalizacao": "sim",
            "bancas": [{"nome": "Fulana", "link": "https://sala.exemplo"}],
        },
    ).dados
    manifesto, _ = partes(dados)

    # Só a forma conhecida sai: nomes cortados, sem repetição, e nada de chave a mais.
    assert manifesto["depois_de_publicar"] == {
        "agendas": ["Prova Didática", "x" * 255],
        "orientacoes_de_atendimento": True,
        "textos_depois_da_vaga": ["Polo Serra"],
        "sequencias_transcritas": [],
        "documentos_da_formalizacao": False,
    }
    conferencia = _conferir(destino, elaboradora, dados)
    assert conferencia.refazer[0] == "A agenda da Etapa «Prova Didática»."
    assert "As orientações para o atendimento da convocação." in conferencia.refazer
    importar(destino, dados, elaboradora)
    registro = servico.importacao_do_exportado(destino)
    assert servico.o_que_refazer(registro) == conferencia.refazer


# ---- o que mudou desde a importação -------------------------------------------------------------


def test_o_rascunho_recem_importado_esta_como_entrou(base_rica, campus):
    destino, elaboradora = campus
    importar(destino, exportar(base_rica).dados, elaboradora)
    destino.refresh_from_db()

    linhas = servico.o_que_mudou(servico.importacao_do_exportado(destino), edital_snapshot(destino))

    assert [linha["rotulo"] for linha in linhas][:3] == [
        "Perfis de Vaga",
        "Vagas e reservas",
        "Cronograma",
    ]
    assert all(linha["preservado"] for linha in linhas)


def test_a_data_e_o_desempate_mudados_aparecem_e_o_resto_fica(base_rica, campus):
    from processo_seletivo.editais.models.cronograma import EventoCronograma
    from processo_seletivo.editais.models.perfis import CriterioDesempate

    destino, elaboradora = campus
    importar(destino, exportar(base_rica).dados, elaboradora)
    for evento in EventoCronograma.objects.filter(cronograma__edital=destino):
        evento.start_at += timedelta(days=56)
        evento.end_at = evento.end_at and evento.end_at + timedelta(days=56)
        evento.save()
    criterio = CriterioDesempate.objects.filter(marco__perfil__edital=destino).first()
    criterio.delete()
    # O contato e a extração declarados aqui não são alteração (FR-15761).
    Edital.objects.filter(pk=destino.pk).update(contato_email="outro@campus.exemplo")
    destino.refresh_from_db()

    linhas = {
        linha["parte"]: linha
        for linha in servico.o_que_mudou(
            servico.importacao_do_exportado(destino), edital_snapshot(destino)
        )
    }

    quantos = EventoCronograma.objects.filter(cronograma__edital=destino).count()
    assert linhas["cronograma"]["frase"] == f"{quantos} Eventos alterados"
    assert linhas["classificacao"]["preservado"] is False
    for parte in ("perfis", "vagas", "etapas", "documentos", "anexos", "texto", "inscricao"):
        assert linhas[parte]["preservado"], parte

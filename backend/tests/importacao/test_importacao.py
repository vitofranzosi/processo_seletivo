"""O comando de importação contra o banco (183; FR-8500, FR-8502, FR-8513, FR-8536, FR-8541 a
FR-8546, FR-8558, FR-8561; SC-2960).

Os arquivos de regressão são os cinco editais reais da prova de conceito, convertidos para o
contrato 1 sem mexer em valor (`arquivos/LEIA-ME.md`). Importar todos é o critério SC-2960.
"""

import json

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.importacao import (
    OPERACAO,
    importar_configuracao,
)
from processo_seletivo.editais.importacao.leitura import Recusa
from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.documentos import DocumentoExigido
from processo_seletivo.editais.models.etapas import CriterioAvaliacao, EtapaAvaliacao
from processo_seletivo.editais.models.perfis import (
    LinhaDoQuadroDeVagas,
    ModalidadeConcorrencia,
    PerfilVaga,
    RegraNormativa,
)
from processo_seletivo.editais.models.secoes import SecaoEdital
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.importacao.conftest import (
    EDITAIS_DA_PROVA,
    conteudo,
    decisoes_completas,
    documento,
    importar,
    novo_edital,
)
from tests.unit.editais.importacao.base import arquivo_minimo, em_bytes

pytestmark = pytest.mark.django_db

# O que cada edital da prova deve materializar, depois das decisões (medido na prova e no
# contrato 1). Perfis, Modalidades, Regras Normativas, linhas do quadro, Eventos, Etapas,
# critérios, documentos, seções. As linhas do quadro do 76, do 77 e do 14 não vêm do arquivo: o
# `replace_draft` deriva a linha geral de todo Perfil sem lista reservada (027, FR-316).
ESPERADO = {
    "e76": (5, 0, 0, 5, 5, 0, 0, 5, 7),
    "e77": (1, 0, 0, 1, 11, 1, 0, 6, 12),
    "e28": (7, 14, 14, 21, 18, 3, 0, 10, 14),
    "e14": (7, 0, 0, 7, 13, 2, 10, 6, 9),
    "e173": (1, 2, 0, 0, 12, 2, 5, 12, 10),
}


def _contar(edital):
    return (
        PerfilVaga.objects.filter(edital=edital).count(),
        ModalidadeConcorrencia.objects.filter(perfil__edital=edital).count(),
        RegraNormativa.objects.filter(modalidade__perfil__edital=edital).count(),
        LinhaDoQuadroDeVagas.objects.filter(perfil__edital=edital).count(),
        EventoCronograma.objects.filter(cronograma__edital=edital).count(),
        EtapaAvaliacao.objects.filter(edital=edital).count(),
        CriterioAvaliacao.objects.filter(etapa__edital=edital).count(),
        DocumentoExigido.objects.filter(edital=edital).count(),
        SecaoEdital.objects.filter(edital=edital).count(),
    )


@pytest.mark.parametrize("nome", EDITAIS_DA_PROVA)
def test_os_editais_da_prova_importam_com_as_decisoes(nome, edital_vazio, elaborador):
    editado, preparo = importar(edital_vazio, elaborador, conteudo(nome), nome=f"{nome}.json")
    assert _contar(editado) == ESPERADO[nome]
    assert editado.revision == edital_vazio.revision + 1
    eventos = RegistroAuditoria.objects.filter(aggregate_id=editado.pk, operation=OPERACAO)
    assert eventos.count() == 1
    assert preparo.traducao.resumo["perfis"] == ESPERADO[nome][0]


def test_o_detalhe_da_trilha_tem_proveniencia_e_nenhum_valor_normativo(edital_vazio, elaborador):
    editado, preparo = importar(edital_vazio, elaborador, conteudo("e28"), nome="e28.json")
    evento = RegistroAuditoria.objects.get(aggregate_id=editado.pk, operation=OPERACAO)
    detalhe = evento.detalhe
    assert detalhe["versao"] == 1 and detalhe["contrato"] == "gps.edital.configuracao/1"
    assert (
        detalhe["arquivo"]["sha256"] == preparo.sha256 and detalhe["arquivo"]["nome"] == "e28.json"
    )
    assert preparo.sha256 in evento.reason
    assert len(detalhe["origens"]) == 52 and detalhe["pendencias"] and detalhe["decisoes"]
    # Nenhum valor normativo: nem texto de seção, nem data, nem quantidade.
    texto = json.dumps(detalhe, ensure_ascii=False)
    secao = SecaoEdital.objects.filter(edital=editado).order_by("-content").first().content
    assert secao[:200] not in texto
    assert "immediateVacancies" not in texto and "startAt" not in texto
    assert set(detalhe) == {
        "versao",
        "contrato",
        "arquivo",
        "fonte",
        "produzido_por",
        "origens",
        "pendencias",
        "nao_importados",
        "derivados",
        "decisoes",
        "avisos",
        "extensoes",
        "resumo",
    }


def test_a_identidade_do_edital_de_destino_nao_muda(edital_vazio, elaborador):
    antes = (edital_vazio.number, edital_vazio.year, edital_vazio.title, edital_vazio.description)
    editado, preparo = importar(edital_vazio, elaborador, conteudo("e77"))
    assert (editado.number, editado.year, editado.title, editado.description) == antes
    assert any(a["codigo"] == "identificacao_divergente" for a in preparo.traducao.avisos)


def test_o_teto_entra_pela_regra_do_teto(edital_vazio, elaborador):
    editado, _ = importar(edital_vazio, elaborador, conteudo("e14"))
    assert editado.max_inscricoes_por_candidato == 1


def test_recusa_do_dominio_nomeia_o_objeto_pela_referencia(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"] = {"data": "2027-03-20", "hora": "08:00"}
    with pytest.raises(Recusa) as erro:
        importar(edital_vazio, elaborador, em_bytes(doc))
    assert erro.value.camada == "dominio"
    assert erro.value.problemas[0].onde == "ev-insc"
    assert "Período de inscrições" in erro.value.problemas[0].mensagem
    assert _contar(Edital.objects.get(pk=edital_vazio.pk)) == (0,) * 9


def test_barema_que_nao_fecha_e_recusado_sem_mexer_na_maxima(edital_vazio, elaborador):
    doc = arquivo_minimo()
    origem = doc["perfis"][0]["origem"]
    doc["etapas"] = [
        {
            "ref": "et-titulos",
            "nome": "Títulos",
            "ordem": 1,
            "forma": "pontuada",
            "eliminatoria": False,
            "classificatoria": True,
            "nota_maxima": "100",
            "origem": origem,
            "criterios": [
                {"ref": "c1", "nome": "Doutorado", "pontuacao_maxima": "60", "origem": origem},
                {"ref": "c2", "nome": "Mestrado", "pontuacao_maxima": "63", "origem": origem},
            ],
        }
    ]
    with pytest.raises(Recusa) as erro:
        importar(edital_vazio, elaborador, em_bytes(doc))
    assert erro.value.camada == "dominio" and "123" in erro.value.problemas[0].mensagem


def test_decisao_pendente_impede_a_importacao_definitiva(edital_vazio, elaborador):
    with pytest.raises(Recusa) as erro:
        importar(edital_vazio, elaborador, conteudo("e77"), decisoes={})
    assert erro.value.camada == "decisoes" and len(erro.value.problemas) == 14


def test_repeticao_com_a_mesma_chave_devolve_o_mesmo_edital(edital_vazio, elaborador):
    a, _ = importar(edital_vazio, elaborador, conteudo("e76"), chave="mesma-chave-0001")
    b, _ = importar(edital_vazio, elaborador, conteudo("e76"), chave="mesma-chave-0001")
    assert a.pk == b.pk and a.revision == b.revision
    assert RegistroAuditoria.objects.filter(aggregate_id=a.pk, operation=OPERACAO).count() == 1


def test_mesma_chave_com_outro_arquivo_e_conflito(edital_vazio, elaborador):
    importar(edital_vazio, elaborador, conteudo("e76"), chave="chave-do-conflito")
    with pytest.raises(DomainError) as erro:
        importar(edital_vazio, elaborador, conteudo("e77"), chave="chave-do-conflito")
    assert erro.value.code == "idempotency_conflict"


def test_rascunho_cheio_e_recusado(edital_vazio, elaborador):
    importar(edital_vazio, elaborador, conteudo("e76"))
    cheio = Edital.objects.get(pk=edital_vazio.pk)
    with pytest.raises(DomainError) as erro:
        importar(cheio, elaborador, conteudo("e76"))
    assert erro.value.code == "draft_not_empty"


def test_revisao_obsoleta(edital_vazio, elaborador):
    edital_vazio.revision += 5
    with pytest.raises(DomainError) as erro:
        importar(edital_vazio, elaborador, conteudo("e76"))
    assert erro.value.code == "stale_revision"


def test_sem_permissao_de_elaborar(edital_vazio):
    sem = ator_institucional("sem.permissao", "edital:submeter", "edital:homologar")
    with pytest.raises(DomainError) as erro:
        importar(edital_vazio, sem, conteudo("e76"))
    assert erro.value.status == 403


def test_edital_de_outra_unidade_e_indistinguivel_de_inexistente(edital_vazio):
    alheio = ator_institucional("de.outra", "edital:elaborar", escopo="outra-unidade")
    with pytest.raises(DomainError) as erro:
        importar(edital_vazio, alheio, conteudo("e76"))
    assert erro.value.code == "not_found"


def test_fora_da_elaboracao(edital_vazio, elaborador):
    Edital.objects.filter(pk=edital_vazio.pk).update(status=Edital.Status.EM_REVISAO)
    with pytest.raises(DomainError) as erro:
        importar(edital_vazio, elaborador, conteudo("e76"))
    assert erro.value.code == "invalid_state"


def test_processo_encerrado_nao_aceita(edital_vazio, elaborador):
    from processo_seletivo.processos.models import ProcessoSeletivo

    ProcessoSeletivo.objects.filter(pk=edital_vazio.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    with pytest.raises(DomainError):
        importar(edital_vazio, elaborador, conteudo("e76"))


def test_falha_depois_da_gravacao_desfaz_tudo(edital_vazio, elaborador, monkeypatch):
    from processo_seletivo.editais.application import importacao

    def falhar(**_):
        raise RuntimeError("falha injetada depois do replace_draft")

    monkeypatch.setattr(importacao, "record_event", falhar)
    with pytest.raises(RuntimeError):
        importar(edital_vazio, elaborador, conteudo("e28"))
    edital = Edital.objects.get(pk=edital_vazio.pk)
    assert _contar(edital) == (0,) * 9 and edital.revision == edital_vazio.revision


def test_a_importacao_nao_avisa_ninguem(edital_vazio, elaborador, mailoutbox):
    from processo_seletivo.avisos.models import Aviso

    antes = Aviso.objects.count()
    importar(edital_vazio, elaborador, conteudo("e28"))
    assert Aviso.objects.count() == antes and not mailoutbox


def test_o_mesmo_arquivo_em_dois_editais_ganha_identidades_proprias(criador, elaborador):
    a, _ = importar(novo_edital(criador), elaborador, conteudo("e76"))
    b, _ = importar(novo_edital(criador), elaborador, conteudo("e76"))
    ids_a = set(PerfilVaga.objects.filter(edital=a).values_list("pk", flat=True))
    ids_b = set(PerfilVaga.objects.filter(edital=b).values_list("pk", flat=True))
    assert ids_a and not ids_a & ids_b


def test_importar_configuracao_exige_o_conteudo_conferido(edital_vazio, elaborador):
    # A camada de leitura roda dentro do comando, e não só na tela (FR-8539).
    with pytest.raises(Recusa) as erro:
        importar_configuracao(
            actor=elaborador,
            edital_id=edital_vazio.pk,
            expected_revision=edital_vazio.revision,
            conteudo=b"{}",
            decisoes={},
            nome_do_arquivo="x.json",
            idempotency_key="k-0000000000000001",
        )
    assert erro.value.camada == "leitura"


def test_decisoes_completas_cobrem_toda_pedida_obrigatoria():
    from processo_seletivo.editais.importacao.traducao import traduzir

    for nome in EDITAIS_DA_PROVA:
        doc = documento(nome)
        assert not traduzir(doc, decisoes_completas(doc)).pendentes

"""As decisões da conferência chegam ao rascunho e à trilha como decisões (183, D-006, D-007;
FR-8528 a FR-8533; SC-2964).

A hora decidida é norma do Edital a partir daí: o caso lê a hora no Evento gravado, no conteúdo que
o PDF compõe e no documento da prévia — e lê, na trilha, que foi decisão de alguém.
"""

from datetime import datetime

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application.importacao import OPERACAO
from processo_seletivo.editais.importacao.traducao import ZONA
from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.perfis import PerfilVaga, RegraNormativa
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from tests.importacao.conftest import conteudo, decisoes_completas, documento, importar
from tests.unit.editais.importacao.base import AUSENTE, arquivo_minimo, em_bytes, modalidade

pytestmark = pytest.mark.django_db


def test_a_hora_decidida_e_a_gravada_e_fica_na_trilha_como_decisao(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    editado, _ = importar(edital_vazio, elaborador, em_bytes(doc), {"hora:ev-insc:inicio": "07:45"})
    evento = EventoCronograma.objects.get(cronograma__edital=editado)
    assert evento.start_at.astimezone(ZONA) == datetime(2027, 3, 1, 7, 45, tzinfo=ZONA)
    snapshot = edital_snapshot(editado)
    # O conteúdo canônico guarda o instante em UTC; o que importa é o mesmo instante.
    publicado = datetime.fromisoformat(snapshot["schedule"][0]["startAt"]).astimezone(ZONA)
    assert (publicado.hour, publicado.minute) == (7, 45)
    detalhe = RegistroAuditoria.objects.get(aggregate_id=editado.pk, operation=OPERACAO).detalhe
    assert detalhe["decisoes"] == [
        {
            "tipo": "hora",
            "ref": "ev-insc",
            "rotulo": "Período de inscrições",
            "campo": "hora_inicio",
            "valor": "07:45",
            "origem": doc["cronograma"][0]["origem"],
        }
    ]


def test_a_hora_decidida_sai_no_documento_da_previa(edital_vazio, elaborador):
    from processo_seletivo.publicacoes.infrastructure.humano import instante

    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    editado, _ = importar(edital_vazio, elaborador, em_bytes(doc), {"hora:ev-insc:inicio": "14:00"})
    evento = EventoCronograma.objects.get(cronograma__edital=editado)
    assert instante(evento.start_at.astimezone(ZONA)) == "01/03/2027, às 14h"


def test_evento_que_a_pessoa_decide_nao_importar_fica_de_fora_e_listado(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["cronograma"][0]["inicio"]["hora"] = AUSENTE
    editado, preparo = importar(edital_vazio, elaborador, em_bytes(doc), {"omitir:ev-insc": "sim"})
    assert not EventoCronograma.objects.filter(cronograma__edital=editado).exists()
    detalhe = RegistroAuditoria.objects.get(aggregate_id=editado.pk, operation=OPERACAO).detalhe
    assert detalhe["nao_importados"][0]["motivo"] == "evento_nao_importado_por_decisao"


def test_cadastro_de_reserva_decidido(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["perfis"][0]["cadastro_de_reserva"] = AUSENTE
    editado, _ = importar(edital_vazio, elaborador, em_bytes(doc), {"reserva:polo-a": "ilimitado"})
    assert PerfilVaga.objects.get(edital=editado).reserve_type == "UNLIMITED"


def test_data_do_fundamento_em_branco_deixa_a_regra_de_fora(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-pcd", "PcD", data=None)]
    editado, _ = importar(edital_vazio, elaborador, em_bytes(doc), {})
    assert not RegraNormativa.objects.filter(modalidade__perfil__edital=editado).exists()


def test_data_do_fundamento_informada_entra(edital_vazio, elaborador):
    doc = arquivo_minimo()
    doc["perfis"][0]["modalidades"] = [modalidade("a-pcd", "PcD", data=None)]
    editado, _ = importar(
        edital_vazio, elaborador, em_bytes(doc), {"fundamento:a-pcd": "2017-03-27"}
    )
    regra = RegraNormativa.objects.get(modalidade__perfil__edital=editado)
    assert regra.version == "2017-03-27"


def test_nenhum_ausente_chega_ao_rascunho_sem_decisao_registrada(edital_vazio, elaborador):
    """SC-2964 sobre um edital real: cada valor decidido está na trilha, e só eles."""
    doc = documento("e28")
    decisoes = decisoes_completas(doc)
    editado, _ = importar(edital_vazio, elaborador, conteudo("e28"), decisoes)
    detalhe = RegistroAuditoria.objects.get(aggregate_id=editado.pk, operation=OPERACAO).detalhe
    registradas = {(d["tipo"], d["ref"], d["campo"]) for d in detalhe["decisoes"]}
    esperadas = set()
    for chave in decisoes:
        partes = chave.split(":")
        campo = partes[0] if len(partes) == 2 else f"{partes[0]}_{partes[2]}"
        tipo = "hora" if partes[0] == "hora" else partes[0]
        esperadas.add((tipo, partes[1], campo))
    assert registradas == esperadas

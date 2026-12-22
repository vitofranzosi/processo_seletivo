"""A renúncia contra os atos que correm ao mesmo tempo que ela (208, FR-11227, FR-11234).

Transacionais, porque a garantia é a trava: dentro da transação do teste, os dois atos correriam na
mesma conexão, e nenhum esperaria o outro. Cada caso vale para **qualquer** ordem de chegada.
"""

import pytest
from django.db import connection

from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import (
    ApresentacaoDeDocumento,
    Convocacao,
    DesfechoDaConvocacao,
    RenunciaAVaga,
    RenunciaSemEfeito,
)
from processo_seletivo.formalizacao.application import exportar
from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida
from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
from processo_seletivo.seguranca.domain import Actor
from tests.fixtures.bolsista import RECORTES
from tests.fixtures.documentos_da_convocacao import (
    apresentar,
    comunicar,
    convocar_primeira,
    documentos_do_aluno,
    montar,
)
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.formalizacao import (
    definir_documentos,
    designar_direto,
    montar_cenario_da_formalizacao,
)
from tests.fixtures.renuncia import (
    assinatura_de,
    codigo_da_renuncia,
    identidade_de,
    registrar_a_renuncia,
    renuncia_de,
    renunciar,
    tornar_sem_efeito,
)
from tests.fixtures.sorteio import LISTA_PPI
from tests.integration.convocacao.test_alcance_da_desistencia import _ao_mesmo_tempo

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.skipif(
        connection.vendor != "postgresql", reason="as travas de linha são do PostgreSQL"
    ),
]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.publicar(*montado.chamar_nas_duas())
    return montado


def pronta(inscricao, *, chave="208-corrida"):
    """A confirmação com código e assinatura já em mãos: só o comando corre na disputa."""
    codigo, assinatura = codigo_da_renuncia(inscricao), assinatura_de(inscricao)
    identidade = identidade_de(inscricao)
    return lambda: renunciar(
        inscricao, codigo=codigo, assinatura=assinatura, identidade=identidade, chave=chave
    )


def test_duas_abas_confirmam_uma_renuncia_so(cenario):
    codigo, assinatura = codigo_da_renuncia(cenario.pessoa), assinatura_de(cenario.pessoa)

    resultados = _ao_mesmo_tempo(
        *(
            lambda aba=aba: renunciar(
                cenario.pessoa, codigo=codigo, assinatura=assinatura, chave=f"aba-{aba}"
            )
            for aba in range(2)
        )
    )

    assert resultados == ["ok", "ok"]
    assert RenunciaAVaga.objects.count() == 1


def test_renunciar_e_a_comissao_registrar_o_aceite(cenario):
    """Quem chega primeiro vale; nunca a renúncia à espera com um aceite que ela não viu."""
    aberta = Convocacao.objects.get(inscricao_id=cenario.pessoa, lista_id=LISTA_PPI)

    renuncia, aceite = _ao_mesmo_tempo(
        pronta(cenario.pessoa),
        lambda: cenario.desfechar(aberta.id, nomes.ACEITE, chave="208-aceite"),
    )

    assert sorted([renuncia == "ok", aceite == "ok"]) == [False, True]
    if renuncia == "ok":
        assert aceite == nomes.RENUNCIA_AGUARDANDO_REGISTRO
    else:
        assert renuncia in {nomes.RENUNCIA_NAO_ADMITIDA, nomes.RENUNCIA_SITUACAO_MUDOU}


def test_renunciar_e_convocar_outra_pessoa_nao_se_atrapalham(cenario):
    """A renúncia não libera vaga: a chamada simultânea de outra pessoa não a toma."""
    antes = cenario.retrato()
    outra = next(i for i in cenario.fila(LISTA_PPI) if i != cenario.pessoa)

    renuncia, _chamada = _ao_mesmo_tempo(
        pronta(cenario.pessoa),
        lambda: cenario.chamar(LISTA_PPI, outra, chave="208-outra", justifica_precedencia=True),
    )

    assert renuncia == "ok"
    assert cenario.retrato() == antes


def test_renunciar_e_ser_convocada_por_outra_lista(
    gestor, api_client, manager_headers, process_payload
):
    """A chamada nova chega antes, e a pessoa relê; ou chega depois, e é recusada."""
    cenario = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    cenario.vagar_a_ampla()
    cenario.publicar(cenario.chamar(LISTA_PPI, cenario.pessoa, chave="208-ppi"))

    renuncia, chamada = _ao_mesmo_tempo(
        pronta(cenario.pessoa),
        lambda: cenario.chamar(None, cenario.pessoa, chave="208-ampla", justifica_precedencia=True),
    )

    if renuncia == "ok":
        # A chamada que coube antes também é da renúncia: o registro a encerra com as outras.
        assert chamada in {"ok", nomes.RENUNCIA_AGUARDANDO_REGISTRO}
        registrar_a_renuncia(gestor, nucleo.valida(cenario.pessoa))
        em_aberto = Convocacao.objects.filter(inscricao_id=cenario.pessoa, desfechos__isnull=True)
        assert not em_aberto.exists()
    else:
        assert (renuncia, chamada) == (nomes.RENUNCIA_SITUACAO_MUDOU, "ok")


def test_registrar_e_tornar_sem_efeito_so_um_vale(cenario, gestor):
    renuncia = renuncia_de(cenario.pessoa)

    registro, decisao = _ao_mesmo_tempo(
        lambda: registrar_a_renuncia(gestor, renuncia),
        lambda: tornar_sem_efeito(gestor, renuncia),
    )

    assert {registro, decisao} in (
        {"ok", nomes.RENUNCIA_JA_REGISTRADA},
        {"ok", nomes.RENUNCIA_SEM_EFEITO},
    )
    registrada = DesfechoDaConvocacao.objects.filter(renuncia=renuncia).exists()
    assert registrada != RenunciaSemEfeito.objects.filter(renuncia=renuncia).exists()


def test_duas_pessoas_da_comissao_registram_uma_vez(cenario, gestor):
    renuncia = renuncia_de(cenario.pessoa)

    resultados = _ao_mesmo_tempo(
        lambda: registrar_a_renuncia(gestor, renuncia, chave="mesa-1"),
        lambda: registrar_a_renuncia(gestor, renuncia, chave="mesa-2"),
    )

    assert sorted(resultados) == sorted(["ok", nomes.RENUNCIA_JA_REGISTRADA])
    assert DesfechoDaConvocacao.objects.filter(renuncia=renuncia).count() == 2
    assert all(cenario.pessoa not in cenario.ocupando(lista) for lista in RECORTES)


def test_renunciar_e_enviar_documento(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """O arquivo que chegou antes fica guardado; depois da renúncia, nenhum outro entra."""
    montado = montar(
        gestor, api_client, manager_headers, process_payload, documentos=documentos_do_aluno()
    )
    pessoa, convocacao = convocar_primeira(montado, gestor)
    comunicar(montado[0], gestor, convocacao)
    pedido = next(d for d in documentos_do_aluno() if d["moment"] == "AT_CALL")

    renuncia, envio = _ao_mesmo_tempo(
        pronta(pessoa.pk),
        lambda: apresentar(pessoa, convocacao, pedido["id"]),
    )

    assert renuncia == "ok"
    assert envio in {"ok", nomes.RENUNCIA_CONFIRMADA}
    assert nucleo.valida(pessoa.pk) is not None
    guardados = ApresentacaoDeDocumento.objects.count()
    assert guardados == (1 if envio == "ok" else 0)
    from processo_seletivo.shared.api.problems import DomainError

    with pytest.raises(DomainError) as recusa:
        apresentar(pessoa, convocacao, pedido["id"])
    assert recusa.value.code == nomes.RENUNCIA_CONFIRMADA
    assert ApresentacaoDeDocumento.objects.count() == guardados


def test_renunciar_e_gerar_o_pacote_nunca_valem_os_dois(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-11236: ou os dados não saem, ou o pacote sai e o portal recusa a renúncia."""
    cenario = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=1
    )
    definir_documentos(cenario.edital, gestor)
    designar_direto(cenario.edital, "rui")
    rui = Actor("rui", "cefor", frozenset({nomes_da_formalizacao.CAPACIDADE}))
    [(inscricao, _)] = cenario.aptas

    renuncia, pacote = _ao_mesmo_tempo(
        pronta(inscricao),
        lambda: exportar.exportar_pessoa(
            rui, edital_id=cenario.edital.id, inscricao_id=inscricao.id
        ).arquivo.close(),
    )

    assert sorted([renuncia == "ok", pacote == "ok"]) == [False, True]
    assert RenunciaAVaga.objects.count() == (1 if renuncia == "ok" else 0)
    assert (ultima_saida(edital=cenario.edital, inscricao_id=inscricao.id) is None) == (
        renuncia == "ok"
    )

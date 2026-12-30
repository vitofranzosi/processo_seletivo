"""O que o Apoio diz de quem foi convocada é o que o portal diz a ela (236, FR-13824)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import pessoa, possibilidades, resposta
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures.candidato import identificar
from tests.fixtures.renuncia import (
    identidade_de,
    registrar_a_renuncia,
    renuncia_de,
    tornar_sem_efeito,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def convocada(raiz_de_arquivos, gestor, api_client, manager_headers, process_payload):
    """A primeira da fila, convocada com um documento a enviar pelo portal."""
    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_bolsista(),
    )
    edital = cenario[0]
    inscricao, chamada = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    cenarios.comunicar(edital, gestor, chamada)
    return inscricao, chamada


def _ler(inscricao, agora=None):
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    (situacao,) = possibilidades.ler([registro], agora=agora)
    frase = next(item for item in situacao.itens if item.ato == "convocacao")
    return situacao, frase, resposta.da_inscricao(situacao)


def _portal(client, inscricao):
    identificar(client, identidade_de(inscricao.pk))
    return client.get(reverse("portal:convocacao", args=[inscricao.pk])).content.decode()


def test_com_documento_a_enviar_diz_o_proximo_passo_do_portal(client, convocada):
    inscricao, _ = convocada
    situacao, item, texto = _ler(inscricao)
    assert item.pode
    assert "Próximo passo: enviar 1 documento." in item.frase
    assert "O próximo passo é enviar 1 documento." in texto
    assert item.prazo in [p.prazo for p in situacao.prazos]
    assert "Enviar 1 documento" in _portal(client, inscricao)


def test_quem_ja_entregou_tudo_aguarda_a_comissao(client, convocada):
    """Antes, o resumo e a resposta mandavam atender até o prazo quem nada mais tinha a fazer."""
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    situacao, item, texto = _ler(inscricao)
    assert not item.pode
    assert "nada depende dela agora" in item.frase
    assert "convocacao" not in [prazo.ato for prazo in situacao.prazos]
    assert "Aguarde a análise da comissão" in texto
    assert "o prazo para atender" not in texto
    assert "Aguardar a análise da comissão" in _portal(client, inscricao)


def test_o_documento_devolvido_e_dito_no_resumo_e_na_resposta(client, gestor, convocada):
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.conferir(
        gestor,
        chamada,
        cenarios.FICHA,
        "PENDENTE",
        chave="devolver-236",
        motivo="Falta a assinatura na segunda página.",
    )
    situacao, item, texto = _ler(inscricao)
    devolvido = (
        "Ficha de Cadastramento e Termo de Compromisso do Bolsista "
        "(Falta a assinatura na segunda página)."
    )
    assert item.pode
    assert f"A comissão devolveu: {devolvido}" in item.frase
    assert f"A comissão pediu correção: {devolvido}" in texto
    assert "Corrigir 1 documento" in _portal(client, inscricao)
    # Uma vez só: a linha dos documentos repetia o nome e o motivo logo abaixo.
    assert sum("Falta a assinatura" in lido.frase for lido in situacao.itens) == 1
    # Vencido o prazo, a convocação não diz os devolvidos, e a dos documentos os diz.
    vencida, item, _ = _ler(inscricao, agora=chamada_vencida(chamada))
    assert "Falta a assinatura" not in item.frase
    assert sum("Falta a assinatura" in lido.frase for lido in vencida.itens) == 1


def chamada_vencida(chamada):
    return Convocacao.objects.get(pk=chamada.pk).vencimento + timedelta(days=1)


@pytest.mark.parametrize("entregou", [True, False])
def test_depois_do_prazo_so_quem_entregou_tudo_aguarda(convocada, entregou):
    inscricao, chamada = convocada
    if entregou:
        cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    vencimento = Convocacao.objects.get(pk=chamada.pk).vencimento
    situacao, item, texto = _ler(inscricao, agora=vencimento + timedelta(days=1))
    assert not item.pode
    assert ("nada depende dela agora" in item.frase) is entregou
    assert ("o prazo terminou em" in item.frase) is not entregou
    assert ("Aguarde a análise" in texto) is entregou
    # Vencido o prazo, "falta enviar" mandaria fazer o que o portal já não aceita.
    documentos = next(i.frase for i in situacao.itens if i.ato == "documentos")
    assert "falta enviar" not in documentos
    assert ("não enviado até o prazo" in documentos) is not entregou
    assert ("quem registra o resultado é a comissão" in texto) is not entregou


def test_com_o_processo_encerrado_ninguem_e_mandado_atender(convocada):
    inscricao, _ = convocada
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    registro.edital.processo.status = "ENCERRADO"
    (situacao,) = possibilidades.ler([registro])
    item = next(i for i in situacao.itens if i.ato == "convocacao")
    assert not item.pode and "não há mais o que atender" in item.frase
    texto = resposta.da_inscricao(situacao)
    assert "Há uma convocação" not in texto and "ficou sem resultado registrado" in texto


def _resumo(inscricoes):
    registros = Inscricao.objects.select_related("edital__processo").filter(pk__in=inscricoes)
    return pessoa.frases_da_situacao(possibilidades.ler(list(registros)))


def _aceitar(gestor, inscricao, chamada):
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.conferir(gestor, chamada, cenarios.FICHA, "CONFORME", chave="conforme-236")
    cenarios.desfechar(inscricao.edital, gestor, chamada, "ACEITE", "aceite-236")


def test_quem_renunciou_depois_do_aceite_nao_aparece_com_a_vaga(client, gestor, convocada):
    """A renúncia sucede o aceite, e o portal a diz primeiro. Aqui a linha dizia só "aceite"."""
    inscricao, chamada = convocada
    _aceitar(gestor, inscricao, chamada)
    renuncia = renuncia_de(inscricao)
    _, item, texto = _ler(inscricao)
    assert not item.pode
    assert "já renunciou à vaga pelo portal. Falta a comissão registrar" in item.frase
    assert "aceite" not in item.frase
    assert item.frase in _resumo([inscricao.pk])
    assert "Consta a sua renúncia à vaga" in texto and "confirmada" not in texto
    assert "Renúncia à vaga confirmada" in _acompanhamento(client, inscricao)
    # Com o Processo terminado, ninguém mais registra: prometer o registro seria falso.
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    registro.edital.processo.status = "ENCERRADO"
    (situacao,) = possibilidades.ler([registro])
    frase = next(i.frase for i in situacao.itens if i.ato == "convocacao")
    assert "terminou sem o registro" in frase and "Falta" not in frase

    registrar_a_renuncia(gestor, renuncia)
    _, item, _ = _ler(inscricao)
    assert "A comissão já registrou" in item.frase and "Falta" not in item.frase


def test_a_renuncia_tornada_sem_efeito_devolve_o_aceite(gestor, convocada):
    inscricao, chamada = convocada
    _aceitar(gestor, inscricao, chamada)
    tornar_sem_efeito(gestor, renuncia_de(inscricao))
    _, item, _ = _ler(inscricao)
    assert "já tem resultado registrado: aceite" in item.frase


def _acompanhamento(client, inscricao):
    identificar(client, identidade_de(inscricao.pk))
    return client.get(reverse("portal:acompanhamento", args=[inscricao.pk])).content.decode()


@pytest.mark.parametrize("entregou", [True, False])
def test_com_resultado_registrado_nada_mais_espera_a_conferencia(gestor, convocada, entregou):
    """O indeferido lia "à espera de conferência", como se a convocação continuasse aberta."""
    inscricao, chamada = convocada
    if entregou:
        cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.desfechar(inscricao.edital, gestor, chamada, "INDEFERIMENTO", "indeferir-236")
    situacao, item, texto = _ler(inscricao)
    dos_documentos = next(i for i in situacao.itens if i.ato == "documentos")
    assert "à espera" not in dos_documentos.frase and "falta enviar" not in dos_documentos.frase
    assert ("enviado, sem conferência" in dos_documentos.frase) is entregou
    assert ("não enviado:" in dos_documentos.frase) is not entregou
    assert not dos_documentos.pode
    assert item.frase in _resumo([inscricao.pk])
    assert "Indeferido na convocação" in texto


def test_o_recurso_aberto_diz_que_nao_e_do_resultado_da_convocacao(gestor, convocada, monkeypatch):
    """ "Pode recorrer até" ao lado de um indeferimento parecia recurso contra ele."""
    inscricao, chamada = convocada
    fecha = timezone.now() + timedelta(days=2)
    monkeypatch.setattr(
        possibilidades,
        "objetos_recorriveis",
        lambda _: [{"fecha_em": fecha, "rotulo": "Classificação final"}],
    )
    recurso = lambda s: next(i.frase for i in s.itens if i.ato == "recorrer")  # noqa: E731
    antes, _, _ = _ler(inscricao)
    assert "resultado da convocação" not in recurso(antes)
    cenarios.desfechar(inscricao.edital, gestor, chamada, "INDEFERIMENTO", "indeferir-236")
    situacao, _, texto = _ler(inscricao)
    assert "Não é recurso contra o resultado da convocação." in recurso(situacao)
    assert (
        "Cabe recurso, pela página da inscrição, até" in texto and "Classificação final." in texto
    )
    assert "Ele não é contra o resultado da convocação." in texto


@pytest.mark.parametrize("especie", ["INDEFERIMENTO", "NAO_ATENDIMENTO", "RECLASSIFICACAO"])
def test_com_resultado_o_requerimento_nao_nega_a_convocacao(
    gestor, convocada, monkeypatch, especie
):
    """ "Só abre quando ela for convocada", dito de quem já foi e teve o resultado registrado."""
    from types import SimpleNamespace

    inscricao, _ = convocada
    # O portal também apura o requerimento, e aqui só a frase do Apoio se mede.
    monkeypatch.setattr(possibilidades, "_passo_da_convocacao", lambda *_a: None)
    monkeypatch.setattr(
        possibilidades.preencher,
        "apurar",
        lambda *_a: SimpleNamespace(
            estado_de_leitura=possibilidades.do_requerimento.AINDA_INDISPONIVEL,
            fechado_pelo_processo=False,
            inscricao_encerrada=False,
            prazo_decorrido=False,
        ),
    )
    requerimento = lambda s: next(i.frase for i in s.itens if i.ato == "requerimento")  # noqa: E731
    assert "só abre quando" in requerimento(_ler(inscricao)[0])
    desfecho = SimpleNamespace(especie=especie, get_especie_display=lambda: especie.title())
    monkeypatch.setattr(possibilidades.convocacoes, "desfecho_de", lambda _: desfecho)
    frase = requerimento(_ler(inscricao)[0])
    assert "só abre quando" not in frase and "já tem resultado" in frase

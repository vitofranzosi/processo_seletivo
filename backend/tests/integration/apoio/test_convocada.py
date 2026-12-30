"""O que o Apoio diz de quem foi convocada é o que o portal diz a ela (236, FR-13824)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import possibilidades, resposta
from processo_seletivo.apoio.domain import natureza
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


@pytest.fixture
def ler(cartao_de):
    """`(o que ela pode, a linha da convocação, o cartão, a resposta por e-mail)`."""

    def _ler(inscricao, agora=None, *, processo=None):
        registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
        if processo:
            registro.edital.processo.status = processo
        (situacao,) = possibilidades.ler([registro], agora=agora)
        item = next(item for item in situacao.itens if item.ato == "convocacao")
        cartao = cartao_de(situacao, agora)
        assert not cartao.falhou
        return situacao, item, cartao, resposta.da_inscricao(cartao)

    return _ler


def _documentos(cartao):
    return {documento.nome: documento.estado for documento in cartao.documentos}


NOME = "Ficha de Cadastramento e Termo de Compromisso do Bolsista"


def _portal(client, inscricao):
    identificar(client, identidade_de(inscricao.pk))
    return client.get(reverse("portal:convocacao", args=[inscricao.pk])).content.decode()


def test_com_documento_a_enviar_diz_o_proximo_passo_do_portal(client, ler, convocada):
    inscricao, chamada = convocada
    situacao, item, cartao, texto = ler(inscricao)
    assert item.pode
    assert item.prazo in [p.prazo for p in situacao.prazos]
    assert cartao.natureza is natureza.ACAO and cartao.prazo == item.prazo
    assert _documentos(cartao) == {NOME: "Falta enviar"}
    assert "Não diga que está garantida" in cartao.atencao
    # O bloco é o do portal, e a resposta por e-mail sai dele.
    assert "Enviar 1 documento" in cartao.bloco and "O que fazer: Enviar 1 documento." in texto
    assert f"- {NOME}: falta enviar." in texto
    assert "Enviar 1 documento" in _portal(client, inscricao)


def test_quem_ja_entregou_tudo_aguarda_a_comissao(client, ler, convocada):
    """Antes, o resumo e a resposta mandavam atender até o prazo quem nada mais tinha a fazer."""
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    situacao, item, cartao, texto = ler(inscricao)
    assert not item.pode
    assert "convocacao" not in [prazo.ato for prazo in situacao.prazos]
    assert cartao.natureza is natureza.ANALISE and cartao.prazo is None
    assert _documentos(cartao) == {NOME: "Enviado, em conferência"}
    assert "Aguardar a análise da comissão" in texto and "falta enviar" not in texto
    assert "Aguardar a análise da comissão" in _portal(client, inscricao)


def test_o_documento_devolvido_traz_o_motivo_no_cartao_e_na_resposta(
    client, ler, gestor, convocada
):
    inscricao, chamada = convocada
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    motivo = "Falta a assinatura na segunda página."
    cenarios.conferir(
        gestor, chamada, cenarios.FICHA, "PENDENTE", chave="devolver-236", motivo=motivo
    )
    _, item, cartao, texto = ler(inscricao)
    assert item.pode and cartao.natureza is natureza.ACAO
    (documento,) = cartao.documentos
    assert (documento.estado, documento.motivo) == ("Corrigir e enviar de novo", motivo)
    assert f"- {NOME}: corrigir e enviar de novo. Motivo: {motivo}" in texto
    assert "Corrigir 1 documento" in _portal(client, inscricao)
    # Vencido o prazo, o motivo continua dito, e ninguém é mandado corrigir.
    _, _, cartao, _ = ler(inscricao, agora=chamada_vencida(chamada))
    (documento,) = cartao.documentos
    assert (documento.estado, documento.motivo) == ("Devolvido pela comissão", motivo)


def chamada_vencida(chamada):
    return Convocacao.objects.get(pk=chamada.pk).vencimento + timedelta(days=1)


@pytest.mark.parametrize("entregou", [True, False])
def test_depois_do_prazo_ninguem_e_mandado_enviar(ler, convocada, entregou):
    inscricao, chamada = convocada
    if entregou:
        cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    situacao, item, cartao, texto = ler(inscricao, agora=chamada_vencida(chamada))
    assert not item.pode
    assert ("o prazo terminou em" in item.frase) is not entregou
    assert cartao.natureza is natureza.ANALISE
    assert _documentos(cartao) == {
        NOME: "Enviado, em conferência" if entregou else "Não enviado até o prazo"
    }
    documentos = next(i.frase for i in situacao.itens if i.ato == "documentos")
    assert "falta enviar" not in documentos and "falta enviar" not in texto


def test_com_o_processo_encerrado_ninguem_e_mandado_atender(ler, convocada):
    inscricao, _ = convocada
    _, item, cartao, texto = ler(inscricao, processo="ENCERRADO")
    assert not item.pode and "não há mais o que atender" in item.frase
    assert _documentos(cartao) == {NOME: "Não enviado"}
    assert cartao.natureza is natureza.ENCERRADA
    assert "Enviar 1 documento" not in texto and "falta enviar" not in texto


def _aceitar(gestor, inscricao, chamada):
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.conferir(gestor, chamada, cenarios.FICHA, "CONFORME", chave="conforme-236")
    cenarios.desfechar(inscricao.edital, gestor, chamada, "ACEITE", "aceite-236")


def test_quem_renunciou_depois_do_aceite_nao_aparece_com_a_vaga(client, ler, gestor, convocada):
    """A renúncia sucede o aceite, e o portal a diz primeiro. Aqui a linha dizia só "aceite"."""
    inscricao, chamada = convocada
    _aceitar(gestor, inscricao, chamada)
    _, _, cartao, texto = ler(inscricao)
    assert cartao.natureza is natureza.SEM_PENDENCIA and "Vaga confirmada" in texto
    renuncia = renuncia_de(inscricao)
    _, item, cartao, texto = ler(inscricao)
    assert not item.pode
    assert "já renunciou à vaga pelo portal. Falta a comissão registrar" in item.frase
    assert cartao.natureza is natureza.ENCERRADA and cartao.documentos == ()
    assert "encaminhe à comissão no mesmo dia" in cartao.atencao
    assert "Renúncia à vaga confirmada" in cartao.bloco and "Renúncia à vaga confirmada" in texto
    assert "Vaga confirmada" not in texto
    assert "Renúncia à vaga confirmada" in _acompanhamento(client, inscricao)
    # Com o Processo terminado, ninguém mais registra: prometer o registro seria falso.
    _, item, _, texto = ler(inscricao, processo="ENCERRADO")
    assert "terminou sem o registro" in item.frase and "Falta" not in item.frase
    assert "Falta o registro" not in texto

    registrar_a_renuncia(gestor, renuncia)
    _, item, _, _ = ler(inscricao)
    assert "A comissão já registrou" in item.frase and "Falta" not in item.frase


def test_a_renuncia_tornada_sem_efeito_devolve_o_aceite(ler, gestor, convocada):
    inscricao, chamada = convocada
    _aceitar(gestor, inscricao, chamada)
    tornar_sem_efeito(gestor, renuncia_de(inscricao))
    _, item, cartao, _ = ler(inscricao)
    assert "já tem resultado registrado: aceite" in item.frase
    assert cartao.natureza is natureza.SEM_PENDENCIA


def _acompanhamento(client, inscricao):
    identificar(client, identidade_de(inscricao.pk))
    return client.get(reverse("portal:acompanhamento", args=[inscricao.pk])).content.decode()


@pytest.mark.parametrize("entregou", [True, False])
def test_com_resultado_registrado_nada_mais_espera_a_conferencia(ler, gestor, convocada, entregou):
    """O indeferido lia "à espera de conferência", como se a convocação continuasse aberta."""
    inscricao, chamada = convocada
    if entregou:
        cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.desfechar(inscricao.edital, gestor, chamada, "INDEFERIMENTO", "indeferir-236")
    situacao, _, cartao, texto = ler(inscricao)
    dos_documentos = next(i for i in situacao.itens if i.ato == "documentos")
    assert "à espera" not in dos_documentos.frase and not dos_documentos.pode
    assert _documentos(cartao) == {
        NOME: "Enviado, sem conferência registrada" if entregou else "Não enviado"
    }
    assert cartao.natureza is natureza.ENCERRADA
    assert "Indeferido na convocação" in cartao.bloco and "Indeferido na convocação" in texto
    assert "Só o Edital diz se cabe contestar" in cartao.atencao


def test_o_recurso_aberto_diz_que_nao_e_do_resultado_da_convocacao(
    ler, gestor, convocada, monkeypatch
):
    """ "Pode recorrer até" ao lado de um indeferimento parecia recurso contra ele."""
    from processo_seletivo.portal import views as portal

    inscricao, chamada = convocada
    aberto = [
        {
            "tipo": "resultado",
            "id": "1",
            "fecha_em": timezone.now() + timedelta(days=2),
            "rotulo": "Classificação final",
        }
    ]
    monkeypatch.setattr(possibilidades, "objetos_recorriveis", lambda _: aberto)
    monkeypatch.setattr(portal, "objetos_recorriveis", lambda _: aberto)
    _, _, cartao, texto = ler(inscricao)
    assert cartao.recurso_disponivel
    assert "Recurso aberto" not in dict(cartao.informacoes)
    assert "Se você discordar de Classificação final, pode recorrer até" in texto
    cenarios.desfechar(inscricao.edital, gestor, chamada, "INDEFERIMENTO", "indeferir-236")
    _, _, cartao, _ = ler(inscricao)
    # Encerrada, o recurso fica dentro do cartão, e não no título (FR-14911).
    assert not cartao.recurso_disponivel
    assert "não contra o resultado da convocação" in dict(cartao.informacoes)["Recurso aberto"]


@pytest.mark.parametrize("especie", ["INDEFERIMENTO", "NAO_ATENDIMENTO", "RECLASSIFICACAO"])
def test_com_resultado_o_requerimento_nao_nega_a_convocacao(convocada, monkeypatch, especie):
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
    assert "só abre quando" in requerimento(_possibilidades(inscricao))
    desfecho = SimpleNamespace(especie=especie, get_especie_display=lambda: especie.title())
    monkeypatch.setattr(possibilidades.convocacoes, "desfecho_de", lambda _: desfecho)
    frase = requerimento(_possibilidades(inscricao))
    assert "só abre quando" not in frase and "já tem resultado" in frase


def _possibilidades(inscricao):
    registro = Inscricao.objects.select_related("edital__processo").get(pk=inscricao.pk)
    return possibilidades.ler([registro])[0]


@pytest.mark.parametrize("parado", [True, False])
def test_o_que_nao_se_aplica_e_dito_como_a_comissao_disse(parado):
    """Caía em "pergunte se é o caso", com a comissão já tendo decidido que não era."""
    from types import SimpleNamespace

    from processo_seletivo.apoio.application.cartao import _documento

    lido = SimpleNamespace(estado="NAO_SE_APLICA", nome=NOME, obrigatorio=True, condicional=True)
    dito = _documento(lido, True, concluida=parado, vencida=False)
    assert dito.estado == "Não se aplica, segundo a comissão"


def test_indeferida_nao_se_diz_o_motivo_por_telefone(ler, gestor, convocada):
    inscricao, chamada = convocada
    cenarios.desfechar(inscricao.edital, gestor, chamada, "INDEFERIMENTO", "indeferir-247")
    _, _, cartao, _ = ler(inscricao)
    assert cartao.nao_diga == "o motivo do indeferimento"


def test_o_prazo_que_ja_passou_nao_vira_o_prazo_da_acao(ler, convocada, monkeypatch):
    """A etapa terminada sem resultado punha a data dela no título, no lugar da convocação."""
    from types import SimpleNamespace

    from processo_seletivo.portal import passo_da_etapa, views

    inscricao, _ = convocada
    ontem = timezone.now() - timedelta(days=1)
    lida = views.ler_a_situacao
    for estado in (passo_da_etapa.AGUARDA_COMISSAO, passo_da_etapa.FALTA):
        passo = SimpleNamespace(estado=estado, fim=ontem)
        monkeypatch.setattr(
            views, "ler_a_situacao", lambda *a, _p=passo, **k: lida(*a, **k) | {"passos": [_p]}
        )
        _, item, cartao, _ = ler(inscricao)
        assert cartao.prazo == item.prazo and not cartao.prazo_proximo

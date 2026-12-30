"""A história: o que a pessoa fez, o que a instituição fez, e o que se repete (247)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import linha, pessoa, procura
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.identidade.models import CandidateIdentity
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures.candidato import MARIA

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def convocada(raiz_de_arquivos, gestor, api_client, manager_headers, process_payload):
    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_bolsista(),
    )
    inscricao, chamada = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timedelta(days=5)
    )
    return cenario[0], inscricao, chamada


def _eventos(equipe, inscricao):
    """`[(quem, o quê, detalhe)]`, do mais recente ao mais antigo."""
    from processo_seletivo.inscricoes.models import Inscricao

    ator = equipe("apoio").ator
    conta = CandidateIdentity(subject=inscricao.identity_subject)
    lidas = list(Inscricao.objects.select_related("edital__processo").filter(pk=inscricao.pk))
    lida = linha.da_pessoa(ator, conta, [], lidas)
    return [(e.quem, e.titulo, e.detalhe) for e in lida.eventos]


def test_os_atos_da_instituicao_entram_na_ordem(equipe, gestor, convocada):
    edital, inscricao, chamada = convocada
    cenarios.comunicar(edital, gestor, chamada)
    cenarios.apresentar(inscricao, chamada, cenarios.FICHA)
    cenarios.conferir(
        gestor, chamada, cenarios.FICHA, "PENDENTE", chave="d-247", motivo="Falta a assinatura."
    )
    cenarios.desfechar(edital, gestor, chamada, "INDEFERIMENTO", "i-247")

    eventos = [e for e in _eventos(equipe, inscricao) if e[0] == "Instituição"]
    titulos = [titulo for _, titulo, _ in eventos]

    assert titulos[:3] == [
        "Registrou o resultado da convocação: indeferido na convocação",
        "Devolveu um documento da convocação",
        "Convocou a pessoa",
    ]
    assert eventos[1][2] == "Falta a assinatura."


def test_a_convocacao_que_a_pessoa_ainda_nao_ve_nao_aparece(equipe, convocada, monkeypatch):
    """Convocada por publicação que ninguém publicou, a pessoa não sabe, e quem atende não conta."""
    from processo_seletivo.convocacao.application import selectors

    _, inscricao, _ = convocada
    assert any(titulo == "Convocou a pessoa" for _, titulo, _ in _eventos(equipe, inscricao))
    monkeypatch.setattr(selectors, "visiveis_ao_candidato", lambda _: set())
    assert not any("onvoc" in titulo for _, titulo, _ in _eventos(equipe, inscricao))


def _tentar(ato, motivo, *, natureza="recusa", ha=1, **campos):
    return TentativaNaoConcluida.objects.create(
        ocorrida_em=timezone.now() - timedelta(minutes=ha),
        ato=ato,
        natureza=natureza,
        motivo=motivo,
        pessoa=MARIA.subject,
        **campos,
    )


def test_a_repeticao_vira_uma_linha_e_nao_esconde_a_falha(equipe, maria):
    for ha in range(1, 10):
        _tentar("PEDIR_CODIGO", "espera_de_reenvio", ha=ha)
    _tentar(
        "ENVIAR_INSCRICAO",
        "falha_do_sistema",
        natureza="falha",
        ha=20,
        edital=maria.edital,
        referencia="49RU4PMS",
    )
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    lida = pessoa.ler(equipe("apoio").ator, conta)

    assert not any(evento.de_acesso for evento in lida.linha.eventos)
    (repetida,) = [e for e in lida.linha.acessos if "não foi enviado" in e.titulo]
    assert repetida.vezes == 9 and repetida.desde < repetida.quando
    (falha,) = [o for o in lida.ocorrencias if o.falha]
    assert "Não foi erro dela" in falha.frase and "49RU4PMS" in falha.frase
    assert lida.ocorrencias[0] is falha

    corpo = equipe("apoio").get(reverse("interface:apoio-pessoa", args=[conta.pk])).content.decode()
    assert "(9 vezes, desde" in corpo
    assert corpo.index("O sistema falhou quando a pessoa agiu") < corpo.index("titulo-inscricoes")


def test_as_palavras_de_dentro_nao_aparecem(equipe, maria):
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    corpo = equipe("apoio").get(reverse("interface:apoio-pessoa", args=[conta.pk])).content.decode()
    miolo = corpo[corpo.index("<main") : corpo.index("</main>")]
    for palavra in (
        "na trilha",
        "período guardado",
        "dentificador",
        " bytes",
        "servidor de correio",
    ):
        assert palavra not in miolo


def test_o_email_digitado_com_o_dominio_errado_sugere_o_que_existe(equipe, maria):
    ator = equipe("apoio").ator
    antes, _, dominio = MARIA.email.partition("@")
    errado = f"{antes}@{dominio[:-1]}x"

    achados = procura.procurar(ator, errado)

    assert achados.vazio and achados.parecidos == [MARIA.email.lower()]
    assert procura.procurar(ator, f"{antes}@outra-coisa.org").parecidos == []
    # Quem não alcança a conta não fica sabendo dela.
    de_fora = equipe("apoio", escopo="serra").ator
    assert procura.procurar(de_fora, errado).parecidos == []


def test_o_resultado_publicado_entra_e_a_lista_reservada_sai_trocada(
    equipe, gestor, api_client, manager_headers, process_payload
):
    from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
    from tests.fixtures.edital import cabe_recurso

    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=93,
        codigo="0793",
        janela_recursal=cabe_recurso(),
    )
    primeira, _ = pontuar(cenario, gestor, ["90.0000", "70.0000"], primeiro=931, sufixo="93")
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-247h")
    antes = _eventos(equipe, primeira)
    assert not any(titulo.startswith("Publicou") for _, titulo, _ in antes)

    publicar_o_ato(cenario, chave="publicar-247h")

    (publicado,) = [e for e in _eventos(equipe, primeira) if e[1].startswith("Publicou")]
    assert publicado[0] == "Instituição"
    assert "1º lugar" in publicado[2]


def test_o_endereco_que_nunca_entrou_tambem_e_sugerido(equipe, selecao):
    """Olavo diz "gmail", digitou "gmial", e a procura respondia que nada havia."""
    from tests.integration.apoio.test_procura import pedir_codigo

    pedir_codigo("olavo.pires@gmial.com")
    achados = procura.procurar(equipe("apoio").ator, "olavo.pires@gmail.com")
    assert achados.parecidos == ["olavo.pires@gmial.com"]


def test_o_recurso_dentro_do_prazo_nao_se_diz_encerrado(
    equipe, cartao_de, gestor, api_client, manager_headers, process_payload
):
    """Quem já recorreu não recorre de novo, e a tela dizia que o prazo "terminou em" amanhã."""
    from processo_seletivo.apoio.application import possibilidades
    from processo_seletivo.portal.identidade import IdentidadeDoCandidato
    from processo_seletivo.recursos.application.interpor import (
        interpor,
        objeto_atacado,
        objetos_recorriveis,
    )
    from tests.fixtures.divulgacao import emitir, montar_marco, pontuar, publicar_o_ato
    from tests.fixtures.edital import cabe_recurso

    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=94,
        codigo="0794",
        janela_recursal=cabe_recurso(),
    )
    primeira, _ = pontuar(cenario, gestor, ["90.0000", "70.0000"], primeiro=941, sufixo="94")
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-247r")
    publicar_o_ato(cenario, chave="publicar-247r")
    quem = IdentidadeDoCandidato(
        primeira.identity_subject, primeira.nome, primeira.cpf_normalizado, "q@ex.br"
    )
    for alvo in objetos_recorriveis(primeira):
        objeto = objeto_atacado(primeira, alvo["tipo"], alvo["id"])
        interpor(
            identidade=quem,
            inscricao=primeira,
            **{"publicacao" if alvo["tipo"] == "publicacao" else "resultado": objeto},
            fundamentacao="A nota não corresponde.",
            assinatura_do_objeto=str(alvo["id"]),
            idempotency_key=f"r-{alvo['id']}",
        )
    (situacao,) = possibilidades.ler([primeira])
    informacoes = cartao_de(situacao).informacoes
    rotulos = [rotulo for rotulo, _ in informacoes]
    assert "Recurso apresentado" in rotulos and "Recurso encerrado" not in rotulos
    assert "não tem data prevista" in dict(informacoes)["Recurso apresentado"]


def test_o_cpf_pela_metade_diz_que_falta_numero(equipe, selecao):
    ator = equipe("apoio").ator
    assert procura.procurar(ator, "271.828.182").cpf_incompleto
    assert not procura.procurar(ator, "Tadeu Gusmão").cpf_incompleto


def test_ver_todos_separa_o_que_estava_junto(equipe, maria):
    for ha in (1, 2, 3):
        _tentar("ENVIAR_INSCRICAO", "phone_required", ha=ha)
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    ator = equipe("apoio").ator
    juntas = [e for e in pessoa.ler(ator, conta).linha.eventos if e.vezes > 1]
    todas = pessoa.ler(ator, conta, todos=True).linha.eventos
    assert juntas[0].vezes == 3
    assert sum(e.titulo == "Tentou enviar a inscrição" for e in todas) == 3

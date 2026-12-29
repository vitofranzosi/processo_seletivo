"""O conteúdo da mensagem de convocação: o mínimo necessário, e nada além (019, `FR-290`).

**A mensagem viaja.** Ela é encaminhada, fica em caixa compartilhada, aparece em notificação de
celular na mesa de outra pessoa. O que não ajuda quem lê não tem por que estar nela — e CPF,
telefone, pontuação e posição na ordem não ajudam ninguém a atender a uma convocação.

**E ela não afirma direito à vaga** (`FR-292c`). A convocação chama para cumprir uma etapa; o que
decide a vaga é o que a pessoa fizer dentro do prazo. Uma mensagem que diga o contrário cria
expectativa que o Edital não sustenta, e o desmentido vem depois — quando já não tem conserto.

**Nenhum link que autentica** (P-001 da `010`): a mensagem manda a pessoa à área dela, e a entrada
continua sendo por código digitado. Um link assim viaja no histórico do navegador, no
encaminhamento da mensagem e no cabeçalho de origem.
"""

import re
from datetime import UTC, datetime

import pytest
from django.core import mail
from django.core.mail.backends.base import BaseEmailBackend

from processo_seletivo.convocacao.application.comunicar import enviar_mensagem_de_convocacao
from processo_seletivo.convocacao.domain.mensagem import (
    INICIAL,
    NENHUM,
    SO_DOCUMENTO,
    SO_OPCIONAL,
    EscolhaDaMensagem,
)
from processo_seletivo.convocacao.domain.orientacao import Orientacao

PESSOALMENTE = Orientacao(
    tipo="PRESENCIAL", local="Secretaria", horario="das 9h às 12h", o_que_levar="RG"
)
NADA = Orientacao(tipo="NADA_A_FAZER")

VENCIMENTO = datetime(2026, 9, 20, 17, 0, tzinfo=UTC)
ENVIO = datetime(2026, 9, 13, 12, 0, tzinfo=UTC)


def dados_da_mensagem(**overrides):
    """O que `_enviar` resolve antes de chamar a função: nada da inscrição além do link (121)."""
    return {
        "edital": "Edital 77/2026",
        "processo": "Processo Seletivo de Alunos",
        "vencimento": VENCIMENTO,
        "enviado_em": ENVIO,
        "link": "https://selecoes.exemplo.test/selecoes/inscricoes/abc/convocacao",
        "escolha": EscolhaDaMensagem(INICIAL, SO_DOCUMENTO),
        "atendimento": "selecao@exemplo.test",
        # A unidade do Edital, que quem envia resolve (109): a função a recebe pronta.
        "assinatura": "Cefor/Ifes",
        "unidade": "Cefor",
        **overrides,
    }


# O que **não** pode estar na mensagem, e por quê: dados da pessoa que a mensagem não precisa para
# cumprir a sua função, e a frase que promete o que a convocação não decide.
PROIBIDOS = (
    "123.456.789-00",
    "27999990000",
    "90.0000",
    "direito à vaga",
    "recebido em",
    "lido em",
    "entregue em",
)


@pytest.fixture
def caixa(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "nao-responda@exemplo.test"
    mail.outbox.clear()
    return mail.outbox


def enviar(caixa, **overrides):
    envio = enviar_mensagem_de_convocacao(
        para="candidata@exemplo.test", dados=dados_da_mensagem(**overrides)
    )
    assert envio.detalhe == "", "o caminho feliz não devolve detalhe técnico"
    return caixa[-1]


class TestOQueAMensagemDiz:
    def test_diz_o_que_fazer_o_prazo_e_o_canal_de_atendimento(self, caixa):
        """As três coisas da `FR-290`, e é por elas que a mensagem existe."""
        mensagem = enviar(caixa)

        assert "20/09/2026" in mensagem.body, "até quando"
        # O que fazer, pela frase da obrigação (121, FR-3884, revendo a FR-290 da 019).
        assert "que você envia pela sua área do candidato" in mensagem.body, "o que fazer"
        assert "selecao@exemplo.test" in mensagem.body, "com quem falar"

    def test_sem_canal_nenhum_a_linha_do_atendimento_nao_aparece(self, caixa):
        """FR-6416 da `156`, no texto e no HTML."""
        mensagem = enviar(caixa, atendimento="")
        html = mensagem.alternatives[0][0]

        assert "Em caso de dúvida" not in mensagem.body and "Em caso de dúvida" not in html
        assert "comissão do certame" not in mensagem.body + html

    def test_o_assunto_nomeia_o_edital(self, caixa):
        """Quem recebe precisa saber de qual certame se trata antes de abrir — e, desde a 121, o que
        a chamada pede e até quando (FR-3884)."""
        mensagem = enviar(caixa)

        assert (
            mensagem.subject
            == "Ifes · Convocação no Edital 77/2026: envie seus documentos até 20/09"
        )

    def test_o_prazo_diz_so_a_data(self, caixa):
        """`FR-6428` e `D-014` da `156`: o prazo é a data informada no ato, e o envio só o põe em
        curso.

        A mensagem dizia "contado do envio desta mensagem". Lida num reenvio, a cláusula sugeria
        prazo novo a quem perde a vaga se perder a data — e este teste afirmava a cláusula, em vez
        de acusá-la (`doc/achado-reenvio-da-convocacao-sugere-prazo-novo.md`).
        """
        mensagem = enviar(caixa)

        assert re.search(r"^Prazo para atender: até [^\n]+\.$", mensagem.body, re.M)
        assert "contado do envio" not in mensagem.body

    def test_edital_sem_prazo_publicado_nao_ganha_um(self, caixa):
        """Vencimento nulo é "este Edital não publicou prazo", e a mensagem não o inventa."""
        mensagem = enviar(caixa, vencimento=None)

        assert "O prazo para atender é o que o Edital publica." in mensagem.body
        assert "contado do envio" not in mensagem.body


class TestOQueAMensagemNaoDiz:
    @pytest.mark.parametrize("proibido", PROIBIDOS)
    def test_nao_carrega_dado_que_nao_ajuda_quem_le(self, caixa, proibido):
        mensagem = enviar(caixa)

        assert proibido not in mensagem.body
        assert proibido not in mensagem.subject

    def test_nao_afirma_direito_a_vaga(self, caixa):
        """`FR-292c`: convocar é chamar para cumprir uma etapa, e não entregar a vaga."""
        mensagem = enviar(caixa)

        for frase in ("direito à vaga", "vaga garantida", "você foi aprovada"):
            assert frase.lower() not in mensagem.body.lower()

    def test_nao_carrega_link_que_autentica(self, caixa):
        """P-001 da `010`: o endereço é a porta da área, e a entrada continua sendo por código."""
        mensagem = enviar(caixa)

        for marca in ("token=", "code=", "acesso=", "?t="):
            assert marca not in mensagem.body


class TestAFalhaNaoInterrompe:
    def test_a_falha_devolve_detalhe_tecnico_sem_o_endereco(self, settings):
        """**A falha não apaga o ato** (`FR-269a`), e o detalhe técnico não leva dado pessoal.

        Ele vai para o registro do servidor e para a tela de quem conduz o certame, e o endereço de
        alguém não tem por que estar em nenhum dos dois.
        """
        settings.EMAIL_BACKEND = "tests.unit.convocacao.test_mensagem.CorreioQueFalha"

        envio = enviar_mensagem_de_convocacao(
            para="candidata@exemplo.test", dados=dados_da_mensagem()
        )

        assert envio.detalhe
        assert "candidata@exemplo.test" not in envio.detalhe
        assert envio.modelo.startswith("inicial:sha256-com-estilos:"), (
            "a falha grava o modelo (FR-3889)"
        )


class CorreioQueFalha(BaseEmailBackend):
    """Um backend de correio que sempre falha, para exercitar o caminho da falha de emissão."""

    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, mensagens):
        raise OSError("conexão recusada pelo servidor de SMTP")


def test_o_prazo_e_dito_no_fuso_de_quem_le(caixa):
    """`UX-038`: a pessoa lê o prazo no relógio dela, e não em ISO nem em UTC.

    **A diferença entre 17h e 14h decide se alguém perde a vaga**, e `strftime` sobre um instante
    ciente formata no fuso que ele carrega. Um vencimento gravado às 17:00 UTC saía como "17:00"
    numa mensagem lida em São Paulo — três horas de prazo que a pessoa não tem, e que ela só
    descobriria não ter depois de perder.

    *A primeira versão deste teste afirmava "17:00" e prendia o defeito em vez de acusá-lo.*

    Desde a 121 o prazo sai da função única, com o dia da semana e no formato `HHhMM` (FR-3873,
    FR-3875): a mesma do portal.
    """
    from zoneinfo import ZoneInfo

    from django.conf import settings

    from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar

    mensagem = enviar(caixa)
    prazo = apresentar(VENCIMENTO, ENVIO, ZoneInfo(settings.TIME_ZONE))

    assert f"Prazo para atender: até {prazo.por_extenso}." in mensagem.body
    assert "2026-09-20T17:00" not in mensagem.body


def test_o_prazo_em_sao_paulo_sai_tres_horas_antes_do_utc(caixa, settings):
    """A asserção literal, para que a anterior não passe por um fuso que calha de ser UTC."""
    settings.TIME_ZONE = "America/Sao_Paulo"

    mensagem = enviar(caixa)

    # `HHhMM`, e nunca `HH:MM` (121, FR-3875).
    assert "domingo, 20/09/2026, às 14h00" in mensagem.body
    assert "17h00" not in mensagem.body and ":00" not in mensagem.body


class CorreioQueEngole(BaseEmailBackend):
    """Um backend que aceita a chamada e **não** entrega: devolve zero, sem levantar nada.

    Não é hipótese de laboratório — é o que um relay devolve quando recusa o destinatário sem
    fechar a conexão, e o que `fail_silently` produz por dentro.
    """

    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, mensagens):
        return 0


def test_o_retorno_zero_do_correio_e_falha(settings):
    """**A falha mais silenciosa possível**, porque tudo indica sucesso.

    `send_mail` devolve quantas mensagens entraram na fila. Descartar o retorno gravava `ENVIADA` e
    iniciava o prazo de uma convocação que não saiu — e o desfecho que decorre disso é a pessoa
    perder a vaga por não ter respondido a uma mensagem que nunca recebeu.
    """
    settings.EMAIL_BACKEND = "tests.unit.convocacao.test_mensagem.CorreioQueEngole"

    envio = enviar_mensagem_de_convocacao(para="candidata@exemplo.test", dados=dados_da_mensagem())

    assert envio.detalhe, "zero mensagens entregues é falha, e não sucesso"
    assert "candidata@exemplo.test" not in envio.detalhe


class TestComoAtender:
    """214, FR-11841 e FR-11876: a mensagem diz o que a página diz."""

    def enviar(self, caixa, variante, **overrides):
        return enviar(caixa, escolha=EscolhaDaMensagem(INICIAL, variante), **overrides)

    @pytest.mark.parametrize(
        "variante, orientacao, frase",
        [
            (NENHUM, None, "Esta convocação não pede envio pelo portal."),
            (SO_OPCIONAL, None, "Esta convocação só pede documento opcional"),
            (NENHUM, PESSOALMENTE, "O que você precisa fazer: Comparecer pessoalmente."),
            (SO_DOCUMENTO, PESSOALMENTE, "Além do envio pelo portal: Comparecer pessoalmente."),
            (NENHUM, NADA, "Você não precisa fazer nada."),
        ],
    )
    def test_cada_caso_diz_o_que_fazer_nas_duas_partes(self, caixa, variante, orientacao, frase):
        mensagem = self.enviar(caixa, variante, orientacao=orientacao)
        [(html, _)] = mensagem.alternatives
        assert frase in mensagem.body and frase in html
        assert "Siga as instruções" not in mensagem.body
        confere = "a comissão confere o que você enviar" in mensagem.body
        assert confere == (variante in (SO_DOCUMENTO, SO_OPCIONAL)), "só a quem pode enviar algo"

    def test_onde_e_quando_vao_e_o_resto_fica_na_pagina(self, caixa):
        mensagem = self.enviar(caixa, NENHUM, orientacao=PESSOALMENTE)
        assert "Onde: Secretaria" in mensagem.body and "RG" not in mensagem.body
        assert "Atendimento: das 9h às 12h." in mensagem.body
        assert "estão na sua convocação" in mensagem.body

    def test_nada_a_fazer_nao_fala_de_prazo(self, caixa):
        mensagem = self.enviar(caixa, NENHUM, orientacao=NADA)
        [(html, _)] = mensagem.alternatives
        assert "20/09" not in mensagem.subject + mensagem.body + html

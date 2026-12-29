"""A regra do contato do Edital, sem banco: conferir, ler e escrever (238)."""

import pytest

from processo_seletivo.editais.domain import contato
from processo_seletivo.editais.domain.contato import Contato
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    ATO_DE_RETIFICACAO,
    _contato_do_edital,
    _contato_escrito_no_texto,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.correio import responder_a

EMAIL = "selecao@exemplo.test"
HORARIO = "segunda a sexta, das 8h às 17h"
FRASE = (
    "Quaisquer dúvidas sobre o Processo Seletivo e sobre este Edital deverão ser esclarecidas "
    "exclusivamente pelo e-mail: selecao@exemplo.test"
)


def _codigos(ato=ATO_DE_PUBLICACAO, **conteudo):
    return [achado.code for achado in _contato_do_edital(conteudo, ato=ato)]


def test_o_contato_se_guarda_numa_forma_so():
    """FR-14002, FR-14003: pontas aparadas, minúsculas e o telefone formatado."""
    guardado = contato.conferir(
        "  Selecao@Exemplo.TEST ", "27 3198 0925", True, " segunda a sexta,\n das 8h  às 17h "
    )
    assert guardado == Contato(EMAIL, "(27) 3198-0925", True, HORARIO)


@pytest.mark.parametrize("email", [None, "", "   "])
def test_sem_e_mail_nao_ha_contato(email):
    with pytest.raises(DomainError) as recusa:
        contato.conferir(email)
    assert recusa.value.code == contato.EMAIL_AUSENTE


@pytest.mark.parametrize(
    "email",
    [
        "selecao",
        "a@exemplo.test, b@exemplo.test",
        "Seleção <selecao@exemplo.test>",
        "selecao@exemplo.test\nBcc: outro@exemplo.test",
        "a" * 250 + "@exemplo.test",
    ],
    ids=["sem-dominio", "dois", "com-nome", "quebra-de-linha", "longo"],
)
def test_e_mail_que_nao_e_um_endereco_so_e_recusado(email):
    """FR-14002: um endereço, sem nome de exibição — ele vai a um cabeçalho de mensagem."""
    with pytest.raises(DomainError) as recusa:
        contato.conferir(email)
    assert recusa.value.code == contato.EMAIL_INVALIDO


def test_qualquer_dominio_serve():
    assert contato.conferir("bolsas@fundacao.example").email == "bolsas@fundacao.example"


@pytest.mark.parametrize("telefone", ["3198-0925", "(00) 3198-0925", "27 1", "ramal 12"])
def test_telefone_invalido_e_recusado_e_nao_corrigido(telefone):
    with pytest.raises(DomainError) as recusa:
        contato.conferir(EMAIL, telefone)
    assert recusa.value.code == contato.TELEFONE_INVALIDO


def test_horario_longo_demais_e_recusado():
    """FR-14009."""
    assert contato.conferir(EMAIL, horario="h" * 150).horario == "h" * 150
    with pytest.raises(DomainError) as recusa:
        contato.conferir(EMAIL, horario="h" * 151)
    assert recusa.value.code == contato.HORARIO_INVALIDO


def test_a_marca_de_whatsapp_cai_sem_telefone():
    """FR-14004: a caixa que ficou marcada depois de apagado o número."""
    assert contato.conferir(EMAIL, "", True).whatsapp is False


@pytest.mark.parametrize(
    ("dados", "fim", "resumo"),
    [
        (Contato(EMAIL), ".", EMAIL),
        (
            Contato(EMAIL, "(27) 3198-0925"),
            " ou pelo telefone: (27) 3198-0925.",
            f"{EMAIL} ou telefone (27) 3198-0925",
        ),
        (
            Contato(EMAIL, "(27) 3198-0925", True),
            " ou pelo WhatsApp: (27) 3198-0925.",
            f"{EMAIL} ou WhatsApp (27) 3198-0925",
        ),
        (
            Contato(EMAIL, horario=HORARIO),
            f". Horário de atendimento: {HORARIO}.",
            f"{EMAIL}; horário de atendimento: {HORARIO}",
        ),
        (
            Contato(EMAIL, "(27) 3198-0925", True, f"{HORARIO}."),
            f" ou pelo WhatsApp: (27) 3198-0925. Horário de atendimento: {HORARIO}.",
            f"{EMAIL} ou WhatsApp (27) 3198-0925; horário de atendimento: {HORARIO}",
        ),
    ],
    ids=["e-mail", "telefone", "whatsapp", "horario", "horario-com-ponto-final"],
)
def test_o_item_e_a_linha_do_resumo(dados, fim, resumo):
    """FR-14011, FR-14014."""
    assert contato.clausula(dados) == FRASE + fim
    assert contato.no_resumo(dados) == resumo


def test_sem_contato_nao_ha_item_nem_linha():
    assert contato.clausula(Contato()) is None and contato.no_resumo(Contato()) == ""
    assert contato.do_conteudo({}) == Contato() == contato.do_conteudo(None)


def test_a_falta_so_impede_a_publicacao():
    """FR-14023, FR-14024: o acervo sem contato continua retificável."""
    assert _codigos() == ["contact_email_missing"]
    assert _codigos(ATO_DE_RETIFICACAO) == []


@pytest.mark.parametrize("ato", [ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO])
@pytest.mark.parametrize(
    ("conteudo", "codigo"),
    [
        ({"contactEmail": "selecao"}, "contact_email_invalid"),
        ({"contactEmail": f" {EMAIL}"}, "contact_email_invalid"),
        ({"contactEmail": 3}, "contact_email_invalid"),
        ({"contactEmail": EMAIL, "contactPhone": "2731980925"}, "contact_phone_invalid"),
        ({"contactEmail": EMAIL, "contactPhoneIsWhatsapp": True}, "contact_whatsapp_without_phone"),
        ({"contactEmail": EMAIL, "contactPhoneIsWhatsapp": "sim"}, "contact_whatsapp_invalid"),
        ({"contactEmail": EMAIL, "contactHours": "h" * 151}, "contact_hours_invalid"),
        ({"contactEmail": EMAIL, "contactHours": "8h\n17h"}, "contact_hours_invalid"),
        ({"contactEmail": EMAIL, "contactHours": 8}, "contact_hours_invalid"),
    ],
)
def test_a_forma_errada_impede_os_dois_atos(ato, conteudo, codigo):
    """A Retificação pela API não passa por tela nenhuma: a conferência é do domínio."""
    assert _codigos(ato, **conteudo) == [codigo]


def test_telefone_sem_e_mail_nao_entra_por_retificacao():
    codigos = _codigos(ATO_DE_RETIFICACAO, contactEmail=None, contactPhone="(27) 3198-0925")
    assert codigos == ["contact_phone_without_email"]


def test_horario_sem_e_mail_nao_entra_por_retificacao():
    codigos = _codigos(ATO_DE_RETIFICACAO, contactEmail=None, contactHours=HORARIO)
    assert codigos == ["contact_hours_without_email"]


def test_o_contato_escrito_no_texto_adverte_e_nao_impede():
    """FR-14017: repetido ou diferente, a Retificação do campo deixaria a cópia para trás."""
    secao = {
        "id": "00000000-0000-0000-0000-000000000001",
        "key": "informacoes-gerais",
        "type": "TEXT",
        "title": "Informações gerais",
        "content": "Dúvidas sobre este Edital: escreva para outra.caixa@exemplo.test.",
    }
    (achado,) = _contato_escrito_no_texto({"contactEmail": EMAIL, "sections": [secao]})
    assert achado.code == "contact_written_in_text"
    assert achado.severity != "BLOCKING"
    assert _contato_escrito_no_texto({"sections": [secao]}) == []


def test_a_resposta_vai_ao_contato_ou_a_quem_envia():
    """FR-14030, FR-14031."""
    remetente = "Seleções <nao-responda@exemplo.test>"
    assert responder_a(remetente, EMAIL) == [EMAIL]
    assert responder_a(remetente) == ["nao-responda@exemplo.test"]
    assert responder_a("") == []

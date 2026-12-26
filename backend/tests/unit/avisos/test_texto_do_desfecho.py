"""O texto do aviso de que há resultado: diz que há, e nunca qual (156, FR-6433 a FR-6435)."""

import re

from processo_seletivo.avisos.domain import desfecho
from processo_seletivo.portal.situacao import DESFECHOS

LINK = "https://selecoes.exemplo.test/selecoes/inscricoes/x/convocacao"


def compor(**mudado):
    return desfecho.compor(
        **{
            "instituicao": "Ifes",
            "assinatura": "Cefor/Ifes",
            "edital": "Edital 77/2026",
            "link": LINK,
            "atendimento": "selecao@exemplo.test",
            **mudado,
        }
    )


def test_o_assunto_e_o_corpo_sao_os_da_spec():
    assunto, corpo = compor()

    assert assunto == "Ifes · Edital 77/2026: há resultado registrado na sua convocação"
    partes = [
        "Há resultado registrado da sua convocação no Edital 77/2026. Para ver o resultado e o que "
        "fazer depois, entre na sua área do candidato.",
        LINK,
        "código de seis dígitos",
        "—\nEste aviso não é o registro oficial e não altera prazo nem resultado.",
        "fale com selecao@exemplo.test.",
        "Cefor/Ifes — Seleções",
    ]
    assert [corpo.index(p) for p in partes] == sorted(corpo.index(p) for p in partes)


def test_nao_diz_qual_nem_de_quem():
    """SC-2127. A função nem recebe espécie, nome ou protocolo: o texto é um só."""
    tudo = " ".join(compor()).lower()

    for rotulo in DESFECHOS.values():
        assert rotulo.lower() not in tudo
    for proibido in ("indefer", "desist", "inérc", "cpf", "protocolo", "modalidade", "fundamento"):
        assert proibido not in tudo
    assert not re.search(r"\baceit", tudo)


def test_sem_canal_nao_manda_falar_com_ninguem():
    assert "Em caso de dúvida" not in compor(atendimento="")[1]


def test_as_chaves_chegam_escapadas_ao_despacho():
    _, corpo = compor(edital="Edital {nome_do_candidato}")
    assert "{{nome_do_candidato}}" in corpo

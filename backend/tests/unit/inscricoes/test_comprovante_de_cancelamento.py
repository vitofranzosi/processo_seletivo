"""O comprovante de cancelamento da inscrição (190, FR-9219, SC-3165).

Sem banco: o documento é composto dos fatos que o portal lê do ato, e é aqui que se prova o que
vale para todo comprovante do sistema — sempre PDF/A, os mesmos bytes para os mesmos fatos, e um
código de verificação que não se confunde com o do envio. A conformidade com o veraPDF é do lote
da `178` (`tests/pdfa/exemplares.py`, exemplar `cancelamento`).
"""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

from processo_seletivo.inscricoes.domain.autenticidade import (
    codigo_de_verificacao,
    codigo_de_verificacao_do_cancelamento,
)
from processo_seletivo.inscricoes.infrastructure.comprovante_pdf import (
    render_comprovante_de_cancelamento_pdf,
)
from tests.interface.test_fluxo import texto_de_pdf_bytes
from tests.pdfa.exemplares import cancelamento as exemplar

INSCRICAO = SimpleNamespace(
    protocolo="INS-2026-ABCD1234",
    identity_subject="cand:maria",
    edital_id=uuid.UUID(int=1),
    profile_id=uuid.UUID(int=2),
    modality_id=None,
    submitted_at=datetime(2026, 12, 10, 17, 5, tzinfo=UTC),
    comprovante_com_dados=False,
)
ATO = SimpleNamespace(pk=uuid.UUID(int=3), cancelada_em=datetime(2026, 12, 11, 12, 30, tzinfo=UTC))


def test_e_sempre_pdfa_e_diz_o_que_e():
    arquivo = exemplar()

    assert arquivo.startswith(b"%PDF")
    # A identificação da norma no XMP: o comprovante nasce PDF/A, sem escritor antigo (178).
    assert b"pdfaid:part" in arquivo
    texto = texto_de_pdf_bytes(arquivo)
    assert "COMPROVANTE DE CANCELAMENTO DE INSCRIÇÃO" in texto
    assert "Cancelada em" in texto
    assert "Escolhi o perfil errado" in texto


def test_os_mesmos_fatos_dao_os_mesmos_bytes():
    """Determinístico, como o do envio: é o que permite publicar o resumo do arquivo (FR-063)."""
    assert exemplar() == exemplar()


def test_o_codigo_nao_e_o_do_envio_e_muda_com_o_ato():
    do_envio = codigo_de_verificacao(INSCRICAO, [])
    do_cancelamento = codigo_de_verificacao_do_cancelamento(INSCRICAO, ATO)
    de_outro_ato = codigo_de_verificacao_do_cancelamento(
        INSCRICAO, SimpleNamespace(pk=uuid.UUID(int=4), cancelada_em=ATO.cancelada_em)
    )

    assert do_cancelamento != do_envio
    assert do_cancelamento != de_outro_ato
    assert len(do_cancelamento) == len(do_envio)


def test_os_campos_aparecem_na_ordem_dada():
    arquivo = render_comprovante_de_cancelamento_pdf(
        {
            "unidade": {"cabecalho": ["Unidade de teste"]},
            "protocolo": INSCRICAO.protocolo,
            "codigo_de_verificacao": "AAAA-BBBB-CCCC",
            "endereco": "https://gps.exemplo/",
            "campos": [("Enviada em", "10/12/2026"), ("Cancelada em", "11/12/2026")],
        }
    )

    texto = texto_de_pdf_bytes(arquivo)
    assert texto.index("Enviada em") < texto.index("Cancelada em")
    assert "AAAA-BBBB-CCCC" in texto
    assert INSCRICAO.protocolo in texto

"""A margem da estimativa, medida nos Editais do corpus (252, SC-8605).

Em 30/12/2026, com o tokenizer do Qwen: 0,319 token por byte no 01/2026, 0,302 no 91/2026, 0,306 no
92/2026 e 0,313 no texto da conferência. A folga de 15% cobre com sobra a variação de 4%.
"""

import pytest
from django.utils import timezone

from processo_seletivo.duvidas.application.consultar import contexto
from processo_seletivo.duvidas.domain import fontes, mensagens
from processo_seletivo.ia.domain import prova
from processo_seletivo.ia.infrastructure import contagem
from tests.fixtures.corpus import publicar_do_corpus

pytestmark = [pytest.mark.django_db, pytest.mark.integration]
TOKENIZER = "qwen3.8-27b"


@pytest.mark.parametrize("numero", ["01", "91", "92"])
def test_a_estimativa_cobre_o_edital_real(api_client, numero):
    pytest.importorskip("tokenizers")
    da_prova = prova.da_leitura(("ipê", "cedro"), 60_000)
    lidos = sum(contagem.contar_com(TOKENIZER, m["content"]) for m in da_prova)
    estimador = contagem.Contador(proporcao=contagem.proporcao(da_prova, lidos))

    edital, _ = publicar_do_corpus(api_client, numero, chave=f"margem-{numero}")
    lido = contexto(edital_id=edital.id, instante=timezone.now())
    montadas = mensagens.montar(lido, fontes.fontes_completas(lido), [], "Quantas vagas?").mensagens
    exato = sum(contagem.contar_com(TOKENIZER, m["content"]) for m in montadas)
    estimado = estimador.contar(montadas)

    assert estimado >= exato
    # E um serviço que leu tudo não é acusado de corte.
    assert exato >= estimado * (1 - estimador.tolerancia)

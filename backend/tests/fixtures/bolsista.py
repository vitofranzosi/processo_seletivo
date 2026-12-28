"""O certame do Edital de bolsista da `184`: zero vaga em todo recorte, reserva e três listas.

Ampla, PPI e PcD, seis inscritos — os dois primeiros PPI, o terceiro PcD —, ordem por sorteio em
cada recorte, corte emitido, todos habilitados e uma apuração de zero vagas em cada lista. A ordem
vem do sorteio e muda entre execuções: quem usa o cenário lê a ordem, e não a supõe.

Funções ficam aqui, e a fixture fica no módulo que a usa — a regra de `tests/fixtures/corte.py`.
"""

from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import certame_sorteado_com_quadro
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, MARCO

RECORTES = (None, LISTA_PPI, LISTA_PCD)


def montar_bolsista(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    prefixo="184",
    sequencia=None,
    reversao=None,
):
    from tests.integration.ocupacao.test_concomitancia import habilitar

    certame = certame_sorteado_com_quadro(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        com_corte=True,
        quantos=6,
        cotistas_ppi=2,
        geral=0,
        ppi=0,
        pcd=0,
        alvo=6,
        reserva="UNLIMITED",
        sequencia=sequencia,
        reversao=reversao,
    )
    emitir_cortes(certame, gestor, prefixo)
    habilitar(certame, certame["inscricoes"])
    for indice, lista in enumerate(RECORTES):
        apurar(certame, gestor, lista, chave=f"{prefixo}-inicial-{indice}")
    return certame


def emitir_cortes(certame, gestor, prefixo="184", listas=RECORTES):
    from processo_seletivo.classificacao.application.corte import calcular_corte
    from processo_seletivo.classificacao.application.emissao_do_corte import (
        assinatura_da_proposta,
        emitir_corte,
    )

    for indice, lista in enumerate(listas):
        proposta = calcular_corte(
            edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
        )
        emitir_corte(
            actor=gestor,
            processo_id=certame["processo"].id,
            edital_id=certame["edital"].id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=lista,
            idempotency_key=f"{prefixo}-corte-{indice}",
            correlation_id="teste-184",
            confirmacao_do_calculo=assinatura_da_proposta(proposta),
        )


def apurar(certame, gestor, lista, *, chave, motivo=""):
    return emitir_apuracao(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=lista,
        idempotency_key=chave,
        correlation_id="teste-184",
        motivo=motivo,
    )

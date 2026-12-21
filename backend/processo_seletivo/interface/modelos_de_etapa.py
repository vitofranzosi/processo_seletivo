"""O que o cartão da Etapa mostra de um modelo de etapa (199, FR-10108, FR-10110).

**Tudo derivado, nada gravado além do contexto.** O estado de cada campo — sugerido, a completar, a
confirmar — sai da configuração e do contexto do rascunho (`editais.domain.modelos_de_etapa`), e por
isso recarregar a página não o muda. O que esta função acrescenta à Etapa é leitura para o template;
a gravação nunca o lê de volta.
"""

from decimal import Decimal, InvalidOperation
from uuid import uuid4

from processo_seletivo.editais.domain import modelos_de_etapa as dominio

#: Os modelos na ordem da escolha, e "Em branco" por último (contrato §1).
EM_BRANCO = {"chave": "", "nome": "Em branco", "descricao": "o cartão de hoje, sem nada preenchido"}


#: O que a Etapa restrita não pode ter: decide por todas as listas (a conferência
#: `alcance_em_papel_de_todos`, em `editais/domain/validation.py`).
CAMPOS_DE_TODAS_AS_LISTAS = ("classificatory", "weight")


def opcoes_da_escolha():
    return [
        {"chave": modelo.chave, "nome": modelo.nome, "descricao": modelo.descricao}
        for modelo in dominio.MODELOS.values()
    ] + [EM_BRANCO]


def etapa_nova(chave, periodos_vazios):
    """A Etapa que o fragmento desenha a partir do modelo — ainda sem nada gravado (FR-10105)."""
    modelo = dominio.modelo_da_chave(chave)
    base = {"id": str(uuid4()), "nova": True, "ownResultPeriods": periodos_vazios}
    if modelo is None:
        return base
    criterios = [{**criterio, "id": str(uuid4())} for criterio in modelo.criterios]
    return {
        **base,
        **modelo.valores,
        "criteria": criterios,
        "modelo": modelo.chave,
    }


def _igual(atual, sugerido):
    if sugerido is None:
        return atual in (None, "")
    if isinstance(sugerido, bool):
        return bool(atual) == sugerido
    if isinstance(sugerido, (int, Decimal)):
        try:
            return Decimal(str(atual)) == Decimal(str(sugerido))
        except (InvalidOperation, ValueError):
            return False
    return str(atual or "") == str(sugerido)


def _a_completar(etapa, modelo):
    itens = []
    if dominio.EVENTO_DA_ETAPA in modelo.a_completar and not etapa.get("scheduleEventId"):
        itens.append(dominio.EVENTO_DA_ETAPA)
    if etapa.get("modalityCodes") is not None and not etapa.get("modalityCodes"):
        itens.append(dominio.MODALIDADES)
    if etapa.get("ownResultPublication") and any(
        not periodo.get("evento") for periodo in etapa.get("ownResultPeriods") or []
    ):
        itens.append(dominio.EVENTOS_DAS_PUBLICACOES)
    return itens


def estado(etapa, registro):
    """O estado do modelo para o cartão, ou `None` na Etapa que não veio de modelo.

    - `sem_resposta`: as decisões críticas visíveis sem confirmação no contexto atual — o cartão as
      desenha sem opção marcada e com o oculto vazio;
    - `pendentes`: as que impedem a submissão (`sem_resposta`, mais "Sim" sem nota mínima);
    - `contextos`: o oculto de cada decisão confirmada (R-005);
    - `sugeridos`: os campos cujo valor ainda é o do modelo;
    - `a_completar`: o que o modelo não tem como saber e ainda está vazio.
    """
    modelo = dominio.modelo_da_chave((registro or {}).get("modelo") or etapa.get("modelo"))
    if modelo is None:
        return None
    registro = registro or {"modelo": modelo.chave, "confirmadas": {}}
    confirmadas = registro.get("confirmadas") or {}
    visiveis = dominio.visiveis(etapa)
    restrita = etapa.get("modalityCodes") is not None
    # **Toda decisão crítica não confirmada no contexto atual, visível ou não.** A escondida também
    # se desenha sem opção marcada: a folha a esconde, mas a mudança de forma ou de alcance a faz
    # aparecer na mesma tela, e ela não pode aparecer respondida pelo valor gravado ou pelo padrão
    # do cartão — chegaria assim à gravação, com o oculto vazio, e seria confirmada sem escolha
    # (FR-10113, C-17). Confirmada só existe a visível (`confirmadas_na_gravacao`).
    sem_resposta = [
        campo
        for campo in dominio.DECISOES_CRITICAS
        if campo not in visiveis or confirmadas.get(campo) != dominio.contexto(etapa, campo)
    ]
    return {
        "chave": modelo.chave,
        "nome": modelo.nome,
        "sem_resposta": sem_resposta,
        "pendentes": dominio.pendentes(etapa, registro),
        "contextos": {
            campo: confirmadas[campo]
            for campo in visiveis
            if campo not in sem_resposta and campo in confirmadas
        },
        "sugeridos": [
            campo
            for campo in dominio.CAMPOS_SUGERIVEIS
            if campo in modelo.valores
            # A caixa que o modelo deixa desmarcada não leva a marca: "☐ Classificatória
            # SUGESTÃO" se lia como "o modelo sugere classificatória" (199, oportunidade 4).
            and modelo.valores[campo] is not False
            and _igual(etapa.get(campo), modelo.valores[campo])
            # Na Etapa restrita, classificar e ter peso são recusados pela conferência
            # (`alcance_em_papel_de_todos`): o que o modelo sugeriu deixa de ser sugestão, e o aviso
            # diz o que ajustar (oportunidade 3).
            and not (restrita and campo in CAMPOS_DE_TODAS_AS_LISTAS)
        ],
        "conflitos_com_a_restricao": [
            campo
            for campo in CAMPOS_DE_TODAS_AS_LISTAS
            if restrita
            and (
                etapa.get(campo)
                if campo == "classificatory"
                else etapa.get(campo) not in (None, "")
            )
        ],
        "a_completar": _a_completar(etapa, modelo),
        "eliminacao_respondida": dominio.ELIMINATORIA in visiveis
        and dominio.ELIMINATORIA not in sem_resposta,
    }

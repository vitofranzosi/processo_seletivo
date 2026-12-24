"""O estado dos documentos da convocação, derivado — e a guarda dos desfechos que incluem (115).

**Nada aqui é gravado.** O estado do item e o da convocação são lidos das apresentações e das
conferências, que são append-only (FR-3590, FR-3591). Uma coluna de estado exigiria `UPDATE` numa
tabela que o recusa, e seria a segunda máquina de estados que a decisão do usuário proíbe (D-004):
a única consequência da conferência é a guarda do aceite e da regularização (FR-3592).

Funções puras sobre objetos que tenham os atributos dos modelos — a aplicação as alimenta com o que
já leu, numa consulta só por chamada, e o domínio não consulta nada por conta própria.
"""

import re

from processo_seletivo.convocacao.domain import nomes

OBRIGATORIO = "OBRIGATORIO"
FACULTATIVO = "FACULTATIVO"
NAO_SE_APLICA = "NAO_SE_APLICA"


def vigente(linhas):
    """A mais recente — a apresentação de maior número, ou a última conferência."""
    return linhas[-1] if linhas else None


def estado_do_item(apresentacoes, conferencias):
    """Um dos seis estados da FR-3590, pela tabela escrita lá.

    `apresentacoes` em ordem de número; `conferencias` em ordem de registro.
    """
    apresentacao = vigente(apresentacoes)
    conferencia = vigente(conferencias)
    if conferencia is not None and conferencia.resultado == nomes.NAO_SE_APLICA_NA_CONFERENCIA:
        # O "não se aplica" vale mesmo que algo tenha sido apresentado depois: quem conferiu disse
        # que este documento não é pedido a esta pessoa, e uma nova versão não o torna pedido.
        if apresentacao is None or conferencia.apresentacao_id in (None, apresentacao.id):
            return nomes.ITEM_NAO_SE_APLICA
    if conferencia is not None and getattr(conferencia, "recebido_pessoalmente", False):
        # **O que se viu no local vem depois do arquivo** (217, FR-12062): quem levou outro no lugar
        # do que foi recusado na inscrição entregou, ainda que o arquivo antigo continue ali.
        return (
            nomes.ITEM_CONFORME if conferencia.resultado == nomes.CONFORME else nomes.ITEM_PENDENTE
        )
    if apresentacao is None:
        # A pendência registrada sobre o que nem chegou é pendência, e o motivo dela é o que a
        # pessoa precisa ler (FR-3585): dizer só "a apresentar" o esconderia.
        if conferencia is not None and conferencia.resultado == nomes.PENDENTE:
            return nomes.ITEM_PENDENTE
        return nomes.ITEM_A_APRESENTAR
    if conferencia is None:
        return nomes.ITEM_RECEBIDO
    if conferencia.apresentacao_id != apresentacao.id:
        # A conferência julgou outra versão. Se ela era pendência, a nova é a resposta; se não, a
        # nova simplesmente chegou e ainda não foi vista.
        if conferencia.resultado == nomes.PENDENTE:
            return nomes.ITEM_COMPLEMENTADO
        return nomes.ITEM_RECEBIDO
    if conferencia.resultado == nomes.CONFORME:
        return nomes.ITEM_CONFORME
    return nomes.ITEM_PENDENTE


#: Os estados de item que contam como atendidos para os desfechos que incluem (FR-3592).
ATENDIDOS = (nomes.ITEM_CONFORME, nomes.ITEM_NAO_SE_APLICA)


def admite_nao_se_aplica(situacao, *, condicional):
    """Se a conferência pode dizer *"não se aplica"* deste item (131, FR-4457, D-003).

    Só no obrigatório cujo requisito, na versão da lista, o Edital publicou com condição de
    exigência. No incondicional, o *"não se aplica"* afastaria o que o Edital exige de todos — é a
    dispensa que nenhuma regra autoriza; no facultativo, não teria efeito no aceite.
    """
    return situacao == OBRIGATORIO and condicional


def impede_incluir(situacao, estado, *, condicional):
    """O item obrigatório ainda não atendido impede o aceite e a regularização (FR-3592).

    **O "não se aplica" só atende no condicional** (131, FR-4470). O registrado antes da `131` num
    obrigatório incondicional continua gravado e legível, mas não abre o aceite numa chamada aberta
    (11ª decisão): a comissão o substitui por *conforme* ou *pendente*.
    """
    if situacao != OBRIGATORIO:
        return False
    if estado == nomes.ITEM_NAO_SE_APLICA:
        return not condicional
    return estado not in ATENDIDOS


#: Uma letra ou um algarismo, em qualquer alfabeto (`\w` sem o sublinhado).
_PALAVRA = re.compile(r"[^\W_]")


def motivo_tem_conteudo(texto):
    """Se o motivo diz alguma coisa: ao menos uma letra ou um algarismo (131, FR-4458, D-006).

    **É um piso, e não a salvaguarda.** Recusa o que não diz nada — `"."`, `"-"`, `"..."` —, e não
    tenta medir o que diz pouco: o tamanho mínimo só produz textos mais longos sem conteúdo. A
    salvaguarda é a condição publicada e a ciência no aceite.
    """
    return bool(_PALAVRA.search(texto or ""))


def adverte_sem_impedir(situacao, estado):
    """O facultativo apresentado e ainda não visto adverte, e não impede (FR-3592)."""
    return situacao == FACULTATIVO and estado in (nomes.ITEM_RECEBIDO, nomes.ITEM_COMPLEMENTADO)


def estado_da_convocacao(itens, *, decidida, recebe_arquivo=True):
    """Um dos seis estados da FR-3591, na precedência escrita lá.

    `itens` são pares `(item, estado)`; os que não se aplicam pela lista não entram.
    """
    if decidida:
        return nomes.DOCUMENTOS_DECIDIDA
    pedidos = [(item, estado) for item, estado in itens if item.situacao != NAO_SE_APLICA]
    if not pedidos:
        return nomes.DOCUMENTOS_SEM_EXIGENCIA
    estados = {estado for _, estado in pedidos}
    if estados & {nomes.ITEM_RECEBIDO, nomes.ITEM_COMPLEMENTADO}:
        return nomes.DOCUMENTOS_PARA_CONFERIR
    if nomes.ITEM_PENDENTE in estados:
        return nomes.DOCUMENTOS_COM_PENDENCIA
    if not recebe_arquivo and nomes.ITEM_A_APRESENTAR in estados:
        # Ninguém espera envio (217): o que não chegou por aqui pode ter sido entregue no balcão.
        return nomes.DOCUMENTOS_FORA_DO_PORTAL
    if any(
        item.situacao == OBRIGATORIO and estado == nomes.ITEM_A_APRESENTAR
        for item, estado in pedidos
    ):
        return nomes.DOCUMENTOS_AGUARDANDO
    return nomes.DOCUMENTOS_PRONTA


def fundamento_das_pendencias(pendentes):
    """O fundamento pré-redigido do indeferimento, a partir das pendências (FR-3594).

    `pendentes` são pares `(nome do documento, motivo)`. O texto é sugestão: quem registra o edita,
    e ele continua obrigatório e de quem o assina.
    """
    if not pendentes:
        return ""
    itens = "; ".join(
        f"{nome}: {_sem_ponto_final(motivo)}" if motivo else nome for nome, motivo in pendentes
    )
    # O ponto que fecha a frase não vem depois de pontuação que já a fecha: reticências, "?" e "!"
    # do último motivo ficam, e um ponto a mais imprimia "...." ou "?." (132, FR-4516, D-008).
    fim = "" if itens.endswith(_FECHAM_A_FRASE) else "."
    return f"Documentação exigida na convocação não atendida — {itens}{fim}"


_FECHAM_A_FRASE = (".", "?", "!", "…")

#: O que o fundamento do atalho diz do obrigatório que não chegou (152, FR-5801).
NAO_APRESENTADO_NO_PRAZO = "não apresentado no prazo"
#: E o que diz do Requerimento de Matrícula que a pessoa não enviou (211, FR-11524).
REQUERIMENTO_DE_MATRICULA = "Requerimento de Matrícula"
NAO_ENVIADO_NO_PRAZO = "não enviado no prazo"


def fundamento_do_atalho(pendentes, nao_apresentados, *, falta_requerimento=False):
    """O fundamento pré-redigido do atalho, irmão de `fundamento_das_pendencias` (152, FR-5801).

    `pendentes` são pares `(nome, motivo)`; `nao_apresentados`, os nomes dos obrigatórios que não
    chegaram até o vencimento. **Só o que fez o atalho aparecer**: o conforme, o que aguarda a
    comissão e o que ainda está no prazo não são falta da pessoa, e o fundamento é mostrado a ela no
    portal.
    """
    itens = [*pendentes, *((nome, NAO_APRESENTADO_NO_PRAZO) for nome in nao_apresentados)]
    if falta_requerimento:
        itens.append((REQUERIMENTO_DE_MATRICULA, NAO_ENVIADO_NO_PRAZO))
    return fundamento_das_pendencias(itens)


def _sem_ponto_final(motivo):
    """O motivo sem o ponto final simples, que cede à pontuação da frase (132, FR-4516, D-008).

    Quem confere escreve o motivo como frase, e frase termina em ponto: o fundamento saía com ".;"
    entre os itens e ".." no fim. Reticências, "?" e "!" dizem algo, e ficam.
    """
    motivo = motivo.rstrip()
    if motivo.endswith(".") and not motivo.endswith(".."):
        return motivo[:-1].rstrip()
    return motivo

"""A situação da inscrição: o que o topo do acompanhamento diz, e de que ato o diz (063).

**Situação → Por quê → O que fazer**, nesta ordem e sempre as três (FR-1166). A pergunta com que a
pessoa chega é "em que pé eu estou?", e a tela respondia com documentos: o resultado de cada Etapa,
depois um bloco por publicação, e só no meio deles a convocação. Quem estava em duas listas lia
"8º lugar" e "2º lugar" sob o mesmo título e não sabia qual valia.

**Uma função pura, e o template só apresenta** (D-001). A precedência é a regra desta feature, e
regra em `{% if %}` não se testa caso a caso. Nada aqui consulta o banco nem lê o relógio: a view
passa o que já leu, e é por isso que a tela não ganhou consulta nenhuma (D-007).

**O que a função NÃO recebe é a outra metade da regra** (FR-1169, FR-1171). Não há argumento para o
corte da `014` nem para a apuração de ocupação da `016`:

- a apuração guarda contagens, e quem ocupa a vaga sai de cálculo — nenhum ato registra a pessoa
  (L-1). Só a convocação tira alguém de "Aguardando chamada";
- o corte é ato interno da gestão, que nenhuma publicação divulga (L-2).

Sem os dois na assinatura, nenhuma linha desta função consegue deduzir "dentro das vagas" da
posição, nem por descuido. É a prova estrutural; a varredura de vocabulário é a textual.

**As frases moram aqui, e só aqui** (D-005). Rótulos, frases de consequência, de canal e de cadastro
reserva são constantes deste módulo; o template não escreve nenhuma. A prova de que nenhuma outra
frase de consequência existe (SC-453) é ler estes dicionários.
"""

from dataclasses import dataclass, field, replace

from django.urls import reverse
from django.utils import formats, timezone

from processo_seletivo.convocacao.domain import nomes as convocacao_nomes
from processo_seletivo.editais.domain import cadastro_de_reserva
from processo_seletivo.portal import atendimento as da_pagina
from processo_seletivo.portal import desfecho as frases_do_desfecho
from processo_seletivo.portal import obrigacoes as obrigacoes_da_convocacao
from processo_seletivo.portal.leitura import _chave_da_lista
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_DE_CONVOCACAO_POR_EXTENSO,
)
from processo_seletivo.resultados.domain import efeito

# --- O conjunto fechado, em ordem de precedência (D-002) ----------------------------------------
CONVOCADO = "CONVOCADO"
ELIMINADO = "ELIMINADO"
AGUARDANDO_CHAMADA = "AGUARDANDO_CHAMADA"
AGUARDANDO_DEFINITIVO = "AGUARDANDO_DEFINITIVO"
NAO_CLASSIFICADO = "NAO_CLASSIFICADO"
INSCRICAO_ENVIADA = "INSCRICAO_ENVIADA"
# Os degraus da publicação das inscrições (148, FR-5434). **Em linguagem simples, e de propósito**:
# o topo não usa o vocabulário do deferimento (UX-058) nem o da homologação sem explicar (UX-156).
# O nome oficial do ato está na página do ato, a um link; aqui a pessoa lê o que ele significa
# para ela (UX-463).
INSCRICAO_RECEBIDA = "INSCRICAO_RECEBIDA"
INSCRICAO_ACEITA_PRELIMINAR = "INSCRICAO_ACEITA_PRELIMINAR"
INSCRICAO_NAO_ACEITA_PRELIMINAR = "INSCRICAO_NAO_ACEITA_PRELIMINAR"
INSCRICAO_ACEITA = "INSCRICAO_ACEITA"
INSCRICAO_NAO_ACEITA = "INSCRICAO_NAO_ACEITA"
# **O passo da Etapa restrita** (171, FR-7300, FR-7306): três rótulos, e cada um afirma só o que os
# dados mostram. "Aguardando a comissão" é o período encerrado sem registro nenhum — **não** é
# análise iniciada (decisão do usuário de 14/11); "aguardando o resultado" é haver parecer ou
# Resultado que o titular ainda não vê.
PASSO_PENDENTE = "PASSO_PENDENTE"
PASSO_AGUARDA_COMISSAO = "PASSO_AGUARDA_COMISSAO"
PASSO_AGUARDA_RESULTADO = "PASSO_AGUARDA_RESULTADO"
# **O Edital cancelado, para quem ainda não tinha fato registrado** (achado de 16/12/2026, decisão
# do usuário). Não é degrau da precedência: sai de `_no_desfecho_do_edital`, depois dela, e só no
# lugar dos degraus que esperavam resultado.
EDITAL_CANCELADO = "EDITAL_CANCELADO"
# **A inscrição que a decisão sobre o CPF deixou sem efeito** (182, FR-8461). O topo seguia dizendo
# "o resultado será publicado conforme o Edital", e a decisão só aparecia no bloco de baixo.
INSCRICAO_SEM_EFEITO = "INSCRICAO_SEM_EFEITO"

ROTULOS = {
    CONVOCADO: "Convocado",
    ELIMINADO: "Eliminado",
    # **Provisório, e dito como provisório** (FR-1170). "Classificado" a pessoa lê como aprovado; o
    # que o sistema sabe é que há classificação e que ninguém ainda a chamou.
    AGUARDANDO_CHAMADA: "Aguardando chamada",
    AGUARDANDO_DEFINITIVO: "Aguardando resultado definitivo",
    NAO_CLASSIFICADO: "Não classificado",
    INSCRICAO_ENVIADA: "Inscrição enviada",
    INSCRICAO_RECEBIDA: "Inscrição recebida",
    INSCRICAO_ACEITA_PRELIMINAR: "Inscrição aceita (resultado preliminar)",
    INSCRICAO_NAO_ACEITA_PRELIMINAR: "Inscrição não aceita (resultado preliminar)",
    INSCRICAO_ACEITA: "Inscrição aceita",
    INSCRICAO_NAO_ACEITA: "Inscrição não aceita",
    PASSO_PENDENTE: "Falta um passo seu",
    PASSO_AGUARDA_COMISSAO: "Aguardando a comissão",
    PASSO_AGUARDA_RESULTADO: "Aguardando o resultado",
    EDITAL_CANCELADO: "Edital cancelado",
    INSCRICAO_SEM_EFEITO: "Inscrição sem efeito",
}

# **O rótulo de cada desfecho em linguagem simples, e nenhum promovido a matrícula** (FR-1172). O
# *Aceite* é da convocação: inclui a pessoa na contagem de ocupantes, e nenhum ato depois dele
# confirma matrícula ou contratação (L-3). O sexto diz "matrícula" porque é o nome que a `019` dá ao
# desfecho, e não escolha desta tela por tipo de certame.
DESFECHOS = {
    convocacao_nomes.ACEITE: "Vaga confirmada",
    convocacao_nomes.REGULARIZACAO: "Regularização registrada",
    convocacao_nomes.INDEFERIMENTO: "Indeferido na convocação",
    convocacao_nomes.DESISTENCIA_EXPRESSA: "Desistência registrada",
    convocacao_nomes.NAO_ATENDIMENTO: "Convocação não atendida",
    convocacao_nomes.INERCIA: "Matrícula cancelada por inércia",
    convocacao_nomes.RECLASSIFICACAO: "Reclassificado",
}

PROVISORIAS = {
    CONVOCADO,
    AGUARDANDO_CHAMADA,
    AGUARDANDO_DEFINITIVO,
    INSCRICAO_ENVIADA,
    INSCRICAO_RECEBIDA,
    INSCRICAO_ACEITA_PRELIMINAR,
    INSCRICAO_NAO_ACEITA_PRELIMINAR,
    PASSO_PENDENTE,
    PASSO_AGUARDA_COMISSAO,
    PASSO_AGUARDA_RESULTADO,
}

# --- O tom do selo (063, UX-155, emendada em 30/12/2026) ------------------------------------------
# **A cor diz o que a situação significa para a pessoa, e não se o registro é definitivo.** Até
# aqui o selo tinha dois tons, provisório e registrado, e "Indeferido na convocação" saía em verde
# com sinal de visto, porque o registro dele é definitivo. O ícone segue a mesma leitura: o relógio
# continua sendo só do provisório, e o visto, só do que foi favorável.
FAVORAVEL = "favoravel"
PEDE_ACAO = "pede-acao"
ANDAMENTO = "andamento"
CONTRARIA = "contraria"
NEUTRA = "neutra"

TOM = {
    CONVOCADO: ANDAMENTO,  # e `PEDE_ACAO` enquanto a vez for da pessoa: ver `Situacao.tom`
    ELIMINADO: CONTRARIA,
    AGUARDANDO_CHAMADA: ANDAMENTO,
    AGUARDANDO_DEFINITIVO: ANDAMENTO,
    NAO_CLASSIFICADO: NEUTRA,
    INSCRICAO_ENVIADA: ANDAMENTO,
    INSCRICAO_RECEBIDA: ANDAMENTO,
    INSCRICAO_ACEITA_PRELIMINAR: ANDAMENTO,
    INSCRICAO_NAO_ACEITA_PRELIMINAR: CONTRARIA,
    INSCRICAO_ACEITA: FAVORAVEL,
    INSCRICAO_NAO_ACEITA: CONTRARIA,
    PASSO_PENDENTE: PEDE_ACAO,
    PASSO_AGUARDA_COMISSAO: ANDAMENTO,
    PASSO_AGUARDA_RESULTADO: ANDAMENTO,
    EDITAL_CANCELADO: NEUTRA,
    INSCRICAO_SEM_EFEITO: NEUTRA,
    # A renúncia é escolha da pessoa, e não perda (`portal/situacao_da_renuncia.py`).
    "RENUNCIA_CONFIRMADA": NEUTRA,
    "RENUNCIA_REGISTRADA": NEUTRA,
    f"DESFECHO_{convocacao_nomes.ACEITE}": FAVORAVEL,
    f"DESFECHO_{convocacao_nomes.REGULARIZACAO}": FAVORAVEL,
    f"DESFECHO_{convocacao_nomes.INDEFERIMENTO}": CONTRARIA,
    f"DESFECHO_{convocacao_nomes.DESISTENCIA_EXPRESSA}": NEUTRA,
    f"DESFECHO_{convocacao_nomes.NAO_ATENDIMENTO}": CONTRARIA,
    f"DESFECHO_{convocacao_nomes.INERCIA}": CONTRARIA,
    f"DESFECHO_{convocacao_nomes.RECLASSIFICACAO}": NEUTRA,
}
ICONE_DO_TOM = {FAVORAVEL: "confirmado", CONTRARIA: "contrario"}

# O que o ato diz da inscrição, já traduzido pela view (148): a função pura não lê o vocabulário
# do ato, que é o do deferimento — e a varredura do requerimento (UX-058) lê este arquivo.
RECEBIDA_NO_ATO = "RECEBIDA"
ACEITA_NO_ATO = "ACEITA"
NAO_ACEITA_NO_ATO = "NAO_ACEITA"

# As frases dos degraus das inscrições (148). Uma vez, para a tela e para os testes.
RECEBIDA_NAO_E_ACEITA = (
    "Recebida quer dizer que a inscrição chegou dentro do prazo, e não que já foi aceita."
)
PRELIMINAR_DA_ANALISE_PODE_MUDAR = "Este resultado é preliminar e pode mudar em razão de recurso."
VER_O_ATO = "Ver a relação publicada"

# --- As frases de consequência: estas duas, e nenhuma outra (FR-1177) --------------------------
# **Nenhuma promete perda.** A primeira não diz que haverá chamada; a segunda não diz que a pessoa
# perde a convocação, porque o não atendimento só existe quando alguém o registra (FR-274) — e por
# isso ela só aparece no estado em que é verdadeira: comunicação enviada, vencimento registrado,
# prazo correndo **e providência pendente** (154, FR-6209): a quem já fez tudo, ela só assustava.
NOVAS_CHAMADAS = "Novas chamadas, se houver, serão publicadas conforme o Edital."
NAO_ATENDIMENTO_PODE_SER_REGISTRADO = (
    "Se você não atender no prazo, a comissão poderá registrar o não atendimento desta convocação."
)
# **No lugar da primeira, com o Processo em estado final** (225, FR-12753): o GPS recusa toda
# convocação dele (`ensure_processo_accepts_changes`), qualquer que seja a validade.
SEM_NOVAS_CHAMADAS = "Este processo seletivo terminou, e não há mais novas chamadas."
CONSEQUENCIAS = (NOVAS_CHAMADAS, NAO_ATENDIMENTO_PODE_SER_REGISTRADO)

# **A consequência da ausência no passo da Etapa restrita** (171, FR-7304), que o Edital declara em
# forma estruturada (`164`, o efeito da ausência): é o caso "vem do Edital" da FR-1177 da `063`, e
# não uma terceira frase neutra. Nenhuma diz "perde": a retirada mantém a ampla.
CONSEQUENCIA_DA_AUSENCIA = {
    efeito.RETIRA_DA_RESERVA: (
        "Se você não participar, deixa de concorrer pela reserva de vagas e continua concorrendo "
        "pela ampla concorrência."
    ),
    efeito.ELIMINA: "Se você não participar, é eliminado desta seleção.",
}
# As frases do passo (171, `contracts/frases.md`). Nenhuma nomeia o procedimento: a Etapa restrita
# pode ser a verificação da autodeclaração ou a perícia de pessoa com deficiência (D-001), e quem
# a nomeia é o Edital, pelo nome publicado.
COMISSAO_INFORMA = "A comissão vai informar o dia, a hora e como participar."
COMISSAO_INFORMA_QUANDO = "A comissão vai informar quando e como participar."
RESULTADO_APARECE_AQUI = (
    "O resultado desta etapa aparece neste acompanhamento quando for publicado."
)
VER_O_EDITAL = "Ver o Edital vigente"
VIDEO_OU_AO_VIVO = (
    "Você pode gravar um vídeo curto ou fazer a entrevista ao vivo. As duas formas valem igual."
)
QUER_CONVERSAR_AO_VIVO = "A comissão quer conversar com você ao vivo. Isso não é reprovação."
# **O rótulo diz o que a pessoa encontra ao chegar** (174, FR-7858): "Ver como funciona" não dizia
# para onde levava, e a primeira tela do outro lado é justamente a escolha entre as duas formas.
ESCOLHER_VIDEO_OU_AO_VIVO = "Escolher entre vídeo e entrevista ao vivo"

VER_O_COMPROVANTE = "Ver o comprovante"

NADA_POR_ENQUANTO = "Nada por enquanto."
RESULTADO_CONFORME_O_EDITAL = "Nada por enquanto. O resultado será publicado conforme o Edital."
# **Sem "por enquanto" quando o Edital já terminou** (achado de 16/12/2026): "por enquanto" promete
# que algo ainda vem, e com o Edital cancelado ou encerrado a tela não o promete mais.
NADA_A_FAZER = "Nada a fazer."
SELECAO_NAO_CONTINUA = "Com o Edital cancelado, esta seleção não continua."
A_SELECAO_CONTINUA = "Isso ainda não é a classificação: a seleção continua conforme o Edital."
MAIS_DE_UMA_LISTA = "Você concorre em mais de uma lista, e cada lista tem a sua classificação."
PRELIMINAR_PODE_MUDAR = "Este resultado é preliminar e pode mudar no resultado definitivo."
# **Uma frase só para o prazo que não começou** (118, FR-3749), a mesma nas duas telas.
PRAZO_NAO_INICIADO = obrigacoes_da_convocacao.PRAZO_NAO_INICIADO

# Os rótulos dos links que só navegam (118, FR-3730). **Nenhum começa por "Enviar"** (D-004): o
# clique leva à convocação, e não envia nada; o rótulo diz o que se vê ao chegar.
VER_O_QUE_ENVIOU = "Ver o que você enviou nesta convocação"
VER_COMO_FICOU = "Ver como ficou a convocação"
VER_E_CORRIGIR = "Ver e corrigir os documentos pendentes"
VER_O_QUE_FALTA = "Ver o que falta na convocação"
VER_A_CONVOCACAO = "Ver a convocação"
VER_COMO_ATENDER = "Ver como atender"
VER_O_TRECHO = "Ver o que o Edital diz"
VER_A_RENUNCIA = "Ver a renúncia e o comprovante"
CONFERIR_O_ENVIADO = da_pagina.CONFERIR_O_REQUERIMENTO


@dataclass(frozen=True)
class Linha:
    """Uma linha do porquê: o ato, dito pela lista e pela etapa a que pertence (FR-1173)."""

    texto: str
    link: str = ""
    link_rotulo: str = ""
    # O fundamento do ato, que o template recolhe sob a frase simples (156, FR-6400): só a linha
    # do desfecho o tem.
    fundamento: str = ""
    rotulo_do_fundamento: str = ""


@dataclass(frozen=True)
class Acao:
    """O que fazer. `principal` nunca falta: "Nada por enquanto." é resposta (FR-1178)."""

    principal: str
    link: str = ""
    link_rotulo: str = ""
    prazo: object = None
    aviso_de_prazo: str = ""
    consequencia: str = ""
    canal: str = ""
    reserva: str = ""
    recurso: tuple = ()
    # **Abaixo da ação principal, e nunca no lugar dela** (118, FR-3731): o Requerimento enviado,
    # com documento na chamada.
    secundaria: str = ""
    secundaria_link: str = ""
    secundaria_rotulo: str = ""
    # A frase de conclusão e a do opcional, depois de "Nada por enquanto." (FR-3728).
    conclusao: str = ""
    opcional: str = ""
    # A linha estritamente informativa do Requerimento não enviado, sem link (FR-3732, D-019).
    informativo: str = ""
    # O que o registro do resultado não é (FR-3750).
    aceite: str = ""


@dataclass(frozen=True)
class Situacao:
    codigo: str
    rotulo: str
    provisoria: bool
    porque: tuple = field(default_factory=tuple)
    o_que_fazer: Acao = None
    # "até {data} às {hora}", só no passo com o vídeo disponível e período com fim (174, FR-7857).
    # O template o põe em linha própria, antes do porquê: no meio da frase principal, a data que
    # decide tudo ficava enterrada.
    prazo_do_passo: str = ""
    # A convocação espera algo da pessoa, pela mesma leitura da página dela (214).
    vez_da_pessoa: bool = False

    @property
    def tom(self):
        """A cor do selo. Código sem tom declarado sai neutro, e a suíte o acusa."""
        if self.codigo == CONVOCADO and self.vez_da_pessoa:
            return PEDE_ACAO
        tom = TOM.get(self.codigo, NEUTRA)
        # O que esperava e não espera mais (Edital encerrado, validade vencida) não está em curso.
        if tom == ANDAMENTO and not self.provisoria:
            return NEUTRA
        return tom

    @property
    def icone(self):
        """O relógio é só do provisório (UX-155): a distinção sobrevive ao preto e branco."""
        return "relogio" if self.provisoria else ICONE_DO_TOM.get(self.tom, "encerrado")


def ordenar_cartoes(cartoes, perfil):
    """Os cartões na ordem do certame: o marco, e dentro dele a ordem das listas do Perfil (D-006).

    A ordem das listas é a da página pública do Edital (`062`): ampla concorrência primeiro, depois
    as Modalidades na ordem em que o Perfil as declara.
    """
    ordem_das_listas = {
        str(modalidade.get("id")): i
        for i, modalidade in enumerate((perfil or {}).get("competitionModalities") or [])
    }
    return sorted(
        cartoes,
        key=lambda cartao: (
            cartao["marco_codigo"],
            cartao["marco"],
            _chave_da_lista(cartao, ordem_das_listas),
        ),
    )


def situacao_da_inscricao(
    *,
    inscricao,
    perfil,
    cartoes,
    resultados_das_etapas,
    convocacao,
    desfecho,
    estado,
    requerimento,
    recorriveis,
    recursos,
    politica_do_requerimento=None,
    obrigacoes=None,
    atendimento=None,
    inscricao_publicada=None,
    passos=(),
    desfecho_do_edital=None,
    validade=None,
    processo_final=False,
    suspensao_das_inscricoes=None,
    renuncia=None,
    sem_efeito="",
    pode_cancelar=False,
):
    """A situação, pela primeira regra da precedência que se aplica (D-002), lida depois à luz do
    desfecho do Edital (`_no_desfecho_do_edital`).

    `desfecho_do_edital` é o `Desfecho` da `047` que a view já leu para o Cronograma, ou `None`.
    Sem ele, nada aqui muda. `validade` é a `Leitura` da `187`, que só o Edital encerrado traz.
    `processo_final` diz que o Processo foi encerrado ou cancelado, e nele nada mais se convoca.
    `pode_cancelar` é a resposta do próprio cancelamento (190), que a suspensão não dispensa.
    `sem_efeito` é a frase da decisão sobre o CPF que tirou o efeito desta inscrição (182).
    """
    # **O passo da Etapa restrita não é pendência num Edital que terminou.** "Falta um passo seu" e
    # "a comissão vai informar o dia" anunciam o que o cancelamento interrompeu, e o encerramento
    # não deixa por cumprir; a pessoa cai no degrau de baixo, que diz o que de fato existe.
    if _do_edital(desfecho_do_edital):
        passos = ()
    situacao = _no_desfecho_do_edital(
        _pela_precedencia(
            inscricao=inscricao,
            perfil=perfil,
            cartoes=cartoes,
            resultados_das_etapas=resultados_das_etapas,
            convocacao=convocacao,
            desfecho=desfecho,
            estado=estado,
            requerimento=requerimento,
            recorriveis=recorriveis,
            recursos=recursos,
            politica_do_requerimento=politica_do_requerimento,
            obrigacoes=obrigacoes,
            atendimento=atendimento,
            inscricao_publicada=inscricao_publicada,
            passos=passos,
            renuncia=renuncia,
        ),
        desfecho_do_edital,
        validade,
        processo_final,
    )
    if sem_efeito and situacao.provisoria and situacao.codigo != CONVOCADO:
        return _sem_efeito(situacao, sem_efeito)
    return _nas_inscricoes_suspensas(
        situacao, inscricao, suspensao_das_inscricoes, desfecho_do_edital, pode_cancelar
    )


def _sem_efeito(situacao, frase):
    """Nada mais vem para esta inscrição: a decisão é a situação, e o que já houve fica no porquê.

    **Só no lugar do que era provisório.** O fato registrado (eliminação, desfecho da convocação)
    continua dito, e a convocação em aberto também, porque só a comissão a encerra.
    """
    return _situacao(
        INSCRICAO_SEM_EFEITO,
        porque=(Linha(f"{frase}."), *_sem_futuro(situacao.porque)),
        acao=Acao(NADA_A_FAZER),
    )


def _nas_inscricoes_suspensas(
    situacao, inscricao, suspensao, desfecho_do_edital, pode_cancelar=False
):
    """A inscrição enviada num Edital com as inscrições suspensas (194, FR-9634, FR-9655).

    **O fato da pessoa não muda** — a inscrição continua enviada —, e o porquê ganha a linha da
    suspensão, com o caminho para desistir: a titular pode cancelar durante a suspensão (`Q-SUS-6`
    da 194). Só onde se espera resultado, e nunca por cima do desfecho do Edital, que vence.

    **O caminho só aparece quando o cancelamento o aceitaria**: o término publicado que passa com a
    suspensão aberta fecha também o cancelamento, e o link levava a uma recusa.
    """
    if suspensao is None or _do_edital(desfecho_do_edital):
        return situacao
    if situacao.codigo not in ESPERAM_RESULTADO:
        return situacao
    fato = f"As inscrições estão suspensas desde {_data(suspensao.desde)}. A sua continua enviada"
    linha = (
        Linha(
            f"{fato}; se quiser desistir, você pode cancelá-la.",
            link=reverse("portal:cancelar-inscricao", args=[inscricao.id]),
            link_rotulo="Cancelar esta inscrição",
        )
        if pode_cancelar
        else Linha(f"{fato}.")
    )
    return replace(situacao, porque=(*situacao.porque, linha))


# --- O desfecho do Edital (achado de 16/12/2026) ------------------------------------------------
# Os degraus que esperam resultado: a inscrição sem resultado, ou só com o ato das inscrições.
ESPERAM_RESULTADO = frozenset(
    {INSCRICAO_ENVIADA, INSCRICAO_RECEBIDA, INSCRICAO_ACEITA_PRELIMINAR, INSCRICAO_ACEITA}
)
# **O que o encerramento alcança**: os mesmos degraus, e os dois resultados preliminares — o da
# classificação e o da análise das inscrições, aceita ou não. Uma relação final que não vem mais não
# "pode mudar" nada (achado do code review do #616: o não aceito no preliminar ficava provisório).
# O não aceito fica fora de `ESPERAM_RESULTADO` porque já é fato: o cancelado não o troca por
# "Edital cancelado", e o leva pelo ramo de quem tem fato.
MUDAM_NO_ENCERRADO = frozenset(
    {*ESPERAM_RESULTADO, INSCRICAO_NAO_ACEITA_PRELIMINAR, AGUARDANDO_DEFINITIVO}
)
# As linhas do porquê que falam do que ainda vem, e nenhuma outra.
FRASES_DE_FUTURO = frozenset({PRELIMINAR_PODE_MUDAR, PRELIMINAR_DA_ANALISE_PODE_MUDAR})
EDITAL_CANCELADO_EM = "O Edital foi cancelado"
EDITAL_ENCERRADO_EM = "O Edital foi encerrado"


def _do_edital(desfecho_do_edital):
    """Só o desfecho do **próprio** Edital conta (047, `Desfecho.do_edital`).

    O do Processo é dito como fato na página pública, e não muda a situação das inscrições: é a
    mesma regra do recebimento e do Cronograma.
    """
    return desfecho_do_edital is not None and desfecho_do_edital.do_edital


def _linha_do_desfecho_do_edital(desfecho_do_edital, cancelado):
    """A data é a do ato imutável, e sem ela a frase sai sem data (047, `FR-760`, `FR-775`)."""
    frase = EDITAL_CANCELADO_EM if cancelado else EDITAL_ENCERRADO_EM
    if desfecho_do_edital.em is None:
        return Linha(f"{frase}.")
    return Linha(f"{frase} em {_data(desfecho_do_edital.em)}.")


def _sem_novas_chamadas(situacao, linha):
    """O suplente que não pode mais ser chamado: o rótulo fica, e a promessa sai."""
    return replace(
        situacao,
        provisoria=False,
        porque=(*situacao.porque, linha),
        o_que_fazer=_acao_sem_futuro(situacao.o_que_fazer),
    )


def _aguardando_no_encerrado(situacao, desfecho_do_edital, validade):
    """O suplente do Edital encerrado: por que ainda aguarda, e até quando (225, FR-12753).

    O rótulo é o da decisão de 16/12: encerrar não impede novas chamadas dentro da validade. O que
    faltava era a tela dizer isso. **Expirada a validade, sai a promessa de novas chamadas**, porque
    o GPS as recusa (187, FR-8922). Sem validade estruturada, só o encerramento é dito: o portal não
    afirma o que o GPS não sabe.
    """
    from processo_seletivo.divulgacao.application.validade import frase_publica
    from processo_seletivo.divulgacao.domain import validade as conta

    linha = _linha_do_desfecho_do_edital(desfecho_do_edital, cancelado=False)
    condicao = validade.condicao if validade is not None else conta.NAO_ESTRUTURADA
    if condicao == conta.EXPIRADA:
        return _sem_novas_chamadas(
            situacao,
            Linha(
                f"{linha.texto} A validade deste processo seletivo terminou em "
                f"{validade.situacao.termino:%d/%m/%Y}, e não há mais novas chamadas."
            ),
        )
    if condicao == conta.VIGENTE:
        linha = Linha(
            f"{linha.texto} Você ainda pode ser chamado até "
            f"{validade.situacao.termino:%d/%m/%Y}, quando termina a validade deste processo "
            "seletivo."
        )
    elif condicao != conta.NAO_ESTRUTURADA:
        linha = Linha(
            f"{linha.texto} Você ainda pode ser chamado enquanto durar a validade deste processo "
            f"seletivo. {frase_publica(validade)}."
        )
    return replace(situacao, porque=(*situacao.porque, linha))


def _sem_futuro(porque):
    """O porquê sem as frases que anunciam o que ainda vem: o fato continua, a promessa sai."""
    sufixo = f" {A_SELECAO_CONTINUA}"
    return tuple(
        replace(linha, texto=linha.texto.removesuffix(sufixo))
        for linha in porque
        if linha.texto not in FRASES_DE_FUTURO
    )


def _acao_sem_futuro(acao):
    """A ação sem o que viria: "Nada a fazer.", sem consequência, canal nem cadastro reserva.

    O que não é promessa fica: o recurso com prazo aberto (a interposição continua aceita), o
    caminho ao Requerimento enviado, a frase do aceite e a linha informativa.
    """
    principal = acao.principal
    if principal in (NADA_POR_ENQUANTO, RESULTADO_CONFORME_O_EDITAL):
        principal = NADA_A_FAZER
    return replace(acao, principal=principal, consequencia="", canal="", reserva="")


def _no_desfecho_do_edital(situacao, desfecho_do_edital, validade=None, processo_final=False):
    """A situação de um Edital cancelado ou encerrado: o fato da pessoa fica, a promessa sai.

    Decisão do usuário de 16/12/2026, sobre o achado do acompanhamento que dizia *"O resultado será
    publicado conforme o Edital"* depois do cancelamento:

    - **cancelado, sem fato registrado** (a inscrição enviada, recebida ou aceita): a situação passa
      a ser *"Edital cancelado"*, registrada, e o envio continua no porquê;
    - **cancelado, com fato** (classificação, eliminação, desfecho da convocação): o rótulo fica, o
      porquê ganha a linha do cancelamento, e saem as frases do que viria — novas chamadas, canal,
      cadastro reserva, "pode mudar no definitivo";
    - **a convocação aberta fica como está**, com prazo e ação, mais a linha do cancelamento: o
      sistema ainda aceita o desfecho dela (só o Processo em estado final o recusa), e tirar o
      prazo de quem foi chamado seria afirmar o que nenhum ato decidiu;
    - **encerrado** muda só onde se esperava resultado (as inscrições e os preliminares). O
      encerramento é o fim regular, e as chamadas do cadastro reserva continuam possíveis dentro da
      validade (`187`): a convocação fica como hoje, e "Aguardando chamada" mantém o rótulo e ganha
      o porquê (225, FR-12753).

    **Leitura, e sem consulta**: o desfecho chega pronto, o mesmo que a view já passa ao Cronograma.
    """
    if not _do_edital(desfecho_do_edital):
        if processo_final and situacao.codigo == AGUARDANDO_CHAMADA:
            return _sem_novas_chamadas(situacao, Linha(SEM_NOVAS_CHAMADAS))
        return situacao
    from processo_seletivo.processos.application.selectors import CANCELADO

    cancelado = desfecho_do_edital.operacao == CANCELADO
    linha = _linha_do_desfecho_do_edital(desfecho_do_edital, cancelado)
    if situacao.codigo == CONVOCADO:
        if not cancelado:
            return situacao
        return replace(situacao, porque=(*situacao.porque, linha))
    if not cancelado and situacao.codigo == AGUARDANDO_CHAMADA:
        if processo_final:
            return _sem_novas_chamadas(situacao, Linha(f"{linha.texto} {SEM_NOVAS_CHAMADAS}"))
        return _aguardando_no_encerrado(situacao, desfecho_do_edital, validade)
    if not cancelado and situacao.codigo not in MUDAM_NO_ENCERRADO:
        return situacao
    porque = _sem_futuro(situacao.porque)
    if cancelado and situacao.codigo in ESPERAM_RESULTADO:
        return _situacao(
            EDITAL_CANCELADO,
            porque=(linha, *porque),
            acao=Acao(
                f"{NADA_A_FAZER} {SELECAO_NAO_CONTINUA}",
                recurso=situacao.o_que_fazer.recurso,
            ),
        )
    return replace(
        situacao,
        provisoria=False,
        porque=(*porque, linha),
        o_que_fazer=_acao_sem_futuro(situacao.o_que_fazer),
    )


def _pela_precedencia(
    *,
    inscricao,
    perfil,
    cartoes,
    resultados_das_etapas,
    convocacao,
    desfecho,
    estado,
    requerimento,
    recorriveis,
    recursos,
    politica_do_requerimento,
    obrigacoes,
    atendimento,
    inscricao_publicada,
    passos,
    renuncia=None,
):
    """A situação, pela primeira regra da precedência que se aplica (D-002).

    0. a renúncia da própria pessoa à vaga, enquanto valer (208, FR-11235);
    1. desfecho da convocação vigente;
    2. convocação vigente sem desfecho;
    3. Resultado de Etapa visível que eliminou;
    3a. o passo que falta numa Etapa restrita (171, FR-7303), já derivado em `passos`;
    4. classificação em ao menos uma publicação definitiva;
    5. classificação só em publicações preliminares;
    6. sem posição em todas as listas;
    7. nada divulgado.

    Cada degrau é um ato mais recente no certame que o seguinte. A convocação vem antes da
    eliminação porque a convocação *para regularizar* existe justamente depois de um indeferimento.

    **Não recebe relógio.** O que depende do instante — o prazo da convocação ter começado ou
    terminado — chega já derivado em `estado`, pela mesma função que a tela da convocação usa
    (`estado_de`, da `019`): duas contas do mesmo prazo discordariam na fronteira.

    **As obrigações da convocação chegam prontas** (118): a projeção de `portal/obrigacoes.py`,
    quando a chamada pede documento, e a `Disponibilidade` do Requerimento, de onde sai a linha
    informativa da chamada sem documento. As duas são puras, e a view já as leu.
    """
    recurso = _recurso(recorriveis, cartoes)
    em_analise = _recursos_em_analise(recursos)

    if convocacao is not None and renuncia is not None:
        # **Antes do desfecho e do prazo**: é a resposta da pessoa, e tudo o que os degraus de baixo
        # pediriam a ela já não se pede. Chega pronta de `portal/situacao_da_renuncia.py`.
        return _situacao(
            renuncia.codigo,
            renuncia.rotulo,
            porque=(
                Linha(renuncia.frase),
                _linha_da_convocacao(convocacao, perfil, cartoes),
                *em_analise,
            ),
            acao=Acao(
                principal=NADA_A_FAZER,
                link=reverse("portal:renuncia", args=[inscricao.id]),
                link_rotulo=VER_A_RENUNCIA,
                recurso=recurso,
            ),
        )

    if convocacao is not None and desfecho is not None:
        return _situacao(
            f"DESFECHO_{desfecho.especie}",
            DESFECHOS.get(desfecho.especie, desfecho.get_especie_display()),
            porque=(
                # **Duas camadas** (FR-1172, revista pela `156`): a frase simples da espécie, e o
                # fundamento gravado recolhido sob ela, palavra por palavra (FR-6400, FR-6401).
                Linha(
                    frases_do_desfecho.do_desfecho(desfecho, convocacao),
                    fundamento=frases_do_desfecho.fundamento_do_registro(desfecho),
                    rotulo_do_fundamento=frases_do_desfecho.FUNDAMENTO_DO_REGISTRO,
                ),
                _linha_da_convocacao(convocacao, perfil, cartoes),
                *em_analise,
            ),
            acao=_acao_do_desfecho(
                inscricao,
                requerimento,
                recurso,
                desfecho,
                politica_do_requerimento,
                obrigacoes,
                atendimento,
            ),
        )

    if convocacao is not None:
        return _situacao(
            CONVOCADO,
            porque=(
                _linha_da_convocacao(convocacao, perfil, cartoes),
                # O passo pendente entra como linha: a convocação tem prazo próprio e continua a
                # situação (171, FR-7303, D-003).
                *(_linha_de_outro_passo(passo) for passo in passos),
                *em_analise,
            ),
            acao=(
                _acao_das_obrigacoes(inscricao, convocacao, obrigacoes, atendimento, recurso)
                if obrigacoes is not None
                else _acao_da_convocacao(inscricao, convocacao, estado, atendimento, recurso)
            ),
            vez_da_pessoa=atendimento.vez_da_pessoa,
        )

    # **A retirada da reserva não é eliminação** (164, FR-7024, UX-742): quem a recebeu continua na
    # ampla, e o degrau dele é o da classificação. A linha que a explica entra no "porquê" de todo
    # degrau abaixo deste, junto dos recursos em análise.
    eliminacoes = [
        etapa
        for etapa in resultados_das_etapas
        if not etapa["habilitada"] and not etapa.get("retirada")
    ]
    em_analise = [
        *(_linha_da_retirada(etapa) for etapa in resultados_das_etapas if etapa.get("retirada")),
        *em_analise,
    ]
    nao_aceita = _nao_aceita_na_analise(eliminacoes, inscricao_publicada, em_analise, recurso)
    if nao_aceita is not None:
        return nao_aceita
    if eliminacoes:
        return _situacao(
            ELIMINADO,
            porque=(
                *(
                    Linha(
                        f"Você foi eliminado na etapa {etapa['etapa']}."
                        + (f" {_frase(etapa['motivo'])}" if etapa.get("motivo") else "")
                    )
                    for etapa in eliminacoes
                ),
                *em_analise,
            ),
            acao=Acao(NADA_POR_ENQUANTO, recurso=recurso),
        )

    if passos:
        return _situacao_do_passo(inscricao, passos, em_analise, recurso)

    classificadas = [cartao for cartao in cartoes if cartao["classificada"]]
    if classificadas:
        definitiva = any(_definitiva(cartao) for cartao in classificadas)
        porque = [_linha_do_cartao(cartao) for cartao in cartoes]
        if len({str(cartao["lista_id"]) for cartao in cartoes}) > 1:
            porque.append(Linha(MAIS_DE_UMA_LISTA))
        if not definitiva:
            porque.append(Linha(PRELIMINAR_PODE_MUDAR))
            return _situacao(
                AGUARDANDO_DEFINITIVO,
                porque=(*porque, *em_analise),
                acao=Acao(NADA_POR_ENQUANTO, recurso=recurso),
            )
        return _situacao(
            AGUARDANDO_CHAMADA,
            porque=(*porque, *em_analise),
            acao=Acao(
                NADA_POR_ENQUANTO,
                consequencia=NOVAS_CHAMADAS,
                canal=frase_do_canal(perfil),
                reserva=frase_da_reserva(perfil),
                recurso=recurso,
            ),
        )

    if cartoes:
        return _situacao(
            NAO_CLASSIFICADO,
            porque=(*(_linha_do_cartao(cartao) for cartao in cartoes), *em_analise),
            acao=Acao(NADA_POR_ENQUANTO, recurso=recurso),
        )

    enviada = (
        (Linha(f"Inscrição enviada em {_data_e_hora(inscricao.submitted_at)}."),)
        if inscricao.submitted_at
        else ()
    )
    publicada = _publicada(inscricao_publicada, enviada, em_analise, recurso)
    if publicada is not None:
        return publicada
    return _situacao(
        INSCRICAO_ENVIADA,
        porque=(*enviada, *em_analise),
        acao=Acao(RESULTADO_CONFORME_O_EDITAL, recurso=recurso),
    )


def _periodo(passo) -> str:
    if passo.inicio and passo.fim:
        return f"de {_data(passo.inicio)} a {_data(passo.fim)}"
    if passo.fim:
        return f"até {_data(passo.fim)}"
    return ""


def _linha_de_outro_passo(passo):
    """O passo que não é a situação: na convocação, ou o segundo de dois (FR-7303, FR-7309)."""
    periodo = _periodo(passo)
    return Linha(
        f"Também falta um passo seu: {passo.etapa}" + (f", {periodo}." if periodo else ".")
    )


def _quando(passo):
    """O quando do passo pendente: antes do período, durante ele, ou sem período."""
    if passo.inicio is None and passo.fim is None:
        return COMISSAO_INFORMA_QUANDO
    if not passo.comecou:
        quando = (
            f"Acontece {_periodo(passo)}." if passo.fim else f"Começa em {_data(passo.inicio)}."
        )
        return f"{quando} {COMISSAO_INFORMA}"
    if passo.fim is not None:
        return f"Está acontecendo até {_data(passo.fim)}. {COMISSAO_INFORMA}"
    return COMISSAO_INFORMA


def _situacao_do_passo(inscricao, passos, em_analise, recurso):
    """O degrau do passo (171, FR-7304, FR-7306, FR-7312): o primeiro é a situação, e os outros
    viram linha.

    Sem relógio, como o resto do módulo: o estado e o "já começou" chegam derivados em `passos`
    (`portal/passo_da_etapa.py`).
    """
    from processo_seletivo.portal import passo_da_etapa as p
    from processo_seletivo.verificacao.application import disponibilidade as video

    passo, *outros = passos
    porque = [
        Linha(
            f"Você se inscreveu em {passo.modalidade}, e quem se inscreve nela passa também por "
            f"esta etapa: {passo.etapa}."
            if passo.modalidade
            else f"Quem se inscreveu na sua lista passa também por esta etapa: {passo.etapa}."
        ),
        *(_linha_de_outro_passo(outro) for outro in outros),
        *em_analise,
    ]
    edital = reverse("portal:selecao", args=[inscricao.edital_id])
    no_edital = {
        "secundaria": f"No Edital, veja a etapa {passo.etapa}.",
        "secundaria_link": edital,
        "secundaria_rotulo": VER_O_EDITAL,
    }
    estado_do_video = getattr(passo.video, "estado", None)
    if passo.estado == p.AGUARDA_RESULTADO:
        if estado_do_video in (video.RECEBIDO, video.EM_ANALISE):
            principal = (
                f"Seu vídeo chegou em {_data(passo.video.video.recebido_em)}. "
                "A comissão ainda não o abriu."
                if estado_do_video == video.RECEBIDO
                else "A comissão está analisando o seu vídeo."
            )
            return _situacao(
                PASSO_AGUARDA_RESULTADO,
                porque=porque,
                acao=Acao(
                    f"{principal} {RESULTADO_APARECE_AQUI}",
                    link=reverse(
                        "portal:verificacao-comprovante", args=[inscricao.id, passo.etapa_id]
                    ),
                    link_rotulo=VER_O_COMPROVANTE,
                    recurso=recurso,
                ),
            )
        return _situacao(
            PASSO_AGUARDA_RESULTADO,
            porque=porque,
            acao=Acao(RESULTADO_APARECE_AQUI, recurso=recurso),
        )
    if passo.estado == p.AGUARDA_COMISSAO:
        return _situacao(
            PASSO_AGUARDA_COMISSAO,
            porque=porque,
            acao=Acao(
                f"O período desta etapa terminou em {_data(passo.fim)}. Aguarde a comissão: "
                "o resultado aparece neste acompanhamento quando for publicado.",
                recurso=recurso,
                **no_edital,
            ),
        )
    consequencia = CONSEQUENCIA_DA_AUSENCIA.get(passo.efeito_da_ausencia, "")
    if estado_do_video == video.PODE_GRAVAR:
        return _situacao(
            PASSO_PENDENTE,
            porque=porque,
            acao=Acao(
                VIDEO_OU_AO_VIVO,
                link=reverse("portal:verificacao", args=[inscricao.id, passo.etapa_id]),
                link_rotulo=ESCOLHER_VIDEO_OU_AO_VIVO,
                consequencia=consequencia,
                recurso=recurso,
                **no_edital,
            ),
            prazo_do_passo=f"até {_data_e_hora(passo.fim)}." if passo.fim else "",
        )
    principal = (
        f"{QUER_CONVERSAR_AO_VIVO} {COMISSAO_INFORMA}"
        if estado_do_video == video.CONVERSA_AO_VIVO
        else _quando(passo)
    )
    return _situacao(
        PASSO_PENDENTE,
        porque=porque,
        acao=Acao(principal, consequencia=consequencia, recurso=recurso, **no_edital),
    )


def _nao_aceita_na_analise(eliminacoes, publicada, em_analise, recurso):
    """A inscrição que a análise das inscrições não aceitou — antes do degrau "Eliminado" (148).

    Só quando a eliminação é **da Etapa que o ato publicou**: eliminação numa Etapa posterior
    continua sendo "Eliminado", com a frase de sempre. O motivo detalhado é o parecer de quem
    analisou, que a seção da Etapa, logo abaixo, mostra enquanto o prazo corre (036); o topo não
    repete o motivo da consolidação, que só diria o rótulo da decisão.
    """
    if not publicada or not publicada.get("etapa_id"):
        return None
    da_analise = [e for e in eliminacoes if str(e.get("etapa_id")) == publicada["etapa_id"]]
    if not da_analise:
        return None
    preliminar = publicada["natureza"] == "PRELIMINAR"
    quando = _data(publicada["publicado_em"])
    if preliminar:
        texto = (
            f"Sua inscrição não foi aceita na análise das inscrições ({da_analise[0]['etapa']}), "
            f"no resultado preliminar publicado em {quando}."
        )
    else:
        texto = (
            f"Sua inscrição não está na relação final das inscrições aceitas, publicada em "
            f"{quando}. A análise das inscrições ({da_analise[0]['etapa']}) não a aceitou."
        )
    porque = [
        Linha(texto, publicada.get("link", ""), VER_O_ATO if publicada.get("link") else ""),
        Linha("O que faltou está na fundamentação da etapa, logo abaixo."),
    ]
    if preliminar:
        porque.append(Linha(PRELIMINAR_DA_ANALISE_PODE_MUDAR))
    return _situacao(
        INSCRICAO_NAO_ACEITA_PRELIMINAR if preliminar else INSCRICAO_NAO_ACEITA,
        porque=(*porque, *em_analise),
        acao=Acao(NADA_POR_ENQUANTO, recurso=recurso),
    )


def _publicada(publicada, enviada, em_analise, recurso):
    """Recebida, aceita no preliminar ou aceita em definitivo — quando nada depois disso existe."""
    if not publicada:
        return None
    quando = _data(publicada["publicado_em"])
    link = publicada.get("link", "")
    rotulo = VER_O_ATO if link else ""
    if publicada["situacao"] == RECEBIDA_NO_ATO:
        return _situacao(
            INSCRICAO_RECEBIDA,
            porque=(
                *enviada,
                Linha(
                    f"Sua inscrição consta na relação de inscrições recebidas, publicada em "
                    f"{quando}.",
                    link,
                    rotulo,
                ),
                Linha(RECEBIDA_NAO_E_ACEITA),
                *em_analise,
            ),
            acao=Acao(RESULTADO_CONFORME_O_EDITAL, recurso=recurso),
        )
    if publicada["situacao"] != ACEITA_NO_ATO:
        return None
    if publicada["natureza"] == "PRELIMINAR":
        return _situacao(
            INSCRICAO_ACEITA_PRELIMINAR,
            porque=(
                Linha(
                    f"Sua inscrição foi aceita na análise das inscrições, no resultado preliminar "
                    f"publicado em {quando}.",
                    link,
                    rotulo,
                ),
                Linha(PRELIMINAR_DA_ANALISE_PODE_MUDAR),
                *em_analise,
            ),
            acao=Acao(RESULTADO_CONFORME_O_EDITAL, recurso=recurso),
        )
    return _situacao(
        INSCRICAO_ACEITA,
        porque=(
            Linha(
                f"Sua inscrição está na relação final das inscrições aceitas, publicada em "
                f"{quando}. {A_SELECAO_CONTINUA}",
                link,
                rotulo,
            ),
            *em_analise,
        ),
        acao=Acao(RESULTADO_CONFORME_O_EDITAL, recurso=recurso),
    )


def frase_do_canal(perfil):
    """A forma de convocação que o Perfil declara, ou nada (FR-1179).

    **A mesma frase do PDF do Edital** (D-004), para que o Edital e a tela não digam a mesma coisa
    de dois jeitos. Sem declaração, a tela não nomeia canal — prometer e-mail a quem será convocado
    por publicação faria a pessoa esperar uma mensagem que não vem.
    """
    frase = FORMA_DE_CONVOCACAO_POR_EXTENSO.get((perfil or {}).get("callForm"))
    return f"As convocações deste Perfil são feitas {frase}." if frase else ""


def frase_da_reserva(perfil):
    """O cadastro reserva **do Edital**, nunca a pertença da pessoa a ele (FR-1180, L-5).

    Que o Perfil prevê cadastro reserva de até nove pessoas é fato publicado. Que a pessoa está nele
    seria conta sobre a posição — 3 vagas, 9 de reserva, você é o 8º —, e a conta é exatamente o que
    esta tela não faz.
    """
    tipo = (perfil or {}).get("reserveType")
    # O número é o da regra única (162, FR-6945): o publicado no legado, o do corte nos demais.
    cadastro = cadastro_de_reserva.do_perfil(perfil or {})
    limite = cadastro.numero_mostrado()
    if tipo == "LIMITED" and limite:
        pessoas = "pessoa" if limite == 1 else "pessoas"
        if cadastro.com_modalidade and not cadastro.legado:
            return (
                f"O Edital prevê cadastro reserva de até {limite} {pessoas} em cada lista de "
                "concorrência deste Perfil."
            )
        return f"O Edital prevê cadastro reserva de até {limite} {pessoas} para este Perfil."
    if tipo == "LIMITED" and cadastro.por_lista and not cadastro.legado:
        listas = cadastro_de_reserva.frase_das_listas(
            cadastro.por_lista, unidade=lambda n: "pessoa" if n == 1 else "pessoas"
        )
        return f"O Edital prevê cadastro reserva de até {listas} deste Perfil."
    if tipo == "UNLIMITED":
        return "O Edital prevê cadastro reserva para este Perfil, sem limite de pessoas."
    if tipo == "LIMITED":
        return "O Edital prevê cadastro reserva para este Perfil."
    return ""


def nome_da_lista_da_convocacao(convocacao, perfil, cartoes):
    """O nome da lista pela qual a pessoa foi chamada (D-003).

    A convocação não guarda nome: sem lista é a ampla concorrência; com lista, a Modalidade do
    Perfil no conteúdo vigente; e, se uma Retificação a tirou, o nome que o cartão da mesma lista
    congelou.
    """
    if convocacao.lista_id is None:
        return "Ampla concorrência"
    for modalidade in (perfil or {}).get("competitionModalities") or []:
        if str(modalidade.get("id")) == str(convocacao.lista_id):
            return modalidade.get("name") or ""
    for cartao in cartoes:
        if str(cartao["lista_id"]) == str(convocacao.lista_id):
            return cartao["lista"]
    return ""


def _situacao(codigo, rotulo=None, *, porque, acao, prazo_do_passo="", vez_da_pessoa=False):
    return Situacao(
        codigo=codigo,
        rotulo=rotulo or ROTULOS[codigo],
        provisoria=codigo in PROVISORIAS,
        porque=tuple(porque),
        o_que_fazer=acao,
        prazo_do_passo=prazo_do_passo,
        vez_da_pessoa=vez_da_pessoa,
    )


def _acao_do_desfecho(
    inscricao, requerimento, recurso, desfecho, politica, obrigacoes, atendimento
):
    """Nada a fazer — e o que a pessoa mandou continua a um clique.

    **Enviado é estado terminal de leitura** (`FR-406` da `029`): desfechada a chamada, o
    Requerimento enviado continua consultável, como a `059` já mostrava. Os outros estados do
    requerimento não aparecem, porque a política já não oferece o preenchimento (`FR-1098`).

    **Com documento, o link leva à convocação** (118, FR-3730, linha 1), onde está o que a pessoa
    enviou; o Requerimento enviado desce para a linha secundária. Sem documento, como antes, mais a
    linha informativa do Requerimento pedido e não enviado (D-019).
    """
    conferir = reverse("portal:requerimento", args=[inscricao.id])
    # O próximo passo, o mesmo da página da convocação (FR-6410 da `156`; 214, FR-11809).
    aceite = atendimento.proximo_passo_em_texto
    if atendimento.vaga_confirmada:
        # **Leva aos próximos passos** (241, FR-14306): "Nada por enquanto." os calava, e a frase do
        # Edital não tinha link nenhum.
        return Acao(
            da_pagina.NADA_MAIS_POR_AQUI,
            link=reverse("portal:convocacao", args=[inscricao.id]),
            link_rotulo=da_pagina.VER_OS_PROXIMOS_PASSOS,
            recurso=recurso,
            **_requerimento_da_vaga_confirmada(
                requerimento, politica, desfecho, obrigacoes, conferir
            ),
        )
    if obrigacoes is not None:
        return Acao(
            NADA_POR_ENQUANTO,
            link=reverse("portal:convocacao", args=[inscricao.id]),
            link_rotulo=VER_O_QUE_ENVIOU,
            recurso=recurso,
            aceite=aceite,
            **_secundaria(obrigacoes, conferir),
        )
    if requerimento == "conferir":
        return Acao(
            NADA_POR_ENQUANTO,
            link=conferir,
            link_rotulo=CONFERIR_O_ENVIADO,
            recurso=recurso,
            aceite=aceite,
        )
    return Acao(
        NADA_POR_ENQUANTO,
        recurso=recurso,
        aceite=aceite,
        informativo=obrigacoes_da_convocacao.linha_informativa_do_requerimento(
            politica, desfecho=desfecho
        ),
    )


def _requerimento_da_vaga_confirmada(requerimento, politica, desfecho, obrigacoes, conferir):
    """O Requerimento enviado continua a um clique; o que não foi, na linha informativa (D-019)."""
    if obrigacoes is not None:
        return _secundaria(obrigacoes, conferir)
    if requerimento == "conferir":
        return {
            "secundaria": obrigacoes_da_convocacao.REQUERIMENTO_ENVIADO,
            "secundaria_link": conferir,
            "secundaria_rotulo": CONFERIR_O_ENVIADO,
        }
    return {
        "informativo": obrigacoes_da_convocacao.linha_informativa_do_requerimento(
            politica, desfecho=desfecho
        )
    }


def _secundaria(obrigacoes, conferir):
    """O Requerimento enviado como linha secundária, com documento na chamada (FR-3731)."""
    if not obrigacoes.requerimento_enviado:
        return {}
    return {
        "secundaria": obrigacoes_da_convocacao.REQUERIMENTO_ENVIADO,
        "secundaria_link": conferir,
        "secundaria_rotulo": CONFERIR_O_ENVIADO,
    }


def _acao_das_obrigacoes(inscricao, convocacao, obrigacoes, atendimento, recurso):
    """A ação da chamada que pede documento: a tabela da FR-3730 da `118`.

    **O que se lê primeiro é o título da página** (214, FR-11821): a pessoa vem daqui para lá, e a
    ação com outro nome pareceria outra ação.

    **O link principal leva sempre à convocação**, mesmo com o Requerimento enviado ou a preencher
    (D-008): é lá que estão todas as obrigações, e o Requerimento enviado como ação principal era o
    que escondia os documentos sem envio (F1).

    O prazo e a consequência continuam os da `063` (FR-1176, FR-1177), mas só com a chamada aberta:
    encerrada, a frase do fechamento já diz o que houve, e prazo ou consequência ali convidariam a
    um ato que não existe mais.
    """
    destino = reverse("portal:convocacao", args=[inscricao.id])
    secundaria = _secundaria(obrigacoes, reverse("portal:requerimento", args=[inscricao.id]))
    if obrigacoes.encerrada:
        return Acao(
            atendimento.titulo_do_bloco,
            conclusao=obrigacoes.frase_de_estado,
            link=destino,
            link_rotulo=VER_COMO_FICOU,
            recurso=recurso,
            **secundaria,
        )
    prazo, aviso, consequencia = None, "", ""
    if obrigacoes.prazo_nao_iniciado:
        aviso = " ".join(obrigacoes.frase_do_prazo)
    elif convocacao.vencimento is not None:
        prazo = convocacao.vencimento
        # **Só com providência pendente** (154, FR-6209): quem já fez tudo o que a chamada pede não
        # tem o que deixar de atender, e a advertência assustava justamente essa pessoa (achado 20
        # do estudo da jornada final). O prazo fica (FR-6208). A condição é a da página, que também
        # olha o condicional e a orientação (214, FR-11819).
        if atendimento.cabe_a_consequencia:
            consequencia = NAO_ATENDIMENTO_PODE_SER_REGISTRADO
    if obrigacoes.tarefas:
        rotulo = VER_E_CORRIGIR if obrigacoes.totais["a_corrigir"] else VER_O_QUE_FALTA
    else:
        rotulo = VER_A_CONVOCACAO
    return Acao(
        atendimento.titulo_do_bloco,
        link=destino,
        link_rotulo=rotulo,
        prazo=prazo,
        aviso_de_prazo=aviso,
        consequencia=consequencia,
        recurso=recurso,
        conclusao=obrigacoes.frase_de_conclusao or " ".join(atendimento.frases),
        opcional=obrigacoes.frase_do_opcional,
        **secundaria,
    )


def _acao_da_convocacao(inscricao, convocacao, estado, atendimento, recurso):
    """Ação, prazo e consequência da convocação aberta sem documento (FR-1175 a FR-1177).

    **A situação é a da página** (214, FR-11812), e muda o caminho: daqui, o link leva à convocação,
    menos com o Requerimento a preencher, que abre direto. A frase de antes, *"Siga as instruções do
    Edital"*, valia para tudo, inclusive depois do prazo.

    **A consequência só existe com o prazo correndo.** Sem comunicação enviada com sucesso o prazo
    não começou (a `019` ignora o envio com falha), e dizer o que acontece "se você não atender no
    prazo" seria falar de um prazo que não existe. Vencido, a situação continua "Convocado", porque
    nenhum relógio tem competência para desfechar (FR-274).
    """
    destino = reverse("portal:convocacao", args=[inscricao.id])
    prazo, aviso = None, ""
    if atendimento.aberta and atendimento.situacao != da_pagina.NADA_A_FAZER:
        if estado == convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO:
            from processo_seletivo.convocacao.application.selectors import canal_de

            # A frase do canal da convocação (125, FR-3999).
            aviso = canal_de(convocacao).prazo_nao_iniciado
        else:
            prazo = convocacao.vencimento
    comum = {
        "prazo": prazo,
        "aviso_de_prazo": aviso,
        "consequencia": (
            NAO_ATENDIMENTO_PODE_SER_REGISTRADO if atendimento.cabe_a_consequencia else ""
        ),
        "recurso": recurso,
    }
    enviado = next(
        (elo for elo in atendimento.secundarios if elo.rotulo == CONFERIR_O_ENVIADO), None
    )
    if enviado is not None:
        comum |= {
            "secundaria": obrigacoes_da_convocacao.REQUERIMENTO_ENVIADO,
            "secundaria_link": enviado.destino,
            "secundaria_rotulo": enviado.rotulo,
        }
    if atendimento.situacao == da_pagina.TAREFA_NO_GPS:
        return Acao(
            atendimento.titulo_do_bloco,
            link=atendimento.acao.destino,
            link_rotulo=atendimento.acao.rotulo,
            **comum,
        )
    if atendimento.situacao in (
        da_pagina.PARTE_FEITA,
        da_pagina.NADA_A_FAZER,
        da_pagina.RECEBIDA,
    ):
        return Acao(
            atendimento.titulo_do_bloco,
            link=destino,
            link_rotulo=VER_A_CONVOCACAO,
            conclusao=" ".join(atendimento.frases),
            **comum,
        )
    # O endereço está na página; aqui, com quem falar, como na chamada com documento (FR-3748).
    contato = "" if atendimento.aberta else f"{atendimento.contato} o atendimento."
    return Acao(
        atendimento.titulo_do_bloco,
        conclusao=" ".join((*atendimento.frases, *((contato,) if contato else ()))),
        link=destino,
        link_rotulo=_rotulo_do_caminho(atendimento),
        **comum,
    )


def _rotulo_do_caminho(atendimento):
    if not atendimento.aberta:
        return VER_COMO_FICOU
    # O trecho está só na página, e *"ver como atender"* suporia que há o que fazer (214, FR-11820).
    so_o_edital = atendimento.situacao == da_pagina.SO_NO_EDITAL and atendimento.trechos
    return VER_O_TRECHO if so_o_edital else VER_COMO_ATENDER


def _linha_da_convocacao(convocacao, perfil, cartoes):
    lista = nome_da_lista_da_convocacao(convocacao, perfil, cartoes)
    pela_lista = f" pela lista {lista}" if lista else ""
    return Linha(
        f"Convocação {convocacao.get_especie_display().lower()}{pela_lista}, "
        f"{convocacao.chamada}ª chamada, registrada em {_data(convocacao.criado_em)}."
    )


def natureza_do_cartao(cartao):
    """A natureza gravada no cabeçalho, ou a da coluna da publicação quando o cabeçalho não a traz.

    O cabeçalho congelado é a fonte, porque é o que a publicação disse; mas `situacoes_do_candidato`
    devolve vazio quando a chave falta, e a frase sairia "no  de Classificação final". A coluna
    `natureza` existe em toda publicação, e o rótulo dela é o mesmo que `compor` congela.
    """
    return cartao["natureza_rotulo"] or cartao["publicacao"].get_natureza_display()


def _frase(motivo):
    """O motivo gravado começa em minúscula e sem ponto, e aqui vem depois de outra frase."""
    return f"{motivo[:1].upper()}{motivo[1:].rstrip('.')}."


def _linha_da_retirada(etapa):
    """A reserva perdida, dita pelo que acontece com a pessoa, e nunca como eliminação (UX-742).

    O motivo gravado já traz o rótulo do desfecho e o nome da reserva (FR-7008); a frase de cima diz
    o essencial antes dele, para quem não lê até o fim.
    """
    return Linha(
        f"Na etapa {etapa['etapa']}, você deixou de concorrer pela reserva de vagas e continua "
        "concorrendo pela ampla concorrência."
        + (f" {_frase(etapa['motivo'])}" if etapa.get("motivo") else "")
    )


def _linha_do_cartao(cartao):
    """Cada lista com a sua posição oficial, sem escolher a melhor nem reordenar (FR-1174)."""
    onde = (
        f"no {natureza_do_cartao(cartao).lower()} de {cartao['marco']}, "
        f"publicado em {_data(cartao['publicacao'].publicado_em)}"
    )
    if cartao["classificada"]:
        compartilhada = " (posição compartilhada)" if cartao["compartilhada"] else ""
        return Linha(f"{cartao['lista']}: {cartao['posicao']}º lugar{compartilhada} {onde}.")
    motivo = f" {cartao['motivo']}" if cartao.get("motivo") else ""
    return Linha(f"{cartao['lista']}: sem posição {onde}.{motivo}")


def _definitiva(cartao):
    from processo_seletivo.divulgacao.models import Natureza

    return cartao["publicacao"].natureza == Natureza.DEFINITIVA


def _recurso(recorriveis, cartoes):
    """O que se pode contestar agora, cada objeto nomeado de modo que não se confunda com o vizinho.

    **A publicação é nomeada pela lista e pelo marco.** `objetos_recorriveis` (`018`) a rotula só
    pelo marco, e quem está na ampla e numa reserva lia duas linhas idênticas — "Se você discordar
    de Classificação final" — sem saber qual era qual, o mesmo defeito dos cartões que esta
    feature corrige. A lista sai do cartão da mesma publicação; o Resultado de Etapa já é nomeado
    pela Etapa.
    """
    lista_da_publicacao = {
        str(cartao["publicacao"].id): cartao["lista"] for cartao in cartoes if cartao.get("lista")
    }
    return tuple(
        {
            "rotulo": (
                f"{lista_da_publicacao[str(alvo['id'])]} — {alvo['rotulo']}"
                if alvo.get("tipo") == "publicacao" and str(alvo["id"]) in lista_da_publicacao
                else alvo["rotulo"]
            ),
            "fecha_em": alvo["fecha_em"],
        }
        for alvo in recorriveis
        if alvo.get("fecha_em")
    )


def _recursos_em_analise(recursos):
    """Recurso pendente não muda a situação — só ato muda —, e o porquê diz que ele existe."""
    from processo_seletivo.recursos.application.selectors import (
        AGUARDANDO_ADMISSIBILIDADE,
        AGUARDANDO_JULGAMENTO,
    )

    return [
        Linha(
            f"Seu recurso {peca['protocolo']} está em análise: "
            f"{peca['situacao_rotulo'][0].lower()}{peca['situacao_rotulo'][1:]}.",
            link=reverse("portal:recurso", args=[peca["recurso"].id]),
            link_rotulo=f"Ver o recurso {peca['protocolo']}",
        )
        for peca in recursos
        if peca["situacao"] in (AGUARDANDO_ADMISSIBILIDADE, AGUARDANDO_JULGAMENTO)
    ]


def _data(instante):
    return formats.date_format(timezone.localtime(instante), "d/m/Y")


HORA = "H\\hi"


def _data_e_hora(instante):
    local = timezone.localtime(instante)
    return f"{formats.date_format(local, 'd/m/Y')} às {formats.date_format(local, HORA)}"


__all__ = [
    "CONSEQUENCIAS",
    "DESFECHOS",
    "NOVAS_CHAMADAS",
    "SEM_NOVAS_CHAMADAS",
    "ROTULOS",
    "Acao",
    "Linha",
    "Situacao",
    "frase_da_reserva",
    "frase_do_canal",
    "natureza_do_cartao",
    "nome_da_lista_da_convocacao",
    "ordenar_cartoes",
    "situacao_da_inscricao",
]

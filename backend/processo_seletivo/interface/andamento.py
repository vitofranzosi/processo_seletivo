"""O andamento da seleção depois da publicação — o que está feito, o que falta e de quem é (127).

**Por que este módulo existe.** Até a publicação o GPS orienta bem: o bastão diz quem age e por que
não dá ainda. Depois dela o cartão "O que fazer agora" era o mesmo num Edital que espera a semente e
num em convocação (`J-01` do estudo de 06/11), e o que falta estava espalhado por marco e por
recorte em sete telas. O domínio já sabia quase tudo; faltava um lugar que lesse junto.

**Leitura, e não motor** (FR-4050). Nada aqui autoriza, pratica ou guarda coisa alguma. Cada fato é
a resposta de uma função que **já** decide uma tela de ato — `previa.recortes_do_marco` no sorteio,
`conducao_do_marco.indicador_do_marco` na ordem, no corte, na apuração e na publicação, o panorama e
o resumo da distribuição nas Etapas, a `leitura_do_recorte` e as três prévias na convocação, a
aferição da publicabilidade no definitivo, e os objetos de trabalho da `104` para recurso,
Retificação e avaliação. Uma segunda regra aqui divergiria da tela na primeira mudança: é a lição da
`103` e da `104`. Quando a `126` mudar uma célula da condução do marco, a mudança chega aqui.

**Duas camadas** (R-001). As funções `situacao_*` são puras: recebem os fatos já lidos e devolvem a
`Celula`. É o que deixa as sete situações serem provadas em todas as famílias de classificação —
inclusive as duas que o banco de demonstração não tem (S3, habilitação antes do sorteio; P3, vários
marcos no Perfil) — sem montar um certame por caso. A leitura (`do_edital`) é a única que toca o
banco.

**Sem próximo passo único** (FR-4051). O que sai é um conjunto: cada ponto da jornada em cada lista
tem a sua situação, e as providências são as células em aberto. Quem escolhe o que mostrar primeiro
é a apresentação, por regra fixa (`providencias.py`).

**As sete situações são de apresentação** (D-007). Nenhuma é coluna nem estado do domínio, e a
ausência de ato nunca é pendência: sem ato vigente, a célula é *Depois*, *Aguarda*, *Impedido*, *Não
se aplica* ou *Pendente*, pela regra do ato.
"""

import functools
import logging
import re
from dataclasses import dataclass, field, replace
from datetime import datetime
from types import SimpleNamespace

from django.urls import reverse
from django.utils import timezone

from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.editais.domain.cronograma import (
    data_da_publicacao_propria,
    periodo_da_etapa,
)
from processo_seletivo.editais.domain.etapas import declara_publicacao_propria
from processo_seletivo.editais.domain.expectativa import (
    ESPERADA,
    SEM_EFEITO,
    SEM_EFEITO_NO_GPS,
    expectativa_das_etapas,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------------------------
# As situações, a expectativa e os responsáveis (data-model)
# ---------------------------------------------------------------------------------------------

FEITO, OBSOLETO, PENDENTE = "feito", "obsoleto", "pendente"
AGUARDA, IMPEDIDO, DEPOIS, NAO_SE_APLICA = "aguarda", "impedido", "depois", "nao_se_aplica"
SITUACOES = (FEITO, OBSOLETO, PENDENTE, AGUARDA, IMPEDIDO, DEPOIS, NAO_SE_APLICA)

#: Palavra e sinal (UX-230). A cor acompanha na folha; nunca é a única pista (WCAG 1.4.1).
ROTULOS = {
    FEITO: "Feito",
    OBSOLETO: "Obsoleto",
    PENDENTE: "Pendente",
    AGUARDA: "Aguarda",
    IMPEDIDO: "Impedido",
    DEPOIS: "Depois",
    NAO_SE_APLICA: "Não se aplica",
}
#: Os atos da vaga a ocupar, com um nome só no Centro, em Minhas atividades, na convocação e na
#: ocupação (263, UX-5201). "Suplente" só quando a primeira da fila é suplente.
PROXIMO_SUPLENTE = "Convocar o próximo suplente"
PROXIMA_DA_FILA = "Convocar a próxima pessoa da fila"
#: Quem está à frente foi chamado por outra lista do curso, e não pode ser chamado por esta (223).
VAGA_COM_A_FILA_PARADA = "Preencher a vaga disponível"
SUCEDER_APURACAO = "Emitir a apuração sucessora"
PROXIMA_FAIXA = "Chamar mais pessoas da lista"
#: O que se pode praticar e daria errado agora (`Celula.advertencia`).
ATENCAO, SINAL_DA_ATENCAO = "Atenção", "!"
SINAIS = {
    FEITO: "✓",
    OBSOLETO: "↺",
    PENDENTE: "●",
    AGUARDA: "◷",
    IMPEDIDO: "⊘",
    DEPOIS: "·",
    NAO_SE_APLICA: "—",
}
#: O que entra no nível 1: o que alguém precisa fazer, ou o que espera o mundo (FR-4080).
EM_ABERTO = frozenset({OBSOLETO, PENDENTE, AGUARDA, IMPEDIDO})
#: O que alguém pode praticar agora — é o que a coerência com a tela prende (SC-1230).
A_PRATICAR = frozenset({OBSOLETO, PENDENTE})

CONDICIONAL = "condicional"

#: Os papéis que respondem pelos atos depois da publicação (contrato de derivação, §3.2). O texto é
#: o que a tela escreve antes do ato da providência de outro papel ("Quem publica resultado: …").
CONDUZ, PUBLICA, AVALIA = "conduz", "publica", "avalia"
JULGA, RETIFICA, CONFERE, RETIFICACAO = "julga", "retifica", "confere", "retificacao"
#: Os dois papéis da passagem ao setor (153, FR-6108): nenhum é da comissão, e por isso a frase
#: nomeia quem os exerce na unidade.
ACESSOS, SETOR = "acessos", "setor"
PAPEIS = {
    CONDUZ: "Quem conduz a seleção",
    PUBLICA: "Quem publica resultado",
    AVALIA: "Os avaliadores alocados",
    JULGA: "Quem julga recursos",
    CONFERE: "Quem conduz ou confere documentos",
    RETIFICA: "Quem elabora Retificações",
    RETIFICACAO: "Quem age na Retificação",
    # Desde a revisão de 12/11 da `117` (D-025, FR-6708), a presidência também designa.
    ACESSOS: "A presidência ou quem administra os acessos da unidade",
    SETOR: "O setor da formalização",
}
#: A ordem dos grupos de outros papéis no nível 1 (FR-4082). Os da passagem ao setor vêm por último
#: (153, FR-6114): o que eles fazem vem depois de tudo o que a comissão faz.
ORDEM_DOS_PAPEIS = (CONDUZ, AVALIA, CONFERE, PUBLICA, JULGA, RETIFICACAO, RETIFICA, ACESSOS, SETOR)

#: As naturezas, para o agrupamento (D-016) e para o teste de coerência (SC-1230).
RELACAO, SEMENTE, SORTEIO, ORDEM = "relacao", "semente", "sorteio", "ordem"
CORTE, APURACAO, RESULTADO, CONVOCACAO = "corte", "apuracao", "resultado", "convocacao"
DISTRIBUIR, AVALIAR, CONSOLIDAR, REAVALIAR = "distribuir", "avaliar", "consolidar", "reavaliar"
CONFERIR, RECURSO = "conferir", "recurso"
#: A instrução do recurso admitido (196, FR-9819, linha 67a da matriz): só quem conduz instrui, e
#: nenhuma lista a cobrava — o Julgador decidia sem o contestado.
INSTRUIR = "instruir"
ETAPA = "etapa"
#: Designar avaliadores (196, FR-9821, linha 9 da matriz; o nome é da 250): há
#: inscrição sem avaliador e ninguém da comissão está alocado à Etapa — a distribuição não teria a
#: quem atribuir.
ALOCAR = "alocar"
#: O aviso do passo de uma Etapa restrita (171, FR-7323): o único ato da orientação que não é
#: distribuir, avaliar nem consolidar.
AVISAR = "avisar"
#: A agenda da Etapa que pede comparecimento (167, T-023): montar e publicar.
AGENDA = "agenda"
#: A passagem ao setor da formalização (153): definir, designar, exportar.
FORMALIZACAO = "formalizacao"
#: A publicação própria do resultado da Etapa (185, FR-8715): a preliminar e a definitiva.
PUBLICAR_ETAPA = "publicar_etapa"
#: A publicação das inscrições devida (196, FR-9815, linhas 20 a 22): a relação de recebidas, o
#: preliminar da análise e a homologação. Opcional para o fluxo (FR-5401 da `148`), devida para quem
#: publica (D-007 da `148`, revista em 18/12).
PUBLICAR_INSCRICOES = "publicar_inscricoes"
#: A validade do processo seletivo (187, FR-8942, FR-8943): o início pendente e o término próximo.
VALIDADE = "validade"

#: **O trecho do ato que diz de quem faltam os pareceres** (171, FR-7321): "Avaliar 3 inscrições
#: distribuídas; faltam 3 pareceres: …". Minhas atividades o lê (200, FR-10309) para não repetir os
#: nomes que o ato já traz: com a frase num lugar só, mudar a redação não os repete em silêncio.
FALTAM_PARECERES = "; faltam "

#: **De onde vem a data de uma célula** (196, R-008, FR-9837). `ate` misturava sete significados —
#: o fim das inscrições, o período da Etapa, a publicação própria, a extração, o prazo recursal, o
#: prazo do candidato e a validade —, e quem a mostrava tinha de adivinhar pela natureza, que é a
#: regra própria que a `196` recusa (D-003). Toda célula com `ate` diz a sua, e a frase sai daqui,
#: para a página e para o Centro.
ORIGEM_FIM_DAS_INSCRICOES = "fim_das_inscricoes"
ORIGEM_PERIODO_DA_ETAPA = "periodo_da_etapa"
ORIGEM_PUBLICACAO_PROPRIA = "publicacao_propria"
ORIGEM_EXTRACAO = "extracao"
ORIGEM_PRAZO_RECURSAL = "prazo_recursal"
ORIGEM_PRAZO_DO_CANDIDATO = "prazo_do_candidato"
ORIGEM_VALIDADE = "validade"
ORIGEM_IMPEDIMENTO_DA_VAGA = "impedimento_da_vaga"
ORIGEM_PRAZO_DA_ANALISE = "prazo_da_analise"
FRASES_DA_ORIGEM = {
    ORIGEM_FIM_DAS_INSCRICOES: "fim das inscrições",
    ORIGEM_PERIODO_DA_ETAPA: "período da Etapa, no Cronograma",
    ORIGEM_PUBLICACAO_PROPRIA: "data da publicação, no Cronograma",
    ORIGEM_EXTRACAO: "extração da Loteria Federal",
    ORIGEM_PRAZO_RECURSAL: "prazo de recurso aberto pela publicação",
    ORIGEM_PRAZO_DO_CANDIDATO: "prazo do candidato",
    ORIGEM_VALIDADE: "validade do processo seletivo",
    ORIGEM_IMPEDIMENTO_DA_VAGA: "o que mantém a vaga impedida",
    ORIGEM_PRAZO_DA_ANALISE: "prazo da análise",
}
#: **O que acontece na data** (262, FR-16604): a frase de "Próxima data", que diz o acontecimento, e
#: nunca o ato que espera por ele. O fim do prazo de recurso não é a publicação do definitivo, que
#: ainda depende dos recursos e de alguém publicar.
ACONTECIMENTOS = {
    ORIGEM_FIM_DAS_INSCRICOES: "fim das inscrições",
    ORIGEM_PERIODO_DA_ETAPA: "fim do período da Etapa",
    ORIGEM_PUBLICACAO_PROPRIA: "data prevista no Cronograma para a publicação",
    ORIGEM_EXTRACAO: "extração declarada para o sorteio",
    ORIGEM_PRAZO_RECURSAL: "fim do prazo de recurso",
    ORIGEM_PRAZO_DO_CANDIDATO: "fim do prazo dos convocados",
    ORIGEM_VALIDADE: "fim da validade do processo seletivo",
    ORIGEM_IMPEDIMENTO_DA_VAGA: "fim do prazo que segura a vaga",
    ORIGEM_PRAZO_DA_ANALISE: "fim do prazo da análise",
}
#: **Só duas origens vencem** (196, D-011, FR-9849): as datas que o Edital publicado vincula ao
#: ato por estrutura — o Evento ligado à Etapa e os papéis da publicação própria. O `type` de um
#: Evento é texto livre, e nenhuma outra data do Cronograma diz a que ato pertence; o prazo do
#: candidato, a extração e o prazo recursal são fim de espera, e não prazo de quem age (a decisão
#: 007 da `160`).
ORIGENS_QUE_VENCEM = frozenset({ORIGEM_PERIODO_DA_ETAPA, ORIGEM_PUBLICACAO_PROPRIA})

#: A espera da porta enquanto as inscrições correm (193, FR-9540, UX-1302).
RAZAO_DAS_INSCRICOES_ABERTAS = "aguarda o fim do período de inscrições"
#: A espera da Etapa enquanto há caso de CPF coincidente pendente (182). Diz onde se resolve: o
#: caminho é a fila de coincidências, que o Centro oferece a quem alcança algum caso.
RAZAO_DA_COINCIDENCIA_PENDENTE = (
    "aguarda a conclusão dos casos de CPF coincidente, na fila de coincidências deste Edital"
)

#: O que o público lê de uma lista (135, FR-4677).
NADA, PRELIMINAR, DEFINITIVO = "nada", "preliminar", "definitivo"
_DIVULGADO_POR_NATUREZA = {"PRELIMINAR": PRELIMINAR, "DEFINITIVA": DEFINITIVO}

#: A lista em que ninguém concorre, antes da ordem (135, FR-4671, FR-4672). A frase vai no
#: próprio ato porque é o ato que o nível 1 e o "Próximo nesta lista" desenham; a razão só aparece
#: na espera.
#: **"Ninguém concorre", e não "sem inscritos"**: o critério é o universo depois da progressão, e
#: uma lista com inscrições eliminadas numa Etapa anterior também é vazia — "sem inscritos" faria
#: ler que ninguém se inscreveu. É o que a tela da ordenação diz: "Ninguém concorreu por este
#: recorte" (a revisão do PR #441).
#: **Com o nome do ato, e não com o termo do GPS** (U2, 22/12/2026): a frase é a única que diz que
#: ninguém concorre (FR-4672 da `135`), e por isso a tela a mostra inteira, em vez de trocá-la pelo
#: nome — `conceitos.ato_simples` deixa como está a frase que já começa pelo verbo do nome.
NOTA_DA_LISTA_VAZIA = "lista em que ninguém concorre"
ATO_DA_ORDEM_VAZIA = "Classificar a lista, declarando que ninguém concorre por ela"
ATO_DAS_ORDENS_VAZIAS = "Classificar as listas, declarando que ninguém concorre por elas"
ATO_DA_SUCESSORA_VAZIA = "Classificar a lista de novo, declarando que ninguém concorre por ela"
ATO_DAS_SUCESSORAS_VAZIAS = (
    "Classificar as listas de novo, declarando que ninguém concorre por elas"
)


def divulgado_da_celula(celula):
    """`NADA`, `PRELIMINAR` ou `DEFINITIVO`, da natureza que a célula da publicação da condução
    carrega (`conducao_do_marco._celula_da_publicacao`) — e nunca da nota (135, FR-4679)."""
    return _DIVULGADO_POR_NATUREZA.get((celula or {}).get("natureza") or "", NADA)


@dataclass(frozen=True)
class Celula:
    """A situação de um ponto da jornada numa lista — e, em aberto, uma providência."""

    situacao: str
    natureza: str = ""
    ato: str = ""
    responsavel: str = ""
    nota: str = ""
    razao: str = ""
    url: str = ""
    condicional: bool = False
    ate: datetime | None = None
    #: De onde vem `ate` (196, R-008): uma de `FRASES_DA_ORIGEM`. Toda célula com data diz a sua.
    origem: str = ""
    contagem: int | None = None
    #: Quem resolve o impedimento, quando não é quem pratica o ato (quase sempre a Retificação).
    quem_resolve: str = ""
    #: A espera é recomendação, e não impedimento: o domínio aceita o ato, e a tela diz por que
    #: esperar (133, FR-4542). Só apresentação — nenhum comando a lê.
    recomendacao: bool = False
    #: O domínio **aceita** o ato, e praticá-lo agora daria errado: a tela diz *Atenção*, e não
    #: *Impedido*, que fica para o que o sistema recusa (127, revisão de 31/12/2026). A situação não
    #: muda: o ato continua fora das ações de quem conduz, com quem resolve. Só apresentação.
    advertencia: bool = False
    #: Na ordem por pontuação: nenhuma inscrição concorre por esta lista, pelo critério da tela da
    #: ordenação (135, FR-4670). Nunca muda a situação (FR-4676) — muda o que a providência diz.
    lista_vazia: bool = False
    #: No resultado: o que o público lê hoje — `NADA`, `PRELIMINAR` ou `DEFINITIVO` (135, FR-4677).
    #: É o dado que decide; a nota é só o texto (FR-4679).
    divulgado: str = ""
    #: No corte: ele alimenta uma Etapa, e o ato se chama "Definir quem avança" (267, FR-17108). Só
    #: muda o nome.
    avanca: bool = False
    #: Na ordem *Depois*: há ordem vigente, e ela está para trás — a sucessora é que espera (141,
    #: FR-4833). Sem o dado, o resultado leria "não há ordem vigente a divulgar", o que é falso.
    vigente_para_tras: bool = False
    #: O ato chama alguém: é o que o aviso do resultado preliminar precisa saber (291).
    convoca: bool = False
    #: O que se sabe e pode mudar o que se vai praticar (`resultado_preliminar.Aviso`, 291). **Não
    #: muda a situação, nem de quem é, nem o link**: a tela diz, e quem decide continua podendo. Nem
    #: separa na tabela duas listas que dizem o mesmo: ela não mostra o aviso.
    ressalva: object = field(default=None, compare=False)

    @property
    def rotulo(self):
        return ATENCAO if self.advertencia else ROTULOS[self.situacao]

    @property
    def sinal(self):
        return SINAL_DA_ATENCAO if self.advertencia else SINAIS[self.situacao]

    @property
    def classe(self):
        """A classe da folha: a cor acompanha a palavra, e nunca é a única pista."""
        return "atencao" if self.advertencia else self.situacao

    @property
    def em_aberto(self):
        return self.situacao in EM_ABERTO


def _c(situacao, **campos):
    return Celula(situacao, **campos)


# ---------------------------------------------------------------------------------------------
# O lugar do ato na tela de destino (139, FR-4760 a FR-4766) — puro
# ---------------------------------------------------------------------------------------------
#
# **Um fragmento, e não um parâmetro que a tela leia** (D-001 da 139): o navegador já rola até o
# id, sem script e sem passar pela CSP. Sem ele a providência levava ao topo — o congelamento do
# sorteio ficava a 1.681 px, as chamadas da convocação a 2.151 px —, e o `?lista=` do sorteio não
# rola nada, porque a tela mostra todos os recortes do marco.

#: A seção que reúne as âncoras de um mesmo tipo: duas listas juntadas numa providência só (o
#: caminho comum da `127`) chegam a ela, e não à primeira das duas.
_SECAO_DAS_ANCORAS = {
    "recorte-": "titulo-recortes",
    # A execução de cada lista tem lugar próprio desde a `142` (D-002 dela): o sorteio saiu do
    # cartão da lista, que ficou no passo de fixar os participantes.
    "sorteio-": "titulo-execucao",
}


def ancora_do_recorte(lista_id):
    """O id do recorte de uma lista na tela do sorteio (FR-4762). A ampla não tem identificador de
    lista, e ganha um próprio; uma lista é um UUID, e nunca colide com ele. A tela lê esta mesma
    função, pelo filtro `ancora_do_recorte`, para que as duas não escrevam a regra cada uma."""
    return f"recorte-{lista_id or 'ampla'}"


def ancora_do_sorteio(lista_id):
    """O id da execução de uma lista na tela do sorteio (142, FR-4915). A relação continua no
    cartão da lista (`ancora_do_recorte`); sortear e anular moram no passo da execução, e é lá que a
    providência do sorteio precisa chegar."""
    return f"sorteio-{lista_id or 'ampla'}"


def ancora_da_ordem(lista_id):
    """O id da ordem gravada de uma lista, no passo 4 da tela do sorteio (142). Uma função só para o
    id, o link da mensagem do ato e a abertura da lista que acabou de ser sorteada: escrito à mão em
    três lugares, a mensagem do sorteio de uma cota apontava para a ampla (a revisão do PR #452)."""
    return f"ordem-{lista_id or 'ampla'}"


def com_ancora(url, ancora):
    """O endereço com o fragmento. Sem endereço, nenhum: o fragmento não cria link onde a
    derivação não deu um (quem não tem consulta continua sem)."""
    return f"{url}#{ancora}" if url and ancora else url


def ancora_comum(uma, outra):
    """A âncora de duas providências da mesma tela juntadas (FR-4766): a mesma, se iguais; a seção
    que reúne as duas, se são do mesmo tipo; nenhuma, se não.

    A seção conta como do seu tipo: a terceira lista de um marco com cotas se junta a uma
    providência que já leva a `titulo-recortes`, e não pode desfazê-la."""
    if uma == outra:
        return uma

    def secao(ancora):
        for prefixo, reune in _SECAO_DAS_ANCORAS.items():
            if ancora.startswith(prefixo) or ancora == reune:
                return reune
        return None

    return secao(uma) if secao(uma) is not None and secao(uma) == secao(outra) else ""


# ---------------------------------------------------------------------------------------------
# As regras puras, ponto a ponto (FR-4062, FR-4065 a FR-4076; data-model, "as regras")
# ---------------------------------------------------------------------------------------------


def situacoes_da_etapa(f):
    """`(resumo, providencias)` da Etapa no Edital inteiro, a partir dos fatos da distribuição.

    `f` traz o que a tela da distribuição lê: `expectativa`, `bloqueio` (`(codigo, frase)` ou
    `None`), `inscricoes_em_curso` (a frase da recusa, ou ""), `governada`, `com_faixa`, o resumo
    (`participantes`, `carentes`, `sem_conclusao`, `prontas`, `consolidadas`, `reavaliacoes`), `url`
    (a distribuição, para quem a abre), `minhas` (as pendentes da própria pessoa, pela carga de
    Minhas Etapas) e `url_da_mesa`; e, desde a `196` (FR-9821), `sem_alocacao`, quando ninguém está
    alocado à Etapa, com `url_das_alocacoes`.

    **Uma Etapa pode pedir três coisas ao mesmo tempo** (FR-4062): distribuir quem está sem
    avaliador, avaliar o que já foi distribuído e consolidar o que ficou pronto. São três
    providências, de responsáveis diferentes; o resumo é a primeira delas, para a célula.
    """
    nome = f.get("nome") or "a Etapa"
    if f.get("expectativa") == SEM_EFEITO:
        return _c(NAO_SE_APLICA, natureza=ETAPA, nota="sem efeito no GPS"), []
    url = f.get("url") or ""
    bloqueio = f.get("bloqueio")
    if bloqueio and bloqueio[0] != "corte-obsoleto":
        celula = _c(
            IMPEDIDO,
            natureza=ETAPA,
            ato=f"Consolidar {nome}",
            responsavel=CONDUZ,
            razao=_frase(bloqueio[1]),
            url=url,
            quem_resolve=RETIFICA,
        )
        # A Mesa continua aberta a quem tem inscrição atribuída (a carga da `104`): a regra impede
        # consolidar, e não avaliar. Calar o trabalho dele aqui seria a faixa da Lista dizendo uma
        # coisa e o Edital outra.
        return celula, [celula, *_avaliar_minhas(f)]
    if f.get("inscricoes_em_curso"):
        celula = _c(
            AGUARDA,
            natureza=DISTRIBUIR,
            ato=f"Distribuir {nome}",
            razao=f["inscricoes_em_curso"],
            url=url,
            ate=f.get("fim_das_inscricoes"),
            origem=ORIGEM_FIM_DAS_INSCRICOES,
        )
        return celula, [celula]
    if f.get("governada") and not f.get("com_faixa"):
        return (
            _c(
                DEPOIS,
                natureza=ETAPA,
                razao="só participa a faixa do corte, e o corte que a alimenta não foi emitido",
            ),
            [],
        )
    # **Depois da faixa, e não antes**: a Etapa governada sem corte não andaria nem sem os casos, e
    # dizer que ela espera o CPF daria a causa errada. Sem panorama não há contagem a dizer; a Mesa
    # continua aberta a quem já tem inscrição atribuída — a trava da 182 está em propor a
    # distribuição e em consolidar, e não em avaliar.
    if f.get("aguarda_inscricoes"):
        # A porta da participação espera o fim do período de inscrições (193, FR-9540): até lá,
        # pode chegar a inscrição que abre ou reabre um caso. Espera, e ninguém a encerra antes.
        celula = _c(
            AGUARDA,
            natureza=ETAPA,
            ato=f"Determinar quem participa de {nome}",
            razao=RAZAO_DAS_INSCRICOES_ABERTAS,
        )
        return celula, [celula, *_avaliar_minhas(f)]
    if f.get("coincidencia_pendente"):
        # Espera, e não ato de alguém: quem a encerra é a análise dos casos, na fila. O link vai a
        # quem alcança algum caso, que é quem pode fazer a espera acabar.
        celula = _c(
            AGUARDA,
            natureza=ETAPA,
            ato=f"Determinar quem participa de {nome}",
            razao=RAZAO_DA_COINCIDENCIA_PENDENTE,
            url=f.get("url_da_fila") or "",
        )
        return celula, [celula, *_avaliar_minhas(f)]
    if f.get("participacao_impedida"):
        # O ato anterior incompatível com a participação vigente (182, FR-8457): a frase do domínio
        # nomeia as cadeias, e é ela que diz onde se emite a correção sucessora.
        celula = _c(
            IMPEDIDO,
            natureza=ETAPA,
            ato=f"Determinar quem participa de {nome}",
            razao=_frase(f["participacao_impedida"]),
            # A saída é a correção sucessora, que é ato de quem conduz (196, FR-9818, linha 19).
            quem_resolve=CONDUZ,
        )
        return celula, [celula, *_avaliar_minhas(f)]
    if bloqueio:
        celula = _c(
            IMPEDIDO,
            natureza=CORTE,
            ato="Emitir a geração sucessora do corte",
            responsavel=CONDUZ,
            razao=_frase(bloqueio[1]),
            url=url,
        )
        return celula, [celula]
    participantes = f.get("participantes") or 0
    if not participantes:
        return _c(NAO_SE_APLICA, natureza=ETAPA, nota="nenhuma inscrição participa"), []
    consolidadas = f.get("consolidadas") or 0
    nota = f"{consolidadas} de {participantes} consolidadas"
    if f.get("nota_do_alcance"):
        nota = f"{nota} · {f['nota_do_alcance']}"
    providencias = []
    reavaliacoes = f.get("reavaliacoes") or 0
    if reavaliacoes:
        providencias.append(
            _c(
                OBSOLETO,
                natureza=REAVALIAR,
                ato="Cumprir "
                + _n(reavaliacoes, "reavaliação determinada", "reavaliações determinadas"),
                responsavel=CONDUZ,
                razao="um recurso determinou reavaliar, e outro avaliador precisa concluir",
                url=url,
                contagem=reavaliacoes,
                nota=nota,
            )
        )
    # **Quem já tem Resultado não espera avaliador** (D-013). O resumo da distribuição conta como
    # carente toda participante sem avaliador suficiente, inclusive a consolidada por Ocorrência ou
    # por regularização; cobrar distribuí-la mandaria trabalhar no que já está decidido.
    abertas = max(participantes - consolidadas, 0)
    carentes = min(f.get("carentes") or 0, abertas)
    if carentes and f.get("sem_alocacao") and f.get("sem_presidencia"):
        # **Alocar exige presidente** (`comissao_sem_presidente`): sem presidência ativa, a tela das
        # alocações recusa, e a linha levaria a uma recusa (FR-9840; code review do #647). A saída é
        # designar a presidência, na tela da comissão.
        providencias.append(
            _c(
                IMPEDIDO,
                natureza=ALOCAR,
                ato="Designar avaliadores",
                responsavel=CONDUZ,
                razao="a comissão não tem presidência ativa, e alocar exige presidente",
                url=f.get("url_da_comissao") or "",
                quem_resolve=CONDUZ,
                contagem=carentes,
                nota=nota,
            )
        )
    elif carentes and f.get("sem_alocacao"):
        providencias.append(
            _c(
                PENDENTE,
                natureza=ALOCAR,
                ato="Designar avaliadores",
                responsavel=CONDUZ,
                razao=_n(
                    carentes,
                    "inscrição espera avaliador",
                    "inscrições esperam avaliador",
                )
                + ", e ninguém da comissão está alocado à Etapa",
                url=f.get("url_das_alocacoes") or "",
                contagem=carentes,
                nota=nota,
            )
        )
    elif carentes:
        providencias.append(
            _c(
                PENDENTE,
                natureza=DISTRIBUIR,
                ato="Distribuir "
                + _n(
                    carentes,
                    "inscrição sem avaliador suficiente",
                    "inscrições sem avaliador suficiente",
                ),
                responsavel=CONDUZ,
                url=url,
                contagem=carentes,
                nota=nota,
            )
        )
    a_avaliar = min(
        max((f.get("sem_conclusao") or 0) - (f.get("carentes") or 0), 0), abertas - carentes
    )
    # A que só espera quem saiu da Etapa não é de avaliador nenhum: é de quem conduz, redistribuir
    # (248, FR-15101). Dizê-la "avaliar" mandava o Centro nomear quem não tinha nada a concluir.
    a_avaliar = max(a_avaliar - (f.get("sem_quem_conclua") or 0), 0)
    paradas = min(f.get("paradas") or 0, abertas)
    if paradas:
        providencias.append(
            _c(
                PENDENTE,
                natureza=DISTRIBUIR,
                ato="Redistribuir "
                + _n(paradas, "inscrição", "inscrições")
                + " de quem saiu da Etapa",
                responsavel=CONDUZ,
                url=f"{url}#avaliacoes-paradas" if url else "",
                contagem=paradas,
                nota=nota,
            )
        )
    minhas = min(f.get("minhas") or 0, a_avaliar) if a_avaliar else 0
    if minhas:
        providencias.append(
            _c(
                PENDENTE,
                natureza=AVALIAR,
                ato=ato_de_avaliar(minhas),
                responsavel=AVALIA,
                url=f.get("url_da_mesa") or "",
                contagem=minhas,
                nota=nota,
                ate=f.get("fim"),
                origem=ORIGEM_PERIODO_DA_ETAPA,
            )
        )
    if a_avaliar - minhas > 0:
        # **De quem são os pareceres que faltam** (171, FR-7321): na Etapa restrita, para quem
        # conduz, o nome e a contagem de cada membro — nunca o sentido.
        # No **ato**, e não na nota: a linha "Com outros papéis" do Centro mostra só o ato, e a
        # presidência lia "avaliar 2 inscrições" sem saber de quem (visto no navegador, no C18).
        faltam = f.get("faltam_por_membro") or ()
        de_quem = ""
        if faltam:
            total = sum(quantas for _, quantas in faltam)
            de_quem = f"{FALTAM_PARECERES}{_n(total, 'parecer', 'pareceres')}: " + ", ".join(
                f"{nome} {quantas}" for nome, quantas in faltam
            )
        providencias.append(
            _c(
                PENDENTE,
                natureza=AVALIAR,
                ato="Avaliar "
                + _n(a_avaliar - minhas, "inscrição distribuída", "inscrições distribuídas")
                + de_quem,
                responsavel=AVALIA,
                contagem=a_avaliar - minhas,
                nota=nota,
                ate=f.get("fim"),
                origem=ORIGEM_PERIODO_DA_ETAPA,
            )
        )
    a_encaminhar = f.get("a_encaminhar") or 0
    prontas = max((f.get("prontas") or 0) - a_encaminhar, 0)
    if prontas:
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONSOLIDAR,
                ato=f"Consolidar {_n(prontas, 'inscrição pronta', 'inscrições prontas')}",
                responsavel=CONDUZ,
                url=url,
                contagem=prontas,
                nota=nota,
            )
        )
    providencias += _pendencias_da_restrita(f, nome, url, nota)
    if providencias:
        resumo = providencias[0]
        return replace(resumo, natureza=ETAPA, url=resumo.url or url), providencias
    if consolidadas >= participantes:
        return _c(FEITO, natureza=ETAPA, nota=nota, url=url), []
    # Participantes sem conclusão elegível e sem avaliação a fazer: a partição diz "não
    # consolidável" (conclusões demais, norma incompatível). É a tela da distribuição que diz por
    # quê, linha a linha; aqui fica a indicação de que há algo a olhar lá.
    celula = _c(
        PENDENTE,
        natureza=CONSOLIDAR,
        ato="Conferir as inscrições não consolidáveis",
        responsavel=CONDUZ,
        url=url,
        nota=nota,
    )
    return celula, [celula]


#: A razão que também diz a quem conduz que a agenda falta (`_agenda`, `exigida`).
_FALTA_A_AGENDA = "a agenda que convoca para a Etapa ainda não foi publicada"

#: As recusas da tela de publicação que dizem "ainda não é a vez" (185, D-006): a presidência já vê
#: o que falta pela distribuição, e quem publica não tem o que fazer até lá.
_PUBLICACAO_DEPOIS = {
    "etapa_sem_convocacao": _FALTA_A_AGENDA,
    "etapa_sem_convocados": "a convocação da Etapa não chamou ninguém",
    "etapa_com_resultado_pendente": "há convocados ainda sem resultado consolidado",
}


#: As três publicações das inscrições, na ordem de sentido único da FR-5405 da `148`.
_PUBLICACAO_DAS_INSCRICOES = {
    "RECEBIDAS": "Publicar a relação de inscrições recebidas",
    "PRELIMINAR": "Publicar o resultado preliminar da análise das inscrições",
    "HOMOLOGACAO": "Publicar a homologação das inscrições",
}
#: Que análise das inscrições o Edital tem, para a cobrança (18/12): nenhuma Etapa decisória e
#: eliminatória que alcance todas; uma antes da classificação; ou só depois dela, governada pelo
#: corte (a forma do 77/2026).
SEM_ANALISE, ANALISE_ANTES, ANALISE_DEPOIS = "sem", "antes", "depois"
#: A frase da tela da `148` quando há caso de CPF coincidente pendente (`aferir`).
RAZAO_DO_CPF_NA_PUBLICACAO = (
    "a publicação aguarda a conclusão institucional de coincidências de CPF"
)


def etapas_governadas(conteudo):
    """As Etapas que um corte alimenta: só a faixa participa, e elas vêm depois da classificação."""
    from processo_seletivo.classificacao.domain import faixa

    return {
        str(faixa.etapa_governada(m.get("cutRule")))
        for p in (conteudo or {}).get("profiles") or []
        for m in p.get("classificationMilestones") or []
        if faixa.etapa_governada(m.get("cutRule"))
    }


def analise_das_inscricoes(conteudo):
    """`(tipo, ids)` da análise das inscrições, para a cobrança da publicação (196, FR-9815).

    As candidatas são as da tela da `148` (`etapas_de_analise`: decisórias, eliminatórias e que
    alcançam todas). **"Antes da classificação" é não ser governada por corte**: a Etapa governada
    só recebe a faixa, e por isso vem depois da ordem. Quando todas as candidatas são governadas, o
    preliminar contempla quem o corte alcançou e é devido a cada leva analisada, e a homologação não
    existe. Até 27/12/2026 a tela recusava os dois, e só a relação de recebidas era cobrada (opção
    A, 18/12): o indeferido não sabia que o fora, nem podia recorrer.
    """
    from processo_seletivo.divulgacao.domain.inscricoes import etapas_de_analise

    candidatas = [str(etapa.get("id")) for etapa in etapas_de_analise(conteudo)]
    if not candidatas:
        return SEM_ANALISE, ()
    antes = tuple(e for e in candidatas if e not in etapas_governadas(conteudo))
    return (ANALISE_ANTES, antes) if antes else (ANALISE_DEPOIS, tuple(candidatas))


def situacoes_da_publicacao_das_inscricoes(f):
    """As publicações das inscrições devidas agora (196, FR-9815; D-007 da `148`, revista) — pura.

    `f` traz `encerradas` (o período terminou), `enviadas`, `vigente` (a natureza do ato vigente, ou
    `None`), `analise` (`SEM_ANALISE`, `ANALISE_ANTES` ou `ANALISE_DEPOIS`), `analise_concluida`,
    `prazo_ate` (o fim do prazo de recurso do preliminar, ainda correndo), `disputa` (a frase da
    tela que impede a homologação: recurso ou reavaliação por concluir), `cpf_pendente` e a `url`
    da tela.

    **Com caso de CPF coincidente pendente, toda publicação espera** (182): a tela recusa todas as
    naturezas enquanto a conclusão institucional falta, e cobrá-las como pendentes levaria a uma
    recusa (FR-9840). Esperam, com a frase da tela.

    **Devida, e não exigida**: nada trava o certame por falta dela (FR-5401 da `148`). **A natureza
    posterior dispensa as anteriores** (FR-5405): com o preliminar vigente, a relação de recebidas
    não é mais cobrada.
    """
    if not f.get("encerradas") or not f.get("enviadas"):
        return []
    vigente = f.get("vigente")
    if vigente == "HOMOLOGACAO":
        return []
    url = f.get("url") or ""

    def celula(situacao, natureza, **campos):
        return _c(
            situacao,
            natureza=PUBLICAR_INSCRICOES,
            ato=_PUBLICACAO_DAS_INSCRICOES[natureza],
            responsavel=PUBLICA,
            url=f"{url}?natureza={natureza}" if url else "",
            **campos,
        )

    celulas = []
    if vigente is None:
        celulas.append(celula(PENDENTE, "RECEBIDAS"))
    analise = f.get("analise")
    if analise == SEM_ANALISE:
        celulas.append(celula(PENDENTE, "HOMOLOGACAO"))
    elif analise == ANALISE_DEPOIS:
        if f.get("analise_concluida"):
            celulas.append(celula(PENDENTE, "PRELIMINAR"))
    elif analise == ANALISE_ANTES:
        if vigente != "PRELIMINAR":
            if f.get("analise_concluida"):
                celulas.append(celula(PENDENTE, "PRELIMINAR"))
        elif f.get("prazo_ate"):
            celulas.append(
                celula(
                    AGUARDA,
                    "HOMOLOGACAO",
                    razao="o prazo de recurso do resultado preliminar está correndo",
                    ate=f["prazo_ate"],
                    origem=ORIGEM_PRAZO_RECURSAL,
                )
            )
        elif f.get("disputa"):
            celulas.append(celula(AGUARDA, "HOMOLOGACAO", razao=f["disputa"]))
        else:
            celulas.append(celula(PENDENTE, "HOMOLOGACAO"))
    if f.get("cpf_pendente"):
        celulas = [
            replace(c, situacao=AGUARDA, razao=RAZAO_DO_CPF_NA_PUBLICACAO, ate=None, origem="")
            for c in celulas
        ]
    return celulas


def situacao_da_publicacao_propria(f):
    """A célula da publicação própria do resultado da Etapa (185, FR-8715, D-006) — pura.

    `f` traz o `nome` da Etapa, a `vigente` (`"PRELIMINAR"`, `"DEFINITIVA"` ou `None`), a `recusa`
    da tela de publicação para o próximo ato (`(codigo, frase)` ou `None`), o `recurso_ate` da
    preliminar vigente e a `url` da tela, vazia para quem não publica.

    **A situação é a da tela, e não uma segunda regra**: quem a decide é `preparar`, que a tela de
    publicação chama. Sem recusa, publicar é pendente; prazo correndo ou recurso por concluir,
    aguarda; sem convocação ou com resultado por consolidar, vem depois.
    """
    nome = f.get("nome") or "a Etapa"
    if f.get("vigente") == "DEFINITIVA":
        return _c(FEITO, natureza=PUBLICAR_ETAPA, nota="resultado definitivo publicado")
    proxima = "definitivo" if f.get("vigente") == "PRELIMINAR" else "preliminar"
    campos = {
        "natureza": PUBLICAR_ETAPA,
        "ato": f"Publicar o resultado {proxima} de {nome}",
        "responsavel": PUBLICA,
        "url": f.get("url") or "",
    }
    recusa = f.get("recusa")
    if recusa is None:
        # **A data que o Edital marcou para esta publicação** (196, D-011): a única, ao lado do
        # período da Etapa, que pode vencer — o Cronograma a vincula ao ato por estrutura.
        prevista = f.get("prevista")
        if prevista:
            return _c(PENDENTE, ate=prevista, origem=ORIGEM_PUBLICACAO_PROPRIA, **campos)
        return _c(PENDENTE, **campos)
    codigo, frase = recusa
    if codigo in _PUBLICACAO_DEPOIS:
        return _c(DEPOIS, natureza=PUBLICAR_ETAPA, razao=_PUBLICACAO_DEPOIS[codigo])
    if codigo == "recurso_da_etapa_em_curso":
        ate = f.get("recurso_ate")
        razao = "o prazo de recurso da preliminar ainda corre"
        if ate:
            razao += f", até {_data_e_hora(ate)}"
        return _c(AGUARDA, razao=razao, ate=ate, origem=ORIGEM_PRAZO_RECURSAL, **campos)
    if codigo == "recurso_da_etapa_pendente":
        return _c(AGUARDA, razao="há recurso ou reavaliação da Etapa por concluir", **campos)
    return _c(IMPEDIDO, razao=_frase(frase), **campos)


def _pendencias_da_restrita(f, nome, url, nota):
    """O que é próprio da Etapa restrita (171, FR-7323 a FR-7325), a partir dos fatos já lidos.

    - **Avisar** os alcançados que nenhum aviso do passo citou, até o fim do período;
    - **registrar a ausência ou os pareceres** de quem passou do período sem nada registrado;
    - **encaminhar à entrevista ao vivo** quem o vídeo não confirmou (`166`).

    São pendências da Etapa, nas telas que já existem; nenhuma natureza "verificação" (D-005).
    """
    providencias = []
    fim = f.get("fim")
    nao_avisadas = f.get("nao_avisadas") or 0
    if nao_avisadas:
        providencias.append(
            _c(
                PENDENTE,
                natureza=AVISAR,
                ato=f"Avisar {_n(nao_avisadas, 'inscrição', 'inscrições')} sobre {nome}",
                responsavel=CONDUZ,
                url=f.get("url_do_aviso") or "",
                contagem=nao_avisadas,
                nota=nota,
                ate=fim,
                origem=ORIGEM_PERIODO_DA_ETAPA,
            )
        )
    vencidas = f.get("sem_desfecho_vencido") or 0
    if vencidas:
        providencias.append(
            _c(
                PENDENTE,
                natureza=DISTRIBUIR,
                ato="Registrar a ausência ou os pareceres de "
                + _n(vencidas, "inscrição", "inscrições"),
                responsavel=CONDUZ,
                url=url,
                contagem=vencidas,
                nota=f"o período terminou em {timezone.localtime(fim):%d/%m/%Y}",
            )
        )
    a_encaminhar = f.get("a_encaminhar") or 0
    if a_encaminhar:
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONSOLIDAR,
                ato="Encaminhar "
                + _n(a_encaminhar, "inscrição", "inscrições")
                + " à entrevista ao vivo",
                responsavel=CONDUZ,
                url=f.get("url_do_encaminhamento") or url,
                contagem=a_encaminhar,
                nota=nota,
            )
        )
    return providencias


def ato_de_avaliar(quantas):
    """A frase da avaliação, a mesma no Centro e em "Minhas atividades" (160, FR-6864).

    A página pessoal monta a linha da avaliação pela carga, sem a derivação (D-003 da `160`); com a
    frase escrita lá, as duas divergiriam na primeira mudança de texto.
    """
    return f"Avaliar {_n(quantas, 'inscrição', 'inscrições')}"


def _avaliar_minhas(f):
    minhas = f.get("minhas") or 0
    if not minhas or not f.get("url_da_mesa"):
        return []
    return [
        _c(
            PENDENTE,
            natureza=AVALIAR,
            ato=ato_de_avaliar(minhas),
            responsavel=AVALIA,
            url=f["url_da_mesa"],
            contagem=minhas,
        )
    ]


ATO_DE_MONTAR_A_AGENDA = "Montar a agenda"
ATO_DE_PUBLICAR_A_AGENDA = "Publicar a agenda"


def situacao_da_agenda(f):
    """A providência da agenda da Etapa, ou `None` (167, T-023). Pura.

    `f` traz `participantes` (as inscrições que participam, do panorama da distribuição), `agenda`
    (o `EstadoDaAgenda`, ou `None` quando a Etapa não tem agenda) e as duas rotas, `url_de_montar`
    e `url_de_conferir`, vazias para quem não as abre.

    **Só a Etapa com agenda pede agenda** (D-001 da `167`): a Etapa que exige comparecimento é a
    que tem agenda configurada, e não há caixa no Edital que diga isso. Sem configuração não há
    providência — dizer "configure a agenda" de toda Etapa cobraria da prova escrita o que só a
    entrevista tem.

    **Montar é o que a conferência exige antes de publicar**: todo participante com horário, e
    nenhum horário de quem não participa mais (`conferir._impedimentos`). Enquanto falta um dos
    dois, a providência é montar, e o link leva à montagem, onde os dois se resolvem. Os outros
    impedimentos — local da banca, dias, autoridade — são da conferência, que os diz; repeti-los
    aqui seria a segunda regra que esta derivação recusa.

    **Publicada, nada**: depois da publicação, quem passou a participar se inclui por ato
    individual (entrega C), e a tela da agenda publicada é que o diz. A ausência no dia nunca é
    daqui (FR-7250): continua sendo a Ocorrência.
    """
    agenda = f.get("agenda")
    participantes = set(f.get("participantes") or ())
    if agenda is None or not participantes:
        return None
    if agenda.publicada:
        # **Quem passou a participar depois da publicação** (196, FR-9821, linha 37): entra por ato
        # individual, no painel da agenda publicada, e nenhuma lista o cobrava.
        sem_horario = len(participantes - set(agenda.agendados))
        if not sem_horario:
            return None
        return _c(
            PENDENTE,
            natureza=AGENDA,
            ato=f"Incluir {_n(sem_horario, 'pessoa', 'pessoas')} na agenda publicada",
            responsavel=CONDUZ,
            url=f.get("url_da_publicada") or "",
            contagem=sem_horario,
        )
    agendados = set(agenda.agendados)
    sem_horario = len(participantes - agendados)
    sem_participar = len(agendados - participantes)
    nota = f"{len(participantes) - sem_horario} de {len(participantes)} com horário"
    if sem_horario or sem_participar:
        razoes = []
        if sem_horario:
            razoes.append(_n(sem_horario, "pessoa sem horário", "pessoas sem horário"))
        if sem_participar:
            razoes.append(
                _n(
                    sem_participar,
                    "horário de quem não participa mais",
                    "horários de quem não participa mais",
                )
            )
        return _c(
            PENDENTE,
            natureza=AGENDA,
            ato=ATO_DE_MONTAR_A_AGENDA,
            responsavel=CONDUZ,
            url=f.get("url_de_montar") or "",
            contagem=sem_horario or sem_participar,
            nota=f"{nota} · {' e '.join(razoes)}" if sem_participar else nota,
        )
    return _c(
        PENDENTE,
        natureza=AGENDA,
        ato=ATO_DE_PUBLICAR_A_AGENDA,
        responsavel=CONDUZ,
        url=f.get("url_de_conferir") or "",
        nota=nota,
    )


def situacao_da_etapa_no_perfil(edital, *, participantes, consolidadas, reavaliacoes=0):
    """A célula da Etapa num Perfil, a partir da do Edital e da partição do Perfil (D-013).

    A Etapa vale para o Edital inteiro, e a distribuição também. O Perfil só muda duas leituras: se
    ninguém dele participa, não se aplica; se todos os dele estão consolidados, está feita para
    ele — ainda que outro Perfil tenha trabalho em aberto na mesma Etapa.
    """
    if edital.situacao in (NAO_SE_APLICA, DEPOIS, IMPEDIDO, AGUARDA):
        return edital
    if not participantes:
        return _c(NAO_SE_APLICA, natureza=ETAPA, nota="nenhuma inscrição deste Perfil participa")
    nota = f"{consolidadas} de {participantes} consolidadas"
    if consolidadas >= participantes and not reavaliacoes:
        return _c(FEITO, natureza=ETAPA, nota=nota, url=edital.url)
    return replace(edital, nota=nota)


def feita(celula):
    """O ponto anterior está resolvido para quem vem depois: feito, ou não se aplica."""
    return celula is not None and celula.situacao in (FEITO, NAO_SE_APLICA)


def situacao_da_relacao(f):
    """A relação de habilitados de uma lista, num marco por sorteio (FR-4065).

    `f`: `congelada`, `projetados`, `diagnostico` (da relação congelada que nunca sorteará),
    `habilitacao` (a célula da Etapa de habilitação, ou `None`), `inscricoes_em_curso` (frase),
    `congelar_inviavel` (o aviso da `102`, ou `None`), `url`.
    """
    url = f.get("url") or ""
    if f.get("congelada"):
        diagnostico = f.get("diagnostico")
        if diagnostico and diagnostico.get("na_anulacao"):
            # A relação nova da anulação não se sucede: a cadeia só aceita uma (021, FR-054).
            return _c(
                IMPEDIDO,
                natureza=RELACAO,
                ato="Anular e sortear de novo",
                responsavel=CONDUZ,
                razao=(
                    "a relação nova desta anulação não serve para a extração do Edital, e publicar "
                    "outra não resolve"
                ),
                url=url,
                quem_resolve=RETIFICA if diagnostico.get("volta_para") else "",
            )
        if (
            diagnostico
            and diagnostico.get("metodo_retificado")
            and not diagnostico.get("falta_retificar")
            and f.get("inscricoes_em_curso")
        ):
            return _c(
                AGUARDA,
                natureza=RELACAO,
                ato="Congelar a relação sucessora",
                razao=(
                    "a extração foi trocada por Retificação, e a relação nova só pode ser "
                    "publicada depois do fim das inscrições"
                ),
                url=url,
                ate=f.get("fim_das_inscricoes"),
                origem=ORIGEM_FIM_DAS_INSCRICOES,
            )
        if diagnostico and diagnostico.get("metodo_retificado"):
            # Já retificado, o passo que falta é de quem conduz — a não ser que a extração nova
            # também não sirva a uma relação congelada agora (102, FR-2661).
            de_novo = diagnostico.get("falta_retificar")
            return _c(
                OBSOLETO,
                natureza=RELACAO,
                ato="Congelar a relação sucessora",
                responsavel=CONDUZ,
                razao=(
                    "a extração foi trocada por Retificação, e a relação congelada continua presa "
                    "à antiga: "
                    + (
                        "a extração nova também não serve, e o caminho começa por outra Retificação"
                        if de_novo
                        else "falta publicar a relação nova"
                    )
                ),
                url=url,
                quem_resolve=RETIFICA if de_novo else "",
            )
        if diagnostico:
            return _c(
                OBSOLETO,
                natureza=RELACAO,
                ato="Congelar a relação sucessora",
                responsavel=CONDUZ,
                razao=(
                    "a relação congelada não sorteará com a extração declarada: a extração é "
                    "anterior ao congelamento, e o caminho começa por uma Retificação"
                ),
                url=url,
                quem_resolve=RETIFICA,
            )
        return _c(FEITO, natureza=RELACAO, nota=_n(f.get("participantes"), "participante"), url=url)
    habilitacao = f.get("habilitacao")
    if habilitacao is not None and not feita(habilitacao):
        return _c(
            DEPOIS,
            natureza=RELACAO,
            razao="a relação só admite quem habilitou na Etapa de habilitação, ainda não feita",
        )
    if not f.get("projetados"):
        return _c(
            NAO_SE_APLICA,
            natureza=RELACAO,
            nota="ninguém concorre por esta lista",
            razao="não há universo a comprometer aqui",
        )
    if f.get("inscricoes_em_curso"):
        return _c(
            AGUARDA,
            natureza=RELACAO,
            ato="Congelar a relação",
            razao=f["inscricoes_em_curso"],
            url=url,
            ate=f.get("fim_das_inscricoes"),
            origem=ORIGEM_FIM_DAS_INSCRICOES,
        )
    inviavel = f.get("congelar_inviavel")
    if inviavel:
        return _c(
            IMPEDIDO,
            natureza=RELACAO,
            ato="Congelar a relação",
            responsavel=CONDUZ,
            razao=(
                f"congelar hoje condenaria o sorteio: a extração declarada é de "
                f"{_data(inviavel.get('dia'))}, e o caminho é retificá-la"
            ),
            url=url,
            quem_resolve=RETIFICA,
            # O congelamento é aceito (102, FR-2659): é aviso, e não recusa.
            advertencia=True,
        )
    return _c(
        PENDENTE,
        natureza=RELACAO,
        ato="Congelar a relação",
        responsavel=CONDUZ,
        url=url,
        contagem=f.get("projetados"),
    )


def situacao_da_semente(f):
    """A semente do marco — comum às listas dele (FR-4066).

    `f`: `alguma_congelada`, `a_congelar` (uma função que devolve quantas listas deste marco, e
    quantas de outra vaga com a mesma extração, têm relação que quem conduz já pode congelar),
    `observada`, `recusa` (`{"causa", "detalhe"}` da cadeia consumida ou da declaração),
    `ocorre_em`, `agora`, `referencia`, `url`.

    **A falha de acesso à fonte não muda nada** (contrato §5): nada é gravado, e quem tentou
    continua diante da mesma providência, que se tenta de novo.
    """
    url = f.get("url") or ""
    if f.get("observada"):
        return _c(FEITO, natureza=SEMENTE, nota=f.get("referencia") or "", url=url)
    if f.get("sem_instante"):
        return _c(
            IMPEDIDO,
            natureza=SEMENTE,
            ato="Realizar o sorteio",
            responsavel=CONDUZ,
            razao=(
                "a extração observada não diz desde quando vale, ou está "
                "indisponível, e o sorteio seria recusado"
            ),
            url=url,
        )
    if not f.get("alguma_congelada"):
        return _c(DEPOIS, natureza=SEMENTE, razao="nenhuma relação deste marco está congelada")
    recusa = f.get("recusa")
    if recusa:
        return _c(
            IMPEDIDO,
            natureza=SEMENTE,
            ato="Observar a extração",
            responsavel=CONDUZ,
            razao=_frase(recusa.get("detalhe") or ""),
            url=url,
            quem_resolve=RETIFICA,
        )
    ocorre_em, agora = f.get("ocorre_em"), f.get("agora")
    if ocorre_em is not None and agora is not None and ocorre_em > agora:
        return _c(
            AGUARDA,
            natureza=SEMENTE,
            ato="Observar a extração",
            razao=f"a extração {f.get('referencia') or ''} está prevista para {_data(ocorre_em)}",
            url=url,
            ate=ocorre_em,
            origem=ORIGEM_EXTRACAO,
        )
    aqui, noutra = f["a_congelar"]() if f.get("a_congelar") else (0, 0)
    if aqui or noutra:
        # **Congelar vem primeiro** (142, FR-4910). A relação congelada depois dos números não
        # sorteia, e *Pendente* as duas mandava praticá-las "em qualquer ordem": obter a semente
        # antes condenava a lista que faltava. É orientação, e não recusa: o comando e o botão da
        # tela do sorteio continuam como estavam (a decisão de 10/11 sobre a observação).
        return _c(
            DEPOIS,
            natureza=SEMENTE,
            ato="Observar a extração",
            razao=(
                f"falta congelar a relação de {_n(aqui, 'lista', 'listas')}"
                if aqui
                else f"falta congelar a relação de {_n(noutra, 'lista', 'listas')} de outra vaga "
                "com a mesma extração"
            ),
        )
    return _c(
        PENDENTE,
        natureza=SEMENTE,
        ato="Observar a extração",
        responsavel=CONDUZ,
        nota=f.get("referencia") or "",
        url=url,
    )


def situacao_do_sorteio(f):
    """O sorteio de uma lista (FR-4067). `f`: `relacao`, `semente` (células), `ordem` (a célula da
    ordem do indicador da condução), `extracao_retificada` (a relação é da extração antiga) e
    `url`."""
    relacao, semente, ordem = f["relacao"], f["semente"], f.get("ordem") or {}
    url = f.get("url") or ""
    estado = ordem.get("estado")
    if estado == "feito":
        return _c(FEITO, natureza=SORTEIO, nota=ordem.get("nota") or "", url=url)
    if estado == "obsoleto":
        if not f.get("anulavel"):
            # A tela só oferece a anulação com a relação sucessora e uma ocorrência nova (021):
            # o passo 1 dela é retificar, e dizer "anule" mandaria a uma tela sem o botão.
            return _c(
                IMPEDIDO,
                natureza=SORTEIO,
                ato="Anular e sortear de novo",
                responsavel=CONDUZ,
                razao=(
                    "a relação que originou o sorteio foi sucedida, e anular exige a relação nova "
                    "e uma extração nova"
                ),
                url=url,
                quem_resolve=RETIFICA,
            )
        return _c(
            OBSOLETO,
            natureza=SORTEIO,
            ato="Anular e sortear de novo",
            responsavel=CONDUZ,
            razao="a relação que originou o sorteio foi sucedida",
            url=url,
        )
    if relacao.situacao == NAO_SE_APLICA:
        return _c(NAO_SE_APLICA, natureza=SORTEIO, nota="ninguém concorre por esta lista")
    if relacao.situacao == OBSOLETO:
        return _c(
            IMPEDIDO,
            natureza=SORTEIO,
            ato="Realizar o sorteio",
            responsavel=CONDUZ,
            razao=(
                "a relação congelada está presa à extração antiga, e o sorteio seria recusado"
                if f.get("extracao_retificada")
                else "a extração é anterior ao congelamento da relação, e o sorteio seria recusado"
            ),
            url=url,
            # Quem destrava a relação destrava o sorteio dela.
            quem_resolve=relacao.quem_resolve or CONDUZ,
        )
    if relacao.situacao != FEITO or semente.situacao != FEITO:
        return _c(
            DEPOIS,
            natureza=SORTEIO,
            razao=("falta congelar a relação" if relacao.situacao != FEITO else "falta a semente"),
        )
    return _c(PENDENTE, natureza=SORTEIO, ato="Realizar o sorteio", responsavel=CONDUZ, url=url)


def situacao_da_ordem(f):
    """A ordem de uma lista num marco por pontuação (FR-4068).

    `f`: `celula` (a da ordem no indicador da condução), `faltam` (nomes das Etapas que a ordem lê e
    que ainda não estão feitas no Perfil), `vazia` (nenhuma inscrição concorre pela lista).

    ***Depois* enquanto as Etapas não estão feitas** (o `G-01` do estudo): emiti-la antes delas
    grava uma ordem que envelhece quando os resultados chegam, e a sucessão exige motivo. Desde a
    `128`, o comando recusa a ordem sem nenhum Resultado; esta derivação é mais estrita (diz
    *Depois* também para a parcial, que o comando aceita), e por isso nunca diz *Pendente* para o
    que ele recusa (`test_o_andamento_nunca_diz_pendente_para_a_ordem_que_o_comando_recusa`).

    **A lista em que ninguém concorre continua providência, e diz o que ela é** (135, D-001,
    FR-4671). A ordem vazia é ato normativo — emiti-la declara que ninguém concorreu —, e a
    providência igual à de uma lista com quem concorre fazia ler "há uma classificação a fazer" (o
    C08 do estudo de 09/11). A lista vazia só muda o texto e o dado: *Depois* e a recusa continuam
    decidindo (FR-4676).
    """
    celula = f.get("celula") or {}
    estado, url = celula.get("estado"), celula.get("url") or ""
    vazia = bool(f.get("vazia"))
    nota_da_vazia = f.get("nota_da_vazia") or NOTA_DA_LISTA_VAZIA
    faltam = f.get("faltam") or []
    espera = f.get("espera") or ""
    if estado == "feito":
        return _c(FEITO, natureza=ORDEM, nota=celula.get("nota") or "", url=url)
    if estado == "obsoleto" and faltam:
        # **A sucessora espera o que a primeira ordem esperaria** (141, FR-4830, D-001, D-002). Este
        # ramo devolvia "Emitir a ordem sucessora" antes de olhar `faltam`: no C08, deferido o
        # recurso que reabilita, o GPS mandava emitir a ordem ao lado da Análise de títulos que
        # faltava ao reabilitado — uma sucessora parcial, que nasce para ser sucedida, e por cima
        # dela o corte que deixava ele fora da faixa. *Depois*, e não *Obsoleto* sem ato: o
        # obsoleto é a praticar, e entraria no nível 1 como providência sem ato.
        return _c(
            DEPOIS,
            natureza=ORDEM,
            razao=(
                f"a ordem sucessora lê {_lista_de_nomes(faltam)}, que ainda "
                f"{'não está feita' if len(faltam) == 1 else 'não estão feitas'}; a vigente "
                "continua produzindo efeito"
            ),
            vigente_para_tras=True,
        )
    if espera and estado in ("obsoleto", "falta"):
        # **O comando recusa a lista vazia com alguém ainda à espera** (265), e a derivação não
        # oferece o que ele recusa.
        return _c(DEPOIS, natureza=ORDEM, razao=espera, vigente_para_tras=estado == "obsoleto")
    if estado == "obsoleto":
        return _c(
            OBSOLETO,
            natureza=ORDEM,
            ato=ATO_DA_SUCESSORA_VAZIA if vazia else "Emitir a ordem sucessora",
            responsavel=CONDUZ,
            razao="a regra ou o universo mudaram depois da emissão",
            url=url,
            nota=nota_da_vazia if vazia else "",
            lista_vazia=vazia,
        )
    if estado == "nao_se_aplica":
        return _c(NAO_SE_APLICA, natureza=ORDEM, nota=celula.get("nota") or "")
    if faltam:
        return _c(
            DEPOIS,
            natureza=ORDEM,
            razao=f"a ordem lê {_lista_de_nomes(faltam)}, que ainda não está feita"
            if len(faltam) == 1
            else f"a ordem lê {_lista_de_nomes(faltam)}, que ainda não estão feitas",
        )
    if vazia:
        return _c(
            PENDENTE,
            natureza=ORDEM,
            ato=ATO_DA_ORDEM_VAZIA,
            responsavel=CONDUZ,
            url=url,
            nota=nota_da_vazia,
            lista_vazia=True,
        )
    return _c(PENDENTE, natureza=ORDEM, ato="Emitir a ordem", responsavel=CONDUZ, url=url)


def leitura_da_definitiva(*, edital, marco, ato, lista_id, at, preliminar):
    """A aferição da publicação deste ato, como a célula do resultado e a tela do corte a leem.

    `{"nivel", "codigo", "mensagem", "ate"}`. `ate` é o fim do prazo recursal quando a recusa é a
    janela aberta — a mesma data que a mensagem escreve, que a própria aferição devolve (133,
    FR-4546). Uma leitura só, para que o corte e o resultado não digam prazos diferentes.
    """
    from processo_seletivo.divulgacao.domain import publicabilidade
    from processo_seletivo.shared.api.problems import DomainError

    marco_id = str((marco or {}).get("id"))
    try:
        afericao = publicabilidade.aferir(
            edital=edital,
            marco_id=marco_id,
            ato=ato,
            natureza="DEFINITIVA" if preliminar else "",
            lista_id=lista_id,
            at=at,
        )
        return {
            "nivel": afericao.nivel,
            "codigo": afericao.codigo,
            "mensagem": afericao.mensagem,
            "ate": afericao.ate,
        }
    except DomainError as recusa:
        return {
            "nivel": publicabilidade.IMPEDIMENTO,
            "codigo": recusa.code,
            "mensagem": recusa.detail,
            "ate": None,
        }


def espera_do_corte(marco, *, divulgado, definitiva):
    """`None`, ou `{"ate", "razao"}` quando o corte desta lista deve esperar o prazo de recurso
    (133, FR-4541, FR-4546, D-003). Pura.

    **Recomendação, e não impedimento** (R2 do usuário). O domínio aceita o corte a qualquer
    momento depois da ordem; o que o estudo de 07/11 mediu é o custo de cortar cedo: no Edital 900 o
    recurso deferido em 13/12 tornou obsoleto o corte que o cartão mandara emitir em 09/12, e a
    sucessão exigiu motivo. **Lê a aferição da definitiva**, que a célula do resultado já lê — uma
    segunda conta do prazo divergiria na primeira mudança dele.

    `divulgado`: o resultado da lista já tem publicação. `definitiva`: a aferição da definitiva,
    `{"nivel", "codigo", "mensagem", "ate"}`, quando há preliminar; `None` quando não há.
    """
    from processo_seletivo.divulgacao.domain import publicabilidade as p

    janela = (marco or {}).get("appealWindow") or {}
    if not janela.get("admits"):
        return None
    if not divulgado:
        return {
            "ate": None,
            "razao": (
                "O prazo de recurso começa com a divulgação do resultado, e um recurso deferido "
                "obrigaria a definir de novo, com motivo"
            ),
        }
    if not definitiva or definitiva.get("nivel") != p.IMPEDIMENTO:
        return None
    if definitiva.get("codigo") not in (
        p.JANELA_ABERTA,
        p.RECURSO_PENDENTE,
        p.REAVALIACAO_PENDENTE,
        p.PROVIDENCIA_PENDENTE,
    ):
        return None
    ate = definitiva.get("ate")
    return {
        "ate": ate,
        "razao": (
            (
                f"Aguarde o fim do prazo de recurso, até {_data(ate)}"
                if ate
                else "Aguarde os recursos"
            )
            + ": um recurso deferido obrigaria a definir de novo, com motivo"
        ),
    }


def espera_da_lista(*, edital, marco, lista_id, at, publicada=None, definitiva=None):
    """A espera do corte de uma lista, lida do banco: a regra única da tela do corte e do andamento
    (133, FR-4546). `None` quando o corte não espera.

    `publicada` é a publicação vigente da lista, quando quem chama já a tem; `definitiva`, a
    aferição da definitiva já lida, para não aferir duas vezes. **A publicação vigente pode ser a de
    um ato anterior** — a preliminar continua sendo do marco depois de a ordem sucessora sair, e o
    prazo recursal continua correndo dela; por isso a aferição é feita sobre o ato vigente, com a
    natureza da definitiva, e não sobre o publicado (o que a revisão do PR #432 acusou).
    """
    from processo_seletivo.classificacao.application.selectors import ato_vigente
    from processo_seletivo.divulgacao.application.selectors import vigente_do_marco

    if not ((marco or {}).get("appealWindow") or {}).get("admits"):
        return None
    marco_id = str(marco.get("id"))
    if publicada is None:
        publicada = vigente_do_marco(edital=edital, marco_id=marco_id, lista_id=lista_id)
    if publicada is None:
        return espera_do_corte(marco, divulgado=False, definitiva=None)
    if publicada.natureza != "PRELIMINAR":
        return None
    if definitiva is None:
        ato = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
        if ato is None:
            return None
        definitiva = leitura_da_definitiva(
            edital=edital, marco=marco, ato=ato, lista_id=lista_id, at=at, preliminar=True
        )
    return espera_do_corte(marco, divulgado=True, definitiva=definitiva)


def ordem_para_tras(ordem):
    """A ordem vigente está para trás: obsoleta, ou à espera da sucessora (141, FR-4833).

    A pergunta é de quem lê a ordem para decidir o que vem depois dela — o resultado. A situação
    sozinha não basta desde que a sucessora com Etapa por fazer passou a ser *Depois*.
    """
    return ordem is not None and (ordem.situacao == OBSOLETO or ordem.vigente_para_tras)


#: A razão do corte que espera o reabilitado (141, UX-341).
REINGRESSO_NO_CORTE = (
    "há inscrição reabilitada por recurso ainda sem resultado numa Etapa deste marco: o corte "
    "espera a consolidação dela e a ordem sucessora"
)


def situacao_do_corte(f):
    """O corte de uma lista (FR-4069). `f`: `celula` (do indicador), `ordem` (a célula da ordem ou
    do sorteio, já derivada), `espera` (de `espera_do_corte`, ou `None`), `reingresso` (há inscrição
    reabilitada por recurso sem resultado numa Etapa do marco).

    **O reingresso pendente segura o corte nas duas formas** (141, FR-4835, FR-4836, D-003). É a
    pergunta com que a publicação recusa (`publicabilidade.reingressos_pendentes`), e pela mesma
    razão: emitir agora produziria o mesmo ato incompleto. A ordem à espera já segurava o corte;
    faltavam a sucessora parcial que a tela aceita (128) e o corte que o reingresso tornou obsoleto.
    """
    celula = f.get("celula") or {}
    estado, url = celula.get("estado"), celula.get("url") or ""
    reingresso = bool(f.get("reingresso"))
    if estado == "nao_se_aplica":
        return _c(NAO_SE_APLICA, natureza=CORTE, nota=celula.get("nota") or "")
    if estado == "feito":
        return _c(FEITO, natureza=CORTE, url=url)
    if estado == "obsoleto" and reingresso:
        return _c(
            DEPOIS,
            natureza=CORTE,
            razao=f"o corte vigente está para trás, e {REINGRESSO_NO_CORTE}",
        )
    if estado == "obsoleto":
        return _c(
            OBSOLETO,
            natureza=CORTE,
            ato="Emitir a geração sucessora do corte",
            responsavel=CONDUZ,
            razao="o corte vigente está para trás",
            url=url,
        )
    ordem = f.get("ordem")
    if ordem is not None and ordem.situacao == NAO_SE_APLICA:
        return _c(NAO_SE_APLICA, natureza=CORTE, nota="ninguém concorre por esta lista")
    if ordem is None or ordem.situacao != FEITO:
        return _c(DEPOIS, natureza=CORTE, razao="o corte lê a ordem, que ainda não está vigente")
    if reingresso:
        return _c(DEPOIS, natureza=CORTE, razao=REINGRESSO_NO_CORTE)
    espera = f.get("espera")
    if espera:
        # Sem responsável: ninguém precisa agir agora, e por isso a espera não é "sua" (FR-4543).
        return _c(
            AGUARDA,
            natureza=CORTE,
            ato="Emitir o corte",
            razao=espera["razao"],
            url=url,
            ate=espera.get("ate"),
            origem=ORIGEM_PRAZO_RECURSAL,
            recomendacao=True,
        )
    return _c(PENDENTE, natureza=CORTE, ato="Emitir o corte", responsavel=CONDUZ, url=url)


def _esperam_a_verificacao(quantas):
    return f"{_n(quantas, 'inscrição ainda espera', 'inscrições ainda esperam')} a verificação"


def situacao_da_apuracao(f):
    """A apuração da ocupação de uma lista (FR-4069, FR-4070, D-014).

    `f`: `celula` (do indicador), `ordem`, `corte` (a célula do corte, no marco que corta),
    `governada` (a célula da Etapa governada no Perfil, ou `None`), `nome_da_governada`, `esperam`
    (quantas da lista a verificação ainda retém, onde apurar cederia a vaga delas).

    **No marco que corta, a apuração espera o corte** (D-018). O domínio a aceita antes, mas os
    titulares saem de quem a faixa alcançou: sem corte não há faixa, a apuração conta todas as vagas
    como faltando, e a convocação manda pedir a faixa seguinte de um corte que não existe — o beco
    `J-06` do estudo.
    """
    celula = f.get("celula") or {}
    estado, url = celula.get("estado"), celula.get("url") or ""
    if estado == "nao_se_aplica":
        return _c(NAO_SE_APLICA, natureza=APURACAO, nota=celula.get("nota") or "")
    if estado == "feito":
        return _c(FEITO, natureza=APURACAO, url=url)
    governada = f.get("governada")
    if estado == "obsoleto" and governada is not None and not feita(governada):
        return _c(
            DEPOIS,
            natureza=APURACAO,
            razao="a apuração está para trás, e a sucessora espera a Etapa governada pela faixa",
        )
    # **A lista que cede a vaga pelo saldo espera a verificação dela** (225, FR-12768): o comando
    # recusa essa apuração, e oferecê-la seria conduzir à recusa.
    esperam = f.get("esperam") or 0
    if estado == "obsoleto" and esperam:
        return _c(DEPOIS, natureza=APURACAO, razao=_esperam_a_verificacao(esperam))
    if estado == "obsoleto":
        return _c(
            OBSOLETO,
            natureza=APURACAO,
            ato=SUCEDER_APURACAO,
            responsavel=CONDUZ,
            razao="a apuração vigente está para trás",
            url=url,
        )
    ordem = f.get("ordem")
    if ordem is not None and ordem.situacao == NAO_SE_APLICA:
        return _c(NAO_SE_APLICA, natureza=APURACAO, nota="ninguém concorre por esta lista")
    if ordem is None or ordem.situacao != FEITO:
        return _c(
            DEPOIS, natureza=APURACAO, razao="a apuração lê a ordem, que ainda não está vigente"
        )
    corte = f.get("corte")
    if corte is not None and not feita(corte):
        return _c(
            DEPOIS,
            natureza=APURACAO,
            razao=(
                "a apuração conta quem a faixa do corte alcançou, e o corte desta lista ainda não "
                "está vigente"
            ),
        )
    if governada is not None and not feita(governada):
        nome = f.get("nome_da_governada") or "a Etapa governada pela faixa"
        return _c(
            DEPOIS,
            natureza=APURACAO,
            razao=(
                f"quem ocupa é quem habilitou em {nome}, governada pela faixa, que ainda não está "
                "feita: apurar agora apuraria ninguém"
            ),
        )
    if esperam:
        return _c(DEPOIS, natureza=APURACAO, razao=_esperam_a_verificacao(esperam))
    return _c(PENDENTE, natureza=APURACAO, ato="Apurar a ocupação", responsavel=CONDUZ, url=url)


def situacao_do_resultado(f):
    """A divulgação do resultado de uma lista (FR-4071, FR-4072, D-008, D-009).

    `f`: `celula` (a da publicação no indicador), `ordem`, `definitiva` (a aferição da definitiva,
    quando a vigente é preliminar: `{"nivel", "codigo", "mensagem"}`), `url_da_previa`.

    **O que foi divulgado é dado, e decide** (135, FR-4677 a FR-4679): a célula leva `divulgado`
    em toda situação, e o ramo do preliminar é escolhido por ele, e não pela palavra na nota. A
    situação é a de antes em todos os casos (D-002): o preliminar segue a pendência do definitivo.
    """
    divulgado = divulgado_da_celula(f.get("celula"))
    return replace(_situacao_do_resultado(f, divulgado), divulgado=divulgado)


def _situacao_do_resultado(f, divulgado):
    from processo_seletivo.divulgacao.domain import publicabilidade as p

    celula = f.get("celula") or {}
    estado, nota = celula.get("estado"), (celula.get("nota") or "")
    url = celula.get("url") or ""
    previa = f.get("url_da_previa") or url
    ordem = f.get("ordem")
    # **A ordem obsoleta vem antes da publicação feita** (133, FR-4550, CV-04). Com a preliminar
    # publicada, este teste olhava só `estado != "feito"`, e a célula caía em "publicar a
    # definitiva" — que o comando recusa pela mesma ordem obsoleta.
    if ordem_para_tras(ordem):
        return _c(
            DEPOIS,
            natureza=RESULTADO,
            razao="a ordem vigente está para trás: o ato sucessor vem antes de divulgar",
        )
    afericao = f.get("afericao")
    if estado != "feito" and afericao and afericao.get("nivel") == p.IMPEDIMENTO:
        return _c(
            IMPEDIDO,
            natureza=RESULTADO,
            ato="Publicar o resultado",
            responsavel=PUBLICA,
            razao=_frase(afericao.get("mensagem") or ""),
            url=previa,
            quem_resolve=CONDUZ,
        )
    if estado == "obsoleto":
        return _c(
            OBSOLETO,
            natureza=RESULTADO,
            ato="Publicar o resultado vigente",
            responsavel=PUBLICA,
            razao="o público lê um ato anterior",
            url=previa,
        )
    if estado == "feito":
        if divulgado != PRELIMINAR:
            return _c(FEITO, natureza=RESULTADO, nota=nota, url=url)
        definitiva = f.get("definitiva")
        if not definitiva or definitiva.get("nivel") != p.IMPEDIMENTO:
            return _c(
                PENDENTE,
                natureza=RESULTADO,
                ato="Publicar o resultado definitivo",
                responsavel=PUBLICA,
                nota=nota,
                url=previa,
            )
        espera = definitiva.get("codigo") in (
            p.JANELA_ABERTA,
            p.RECURSO_PENDENTE,
            p.REAVALIACAO_PENDENTE,
            p.PROVIDENCIA_PENDENTE,
        )
        # **O preliminar já está publicado: a razão não o oferece de novo** (135, D-003, FR-4681).
        # A mensagem da aferição continua a da prévia e a do comando; aqui vale a segunda redação,
        # quando o código tem uma.
        mensagem = p.mensagem_com_o_preliminar_publicado(
            definitiva.get("codigo"), definitiva.get("ate")
        ) or (definitiva.get("mensagem") or "")
        return _c(
            AGUARDA if espera else IMPEDIDO,
            natureza=RESULTADO,
            ato="Publicar o resultado definitivo",
            responsavel="" if espera else PUBLICA,
            nota=nota,
            razao=_frase(_sem_marcacao(mensagem)),
            url=previa,
            ate=definitiva.get("ate"),
            origem=ORIGEM_PRAZO_RECURSAL,
        )
    if ordem is not None and ordem.situacao == NAO_SE_APLICA:
        return _c(NAO_SE_APLICA, natureza=RESULTADO, nota="ninguém concorre por esta lista")
    if ordem is None or ordem.situacao not in (FEITO, OBSOLETO):
        return _c(DEPOIS, natureza=RESULTADO, razao="não há ordem vigente a divulgar")
    return _c(
        PENDENTE,
        natureza=RESULTADO,
        ato="Publicar o resultado",
        responsavel=PUBLICA,
        url=previa,
    )


def _relacao(fatos, chave):
    """O endereço das pessoas que a providência conta, ou nenhum para quem não as lê (216)."""
    return (fatos.get("relacoes") or {}).get(chave, "")


def _vaga_impedida(f, *, ato, razao=None):
    """A vaga sem quem a ocupe que nenhum ato resolve agora, com a razão e a data (155, FR-6303)."""
    vaga = f["vaga"]
    return _c(
        IMPEDIDO,
        natureza=CONVOCACAO,
        ato=ato,
        responsavel=CONDUZ,
        razao=razao or _frase(vaga["frase"]),
        url=f.get("url_da_ocupacao") or f.get("url") or "",
        ate=next((i.get("ate") for i in vaga["impedimentos"] if i.get("ate")), None),
        origem=ORIGEM_IMPEDIMENTO_DA_VAGA,
    )


RETIFICAR_A_REVERSAO = "Retificar o Edital para declarar a reversão"


def nome_na_convocacao(chave, quantas, *, por_publicacao=False, sem_vencimento=False):
    """O nome de cada ato sobre pessoas convocadas (263, UX-5201).

    **Uma fonte só**, para o Centro, Minhas atividades e a tela da convocação: a chave é a da linha
    do índice (`conducao_da_convocacao.indice`). Com duas, a mesma ação teria dois nomes.
    """
    uma = quantas == 1
    # A reaberta sem vencimento também se decide, e não venceu (212).
    vencida, vencidas = ("", "") if sem_vencimento else (" vencida", " vencidas")
    return {
        "a_convocar": f"Convocar {_n(quantas, 'titular', 'titulares')}",
        "sem_comunicacao": (
            f"Registrar a publicação de {_n(quantas, 'convocação', 'convocações')}"
            if por_publicacao
            else f"Enviar {_n(quantas, 'mensagem de convocação', 'mensagens de convocação')}"
        ),
        "renuncias": (
            "Registrar a renúncia à vaga" if uma else f"Registrar {quantas} renúncias à vaga"
        ),
        "a_rever": (
            "Rever 1 não atendimento de quem enviou algo"
            if uma
            else f"Rever {quantas} não atendimentos de quem enviou algo"
        ),
        "avisos_que_nao_sairam": (
            "Ver o aviso de convocação que não saiu"
            if uma
            else f"Ver {quantas} avisos de convocação que não saíram"
        ),
        "a_conferir": f"Conferir os documentos de {_n(quantas, 'convocação', 'convocações')}",
        # Um ato para todas (251): a conferência do lote confirma as que a pessoa marcar.
        "prontas": f"Confirmar {_n(quantas, 'vaga', 'vagas')}",
        "vencidas_a_decidir": (
            f"Decidir 1 convocação{vencida}"
            if uma
            else f"Decidir, uma a uma, {quantas} convocações{vencidas}"
        ),
        "vencidas": "Registrar o não atendimento de "
        + _n(
            quantas,
            "convocação vencida sem nenhum envio",
            "convocações vencidas sem nenhum envio",
        ),
    }[chave]


def _providencias_da_vaga(f):
    """O caminho disponível da vaga sem quem a ocupe, e não "impedida" (155, UX-602).

    Ninguém mais pode ocupar a vaga, e nada impede: o ato próprio, na ocupação, com a conferência
    antes. No Edital silente há um segundo caminho (FR-6321): a Retificação que declara a reversão,
    só quando a fase a admite — o predicado da ação "Retificar" do Edital (`acoes.pode_retificar`),
    que o Leitor já consulta.
    """
    vaga = f["vaga"]
    caminhos = [
        _c(
            PENDENTE,
            natureza=APURACAO,
            ato=vaga["ato"],
            responsavel=CONDUZ,
            razao=_frase(vaga["frase"]),
            url=f.get("url_da_ocupacao") or "",
            contagem=vaga["quantidade"],
        )
    ]
    if vaga.get("silente") and f.get("retificacao_admitida"):
        caminhos.append(
            _c(
                PENDENTE,
                natureza=APURACAO,
                ato=RETIFICAR_A_REVERSAO,
                responsavel=RETIFICA,
                razao="o Edital não declara o que acontece com a vaga reservada não preenchida",
                url=f.get("url_da_retificacao") or "",
            )
        )
    return caminhos


def situacoes_da_convocacao(f):
    """`(resumo, providencias)` da convocação de uma lista (FR-4073 a FR-4076).

    `f` traz o que a tela da convocação lê: `apuracao` (a célula da apuração), `impedimento` (da
    prévia dos titulares: `{"codigo", "detalhe"}` ou `None`), `titulares`, `pendentes`,
    `por_publicacao`, `vencidos`, `em_curso` (quantas com prazo correndo) e `ate` (o vencimento mais
    próximo delas), `faltando` (a ocupar), `fila` (quantos chamáveis), `esgotou`, `corte_vigente`,
    `com_quadro`, `conferir` e `decidir` (chamadas com documento a conferir, e prontas para o
    desfecho), `individuais` (vencidas fora do não atendimento em conjunto que não estão em nenhuma
    das duas), `relacoes` (o endereço das pessoas de cada contagem), `aguardando_documentos`,
    `convocadas`, `desfechadas`, `url`, `url_da_ocupacao`; e da `208`, `renuncias` (à espera de
    registro) e `renuncia_desde` (a mais antiga).

    **Cada providência leva à seção do seu ato** (139, FR-4765), pelos ids que a tela da convocação
    já tem; a que conta pessoas convocadas, à relação delas no quadro (216, FR-12150). O impedimento
    e o *Feito* ficam sem fragmento: não há ato a alcançar.
    """
    from processo_seletivo.convocacao.domain import nomes
    from processo_seletivo.ocupacao.domain import destinacao as conta
    from processo_seletivo.ocupacao.domain.nomes import EMPATE_NA_FRONTEIRA_DO_ALVO

    url = f.get("url") or ""
    apuracao = f.get("apuracao")
    if apuracao is not None and apuracao.situacao == NAO_SE_APLICA:
        if (f.get("vaga") or {}).get("disponivel"):
            # **A lista de sorteio em que ninguém concorreu** (155, FR-6332): nunca haverá apuração
            # dela, e a vaga tem destino. Sem isto, o Centro dizia "não se aplica" e a vaga ficava
            # parada sem que ninguém fosse avisado.
            providencias = _providencias_da_vaga(f)
            return providencias[0], providencias
        if (f.get("vaga") or {}).get("estado") in (conta.IMPEDIDA, conta.REVERSAO_PELA_APURACAO):
            # **Só com vaga a ocupar**: a já destinada continua tendo impedimentos, e nada a fazer.
            # A vaga existe e o ato ainda não cabe — o prazo da eliminação corre, ou a reversão é a
            # por saldo, que o GPS não aplica aqui —, e a frase é a da ocupação.
            celula = _vaga_impedida(f, ato=f["vaga"].get("ato") or "Ocupar a vaga")
            return celula, [celula]
        return _c(NAO_SE_APLICA, natureza=CONVOCACAO, nota=apuracao.nota or ""), []
    if apuracao is None or apuracao.situacao != FEITO:
        return _c(DEPOIS, natureza=CONVOCACAO, razao="não há apuração vigente desta lista"), []
    governada = f.get("governada")
    if governada is not None and not feita(governada):
        # **A convocação chama quem habilitou na Etapa governada** (item 2 da revisão): com ela em
        # aberto, a fila não tem ninguém, e "esgotou" mandaria pedir a faixa seguinte — o `J-06`.
        nome = f.get("nome_da_governada") or "a Etapa governada pela faixa"
        return (
            _c(
                DEPOIS,
                natureza=CONVOCACAO,
                razao=f"quem é chamado é quem habilitou em {nome}, que ainda não está feita",
            ),
            [],
        )
    impedimento = f.get("impedimento") or {}
    if impedimento.get("codigo") == nomes.FORMA_DE_COMUNICACAO_NAO_DECLARADA:
        celula = _c(
            IMPEDIDO,
            natureza=CONVOCACAO,
            ato="Convocar",
            responsavel=CONDUZ,
            razao=_frase(impedimento.get("detalhe") or ""),
            url=url,
            quem_resolve=RETIFICA,
        )
        return celula, [celula]
    providencias = []
    if impedimento.get("codigo") == EMPATE_NA_FRONTEIRA_DO_ALVO:
        # **O que já foi chamado segue; só nenhuma chamada nova sai** (265): o empate é dito como
        # impedimento, com quem o resolve, e não some com o resto da página.
        providencias.append(
            _c(
                IMPEDIDO,
                natureza=CONVOCACAO,
                ato="Convocar",
                responsavel=CONDUZ,
                razao=_frase(impedimento.get("detalhe") or ""),
                url=url,
                quem_resolve=RETIFICA,
            )
        )
        f = {**f, "titulares": 0, "fila": 0, "faltando": 0, "vaga": None}
    pendentes = f.get("pendentes") or 0
    if pendentes:
        texto = nome_na_convocacao(
            "sem_comunicacao", pendentes, por_publicacao=f.get("por_publicacao")
        )
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=texto,
                responsavel=CONDUZ,
                razao="o prazo não começou a correr",
                url=com_ancora(url, "pendentes"),
                contagem=pendentes,
            )
        )
    renuncias = f.get("renuncias") or 0
    if renuncias:
        # **Antes das outras** (208, FR-11253): é a vaga que a pessoa já deixou, e nenhum outro ato
        # se admite sobre a chamada dela enquanto o registro não vem.
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("renuncias", renuncias),
                responsavel=CONDUZ,
                razao=f"à espera desde {_data_e_hora(f['renuncia_desde'])}",
                url=_relacao(f, "renuncias"),
                contagem=renuncias,
            )
        )
    a_rever = f.get("a_rever") or 0
    if a_rever:
        # **Antes de chamar a próxima** (212, FR-11620): é a vaga que pode ter saído de quem tinha
        # respondido, e cada chamada feita depois torna o conserto mais difícil.
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("a_rever", a_rever),
                responsavel=CONDUZ,
                razao="antes do registro, o sistema já tinha recebido resposta",
                url=_relacao(f, "a_rever"),
                contagem=a_rever,
            )
        )
    avisos_que_nao_sairam = f.get("avisos_que_nao_sairam") or 0
    if avisos_que_nao_sairam:
        # **Só na falha** (214, FR-11844): a pessoa pode não saber que foi convocada.
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("avisos_que_nao_sairam", avisos_que_nao_sairam),
                responsavel=CONDUZ,
                razao="o prazo já está correndo",
                url=_relacao(f, "avisos_que_nao_sairam"),
                contagem=avisos_que_nao_sairam,
            )
        )
    # **A conferência antes de qualquer desfecho** (211, FR-11550). O não atendimento vinha
    # primeiro: na auditoria de 23/12/2026, "Registrar o não atendimento de 97" acima de "Conferir
    # os documentos de 82", sobre as mesmas pessoas. A ordem de emissão é a de Minhas atividades
    # (FR-9833).
    conferir = f.get("conferir") or 0
    if conferir:
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONFERIR,
                ato=nome_na_convocacao("a_conferir", conferir),
                responsavel=CONFERE,
                url=_relacao(f, "conferir"),
                contagem=conferir,
            )
        )
    decidir = f.get("decidir") or 0
    if decidir:
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("prontas", decidir),
                responsavel=CONDUZ,
                razao="o que foi pedido pelo sistema está recebido e conferido",
                url=_relacao(f, "decidir"),
                contagem=decidir,
            )
        )
    individuais = f.get("individuais") or 0
    if individuais:
        # **Quem sai do lote não some da lista** (211, FR-11552, FR-11553): entrega em parte já
        # conferida, pendência não corrigida, ou nada exigido pelo sistema.
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao(
                    "vencidas_a_decidir", individuais, sem_vencimento=f.get("sem_vencimento")
                ),
                nota="a pessoa enviou parte do que foi pedido, ou o sistema não tem como saber se "
                "ela atendeu, ou o registro em lote não a alcança"
                if individuais == 1
                else "enviaram parte do que foi pedido, ou o sistema não tem como saber se "
                "atenderam, ou o registro em lote não as alcança",
                responsavel=CONDUZ,
                url=_relacao(f, "individuais"),
                contagem=individuais,
            )
        )
    vencidos = f.get("vencidos") or 0
    if vencidos:
        providencias.append(
            _c(
                PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("vencidas", vencidos),
                # **O que este ato faz**, e não o que a fase faz: sem a nota, o cartão dizia só
                # "Chama, com prazo, quem a apuração indicou" (achado 25 do estudo de 11/11/2026).
                nota="o prazo passou, e nada do que foi pedido chegou; registrar o não atendimento "
                "encerra a chamada, e a vaga volta à fila",
                responsavel=CONDUZ,
                url=_relacao(f, "vencidos"),
                contagem=vencidos,
            )
        )
    titulares = f.get("titulares") or 0
    if titulares:
        # Quem a banca ainda não ouviu não se chama: a convocação espera, com a frase da recusa.
        sem_banca = impedimento.get("codigo") == nomes.SEM_A_VERIFICACAO
        # Qualquer outro impedimento do gesto — a cota cuja vaga já foi destinada (155), a renúncia
        # à espera de registro (208) — é recusa: "Convocar" levaria a uma tela sem o formulário.
        providencias.append(
            _c(
                AGUARDA if sem_banca else IMPEDIDO if impedimento else PENDENTE,
                natureza=CONVOCACAO,
                ato=nome_na_convocacao("a_convocar", titulares),
                responsavel=CONDUZ,
                razao=_frase(impedimento.get("detalhe") or ""),
                url=com_ancora(url, "titulares"),
                contagem=titulares,
                convoca=True,
            )
        )
    faltando = f.get("faltando") or 0
    sem_chamada = max(faltando - (f.get("em_aberto") or 0), 0)
    if not titulares and sem_chamada:
        if f.get("fila"):
            providencias.append(
                _c(
                    PENDENTE,
                    natureza=CONVOCACAO,
                    ato=f.get("proxima") or PROXIMA_DA_FILA,
                    responsavel=CONDUZ,
                    razao=_n(sem_chamada, "vaga a ocupar", "vagas a ocupar")
                    + " sem chamada em aberto",
                    url=com_ancora(url, "fila"),
                    condicional=True,
                    # Com a fila toda chamada por outra lista não há quem chamar (223).
                    convoca=f.get("ha_quem_chamar", True),
                    contagem=sem_chamada,
                )
            )
        elif (
            f.get("esgotou")
            and f.get("corte_vigente")
            and f.get("com_quadro")
            and f.get("continuacao_admitida", True)
            # **Com a ordem inteira lida e ninguém livre que ainda possa ocupar, a faixa seguinte
            # não alcança ninguém** (155, FR-6304, UX-602): a situação da vaga diz o caminho — a
            # declaração de não preenchida, o impedimento dela, ou a reversão que a apuração aplica
            # —, e um ato por caminho. Oferecer a faixa ali mandaria pedir uma faixa vazia.
            and not f.get("vaga")
            and not f.get("faixa_vazia")
        ):
            providencias.append(
                _c(
                    PENDENTE,
                    natureza=APURACAO,
                    ato=PROXIMA_FAIXA,
                    responsavel=CONDUZ,
                    razao="não há mais quem chamar até o limite definido, e há vaga a ocupar",
                    url=f.get("url_da_ocupacao") or "",
                    condicional=True,
                    contagem=sem_chamada,
                )
            )
    em_curso = f.get("em_curso") or 0
    aguardando = f.get("aguardando_documentos") or 0
    if em_curso:
        providencias.append(
            _c(
                AGUARDA,
                natureza=CONVOCACAO,
                ato=f"Resposta de {_n(em_curso, 'convocação', 'convocações')}",
                # Com a hora, como a convocação a mostra, e com a concordância: "1 aguardam" e um
                # prazo de horas sem a hora eram o que o Centro dizia (problema novo N-02 da
                # reavaliação de 12/11/2026). **E de quem é o prazo** (160, FR-6869): "o prazo
                # corre até" lia-se como prazo da comissão, que não existe — a data é a do fim da
                # resposta do candidato, e é ela que a espera explica.
                razao=(
                    f"o prazo do candidato corre até {_data_e_hora(f.get('ate'))}"
                    + (
                        f"; {_n(aguardando, 'aguarda', 'aguardam')} documentos"
                        if aguardando
                        else ""
                    )
                    if f.get("ate")
                    # Sem data, não há prazo que o GPS saiba acompanhar (290, FR-19610).
                    else "o prazo do candidato não tem data de vencimento informada"
                ),
                url=_relacao(f, "em_curso"),
                ate=f.get("ate"),
                origem=ORIGEM_PRAZO_DO_CANDIDATO,
                contagem=em_curso,
            )
        )
    vaga = f.get("vaga") or {}
    # **O ato que a vaga pede** (155): a destinação à ampla, onde o Edital declara a reversão por
    # esgotamento, ou a declaração de não preenchida, no Edital silente e na linha geral.
    ato_da_vaga = vaga.get("ato") or "Declarar a vaga não preenchida"
    if not providencias and sem_chamada and not titulares and vaga.get("disponivel"):
        providencias.extend(_providencias_da_vaga(f))
    elif not providencias and sem_chamada and not titulares and vaga.get("reversao"):
        # **A reversão que a apuração aplica, e nenhum ato** (155, FR-6303, FR-6327): a frase diz
        # por que a vaga ainda não saiu e qual é o próximo passo, no lugar do "não há mais quem
        # chamar", que mandaria procurar um ato que esta entrega não tem.
        providencias.append(_vaga_impedida(f, ato="Ocupar a vaga"))
    elif not providencias and sem_chamada and not titulares and vaga.get("impedimentos"):
        # **O impedimento nomeado** (155, UX-602, FR-6303): qual fato impede o ato, e até quando,
        # quando há data — e não "não há mais quem chamar", que só dizia o sintoma.
        providencias.append(
            _vaga_impedida(
                f, ato=ato_da_vaga, razao="; ".join(i["frase"] for i in vaga["impedimentos"])
            )
        )
    if not providencias and sem_chamada and not titulares:
        # Vaga a ocupar e ninguém a chamar, sem faixa a ampliar (item 12 da revisão): não é
        # "feito", e nenhum ato desta tela resolve.
        providencias.append(
            _c(
                IMPEDIDO,
                natureza=CONVOCACAO,
                ato="Ocupar a vaga",
                responsavel=CONDUZ,
                razao=(
                    _n(sem_chamada, "vaga a ocupar", "vagas a ocupar")
                    + ", e não há mais quem chamar nesta lista"
                    + (
                        "; o Edital não publicou continuação além da faixa"
                        if f.get("esgotou")
                        and f.get("corte_vigente")
                        and not f.get("continuacao_admitida", True)
                        else ""
                    )
                ),
                url=url,
            )
        )
    if providencias:
        primeira = next((c for c in providencias if c.situacao in A_PRATICAR), providencias[0])
        return replace(primeira, natureza=CONVOCACAO), providencias
    convocadas = f.get("convocadas") or 0
    if not faltando and not convocadas:
        return _c(NAO_SE_APLICA, natureza=CONVOCACAO, nota="nenhuma vaga a ocupar"), []
    desfechadas = f.get("desfechadas") or 0
    nota = f"{desfechadas} de {convocadas} com desfecho" if convocadas else ""
    a_mais = f.get("a_mais") or 0
    if a_mais:
        # Nada falta fazer aqui, e a conta não fecha (212, FR-11613): dizê-lo é o que impede a
        # célula de parecer resolvida.
        nota += f"; {_n(a_mais, 'pessoa', 'pessoas')} a mais do que as vagas"
    return (
        _c(
            FEITO,
            natureza=CONVOCACAO,
            nota=nota,
            url=url,
            contagem=max(convocadas - desfechadas, 0),
        ),
        [],
    )


# ---------------------------------------------------------------------------------------------
# A composição da sequência do Perfil (FR-4103, FR-4104, D-011) — pura
# ---------------------------------------------------------------------------------------------

GRUPO_DAS_ETAPAS = "Etapas · valem para o Perfil"
GRUPO_DO_SORTEIO = "Marco · por sorteio"
GRUPO_DA_PONTUACAO = "Marco · por pontuação"
GRUPO_DA_GOVERNADA = "Etapa governada pela faixa"
GRUPO_SEM_EFEITO = "Sem efeito no GPS"


@dataclass
class Ponto:
    tipo: str
    titulo: str
    grupo: str
    marco: dict | None = None
    etapa: dict | None = None
    #: `{lista_id: Celula}`. A Etapa e a semente têm a mesma célula em todas as listas.
    celulas: dict = field(default_factory=dict)

    def celula(self, lista_id):
        return self.celulas.get(_chave(lista_id))


def _a_congelar(relacoes):
    """As relações que quem conduz já pode congelar ou refazer. A que espera uma Etapa ou uma
    Retificação não segura ninguém."""
    return [c for c in relacoes.values() if c.situacao in A_PRATICAR and not c.quem_resolve]


def por_sorteio(marco):
    return marco.get("orderProduction") == "POR_SORTEIO" or bool(marco.get("drawMethod"))


def sequencia_do_perfil(etapas, marcos, expectativa):
    """Os pontos do Perfil, na ordem da `jornada()` da `094`, sem colunas fixas (FR-4103).

    `etapas` são as do conteúdo; `marcos`, os do Perfil; `expectativa`, a do Perfil
    (`expectativa_das_etapas`). Cada ponto ainda sem células.

    **A `jornada()` precisa de um selecionado**, e aqui ele não tem papel: os estados de simulação
    que ela devolve são ignorados, e só a sequência e os tipos são lidos (R-002).

    **O marco por sorteio com Etapa de habilitação vem depois dela** (D-011). A `jornada()` o põe
    no começo, que é o certo para o sorteio que precede a análise documental; com
    `qualifyingStageId`, a relação lê o resultado da Etapa, e a ordem se inverte.
    """
    from processo_seletivo.avaliacoes.domain.previsao import forma_publicada
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.classificacao.domain.jornada import jornada

    if not marcos:
        return []
    publicadas = [
        {
            "id": str(e.get("id")),
            "name": e.get("name") or "",
            "order": e.get("order") or 0,
            "forma": forma_publicada(e),
        }
        for e in etapas
        if e.get("id")
    ]
    por_id = {e["id"]: e for e in etapas if e.get("id")}
    com_sub = [
        {**m, "sub": indice, "stages": [str(s) for s in m.get("stages") or []]}
        for indice, m in enumerate(marcos)
    ]
    brutos = jornada(publicadas, com_sub, 0)
    brutos = _habilitacao_antes_do_sorteio(brutos)
    governadas = {
        faixa.etapa_governada(m.get("cutRule"))
        for m in marcos
        if faixa.etapa_governada(m.get("cutRule"))
    }
    pontos = []
    for bruto in brutos:
        if bruto["tipo"] == "marco":
            # O marco do conteúdo, e não a cópia com `sub` que a `jornada()` recebeu: a leitura
            # encontra os pontos do marco por identidade.
            pontos.extend(_pontos_do_marco(marcos[bruto["marco"]["sub"]]))
            continue
        etapas_do_ponto = bruto.get("etapas") or [bruto["etapa"]]
        for etapa in etapas_do_ponto:
            eid = str(etapa["id"])
            if expectativa.get(eid) == SEM_EFEITO:
                grupo = GRUPO_SEM_EFEITO
            elif bruto["tipo"] == "etapa_alimentada" or eid in governadas:
                grupo = GRUPO_DA_GOVERNADA
            else:
                grupo = GRUPO_DAS_ETAPAS
            pontos.append(Ponto(ETAPA, etapa["name"], grupo, etapa=por_id.get(eid, etapa)))
    return _governadas_antes_da_apuracao(pontos)


def _habilitacao_antes_do_sorteio(brutos):
    """D-011: tira o marco por sorteio com `qualifyingStageId` do começo e o põe depois da Etapa."""
    saida = list(brutos)
    for bruto in list(saida):
        if bruto["tipo"] != "marco":
            continue
        metodo = bruto["marco"].get("drawMethod") or {}
        alvo = str(metodo.get("qualifyingStageId") or "")
        if not alvo:
            continue
        indice_da_etapa = next(
            (
                i
                for i, outro in enumerate(saida)
                if outro["tipo"] != "marco"
                and alvo in {str(e["id"]) for e in (outro.get("etapas") or [outro.get("etapa")])}
            ),
            None,
        )
        if indice_da_etapa is None or saida.index(bruto) > indice_da_etapa:
            continue
        saida.remove(bruto)
        indice_da_etapa = next(
            i
            for i, outro in enumerate(saida)
            if outro["tipo"] != "marco"
            and alvo in {str(e["id"]) for e in (outro.get("etapas") or [outro.get("etapa")])}
        )
        saida.insert(indice_da_etapa + 1, bruto)
    return saida


def _pontos_do_marco(marco):
    nome = marco.get("name") or "Marco"
    if por_sorteio(marco):
        grupo = f"{GRUPO_DO_SORTEIO} · {nome}"
        pontos = [
            Ponto(RELACAO, "Relação", grupo, marco=marco),
            Ponto(SEMENTE, "Semente", grupo, marco=marco),
            Ponto(SORTEIO, "Sorteio", grupo, marco=marco),
        ]
    else:
        grupo = f"{GRUPO_DA_PONTUACAO} · {nome}"
        pontos = [Ponto(ORDEM, "Ordem", grupo, marco=marco)]
    if marco.get("cutRule"):
        pontos.append(Ponto(CORTE, "Corte", grupo, marco=marco))
    pontos += [
        Ponto(APURACAO, "Apuração", grupo, marco=marco),
        Ponto(RESULTADO, "Resultado", grupo, marco=marco),
        Ponto(CONVOCACAO, "Convocação", grupo, marco=marco),
    ]
    return pontos


def _governadas_antes_da_apuracao(pontos):
    """A Etapa governada entra entre o corte e a apuração do marco que a alimenta (D-014).

    A `jornada()` a põe depois do marco inteiro, porque para ela o marco é um ponto só. Aqui o
    marco se abre em atos, e o que a Etapa governada decide — quem ocupa e quem é chamado — vem
    depois do corte e antes da apuração.
    """
    from processo_seletivo.classificacao.domain import faixa

    saida = list(pontos)
    for ponto in list(saida):
        if ponto.tipo != ETAPA or ponto.grupo != GRUPO_DA_GOVERNADA:
            continue
        eid = str(ponto.etapa.get("id"))
        corte = next(
            (
                p
                for p in saida
                if p.tipo == CORTE and faixa.etapa_governada(p.marco.get("cutRule")) == eid
            ),
            None,
        )
        if corte is None:
            continue
        saida.remove(ponto)
        saida.insert(saida.index(corte) + 1, ponto)
    return saida


# ---------------------------------------------------------------------------------------------
# O andamento (os objetos que a tela desenha)
# ---------------------------------------------------------------------------------------------


@dataclass
class PerfilNoAndamento:
    perfil: dict
    forma: str
    listas: list
    pontos: list
    inscritos: int
    providencias: list = field(default_factory=list)
    resumo: str = ""
    matricula_fora: bool = False
    #: Os destinos que o cartão "Classificação" oferecia, por marco, para quem os abre (FR-4108).
    destinos: list = field(default_factory=list)

    @property
    def nome(self):
        return self.perfil.get("name") or ""

    @property
    def sem_inscricao(self):
        return not self.inscritos

    @property
    def grupos(self):
        """`[(grupo, quantos pontos)]`, na ordem, para o cabeçalho da matriz (FR-4104)."""
        saida = []
        for ponto in self.pontos:
            if saida and saida[-1][0] == ponto.grupo:
                saida[-1] = (ponto.grupo, saida[-1][1] + 1)
            else:
                saida.append((ponto.grupo, 1))
        return saida

    @property
    def linhas(self):
        """`[(rótulo da lista, [Celula por ponto])]` — a matriz aberta do Perfil."""
        return [(rotulo, [p.celula(lista) for p in self.pontos]) for lista, rotulo in self.listas]


@dataclass(frozen=True)
class Atencao:
    etapa: str
    texto: str = SEM_EFEITO_NO_GPS


@dataclass(frozen=True)
class EtapaDoEdital:
    """Uma Etapa da versão vigente, para quem lista as bases dela (161, R-004)."""

    id: str
    nome: str
    #: As inscrições que participam, pelo panorama da distribuição; `None` quando ele não foi lido
    #: (Etapa sem efeito no GPS, inscrições em curso, participação recusada): sem ele não há a conta
    #: da Mesa, e dizer "nada pendente" seria afirmar o que não se leu.
    participantes: frozenset | None = None


@dataclass
class Andamento:
    perfis: list
    providencias: list
    atencoes: list
    inscricoes: dict
    #: A matriz por lista mostra o estado da convocação e das Etapas, que só quem conduz ou audita
    #: alcança (`_edital_para_classificar`). Quem só publica resultado vê o Perfil recolhido, com o
    #: resumo, como o cartão "Classificação" lhe mostrava a presença (D-004, item 1 do code review).
    ve_a_matriz: bool = False
    #: `e_sua(celula, perfil)`: a regra de "sua" do nível 1, para as transições (FR-4090).
    e_sua: object = None
    #: `pode_praticar(celula, perfil)`: se a tela do ato aceitaria a pessoa — difere de `e_sua` só
    #: para o Gestor num Processo com presidência ativa (196, R-002).
    pode_praticar: object = None
    #: O `Alcance` com que o andamento foi lido. O Centro (136) diz o papel da pessoa por ele, e
    #: recalculá-lo consultaria de novo a comissão e a Retificação.
    alcance: object = None
    #: A passagem ao setor (153), que o bloco da fase Conclusão desenha; `None` sem pessoa apta.
    formalizacao: object = None
    #: As Etapas da versão vigente, com as inscrições que participam de cada uma (161, R-004). "Quem
    #: faz o quê" lista cada Etapa, ainda sem trabalho, e conta a Mesa pelos participantes que o
    #: panorama já devolveu — reler o conteúdo ou o panorama custaria consultas por Etapa.
    etapas: list = field(default_factory=list)
    #: `{marco: {"vagas", "a_congelar"}}`: quantas vagas usam a extração daquele marco, e quais
    #: ainda têm relação a congelar enquanto ela não é obtida (264, FR-16808).
    extracoes: dict = field(default_factory=dict)

    # A apresentação do nível 1 mora em `providencias.py`; estas propriedades só a expõem.
    @property
    def nivel_1(self):
        from processo_seletivo.interface import providencias

        return providencias.Nivel1(self.providencias)


# ---------------------------------------------------------------------------------------------
# A leitura (a única parte que toca o banco)
# ---------------------------------------------------------------------------------------------

ESTADOS_COM_ANDAMENTO = ("PUBLICADO", "ENCERRADO")


@dataclass(frozen=True)
class Alcance:
    """O que a pessoa que olha pratica e abre — as mesmas portas das telas (R-009, FR-4055)."""

    conduz: bool
    consulta: bool
    publica: bool
    julga: bool
    retifica: bool
    #: O Processo aceita atos? Encerrado ou cancelado, todo comando da comissão é recusado
    #: (`ensure_processo_accepts_changes`), e nada do andamento é "seu" — ainda que se leia.
    ativo: bool = True
    #: **A condução é sua?** (196, Q-MA-1, R-002). `conduz` é a porta do domínio — o Gestor pode
    #: intervir em toda comissão da unidade —, e decide o link. Ser **seu** é outra pergunta: da
    #: presidência ativa do Processo, ou do Gestor quando o Processo não tem presidência ativa.
    #: `None` é `conduz`, para quem constrói o alcance à mão.
    responde_pela_conducao: bool | None = None
    #: **O Processo tem presidência ativa, pelo vínculo?** (code review do #647). É o que alocar
    #: exige, e a suspensão não o muda (227, FR-12901): quem conduz é a pergunta de cima. Já sabido
    #: sem consulta quando a pessoa preside, ou quando é Gestor (que lê as presidências para
    #: `responde`); `None` é "não lido", e a derivação pergunta só se precisar.
    presidencia_ativa: bool | None = None

    @classmethod
    def de(cls, ator, edital):
        from processo_seletivo.comissoes.domain.autorizacao import pode_gerir_comissao
        from processo_seletivo.interface import acoes
        from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
        from processo_seletivo.recursos.application import admitir

        # O que a pessoa pode só neste Processo (259): a página pode mostrar vários.
        ator = ator.no(edital.processo_id)
        base = pode_gerir_comissao(ator, edital.processo)
        conduz = base is not None
        responde = conduz
        presidencia_ativa = True if conduz else None
        if base is not None and base.e_sistemica:
            # O Gestor que também preside responde pela condução; o que não preside, só onde o
            # Processo não tem presidência ativa (Q-MA-1). Uma consulta, e só para o Gestor.
            presidencias = _presidencias(edital.processo)
            conduzem = {subject for subject, suspenso in presidencias if not suspenso}
            responde = not conduzem or getattr(ator, "subject", "") in conduzem
            presidencia_ativa = bool(presidencias)
        return cls(
            conduz=conduz,
            consulta=conduz or ator.can("auditoria:consultar"),
            publica=ator.can("resultado:publicar"),
            julga=ator.can(admitir.PERMISSAO),
            retifica=acoes.pode_retificar(edital, ator),
            ativo=edital.processo.status not in PROCESSO_FINAL,
            responde_pela_conducao=responde,
            presidencia_ativa=presidencia_ativa,
        )

    @property
    def responde(self):
        return self.conduz if self.responde_pela_conducao is None else self.responde_pela_conducao

    def pratica(self, responsavel):
        """O ato é **seu** — a marca SUA do Centro e a linha de Minhas atividades (R-002)."""
        if not self.ativo:
            return False
        return {
            CONDUZ: self.responde,
            PUBLICA: self.publica,
            JULGA: self.julga,
            RETIFICA: self.retifica,
        }.get(responsavel, False)

    def pode(self, responsavel):
        """A tela do ato aceitaria a pessoa — decide o link, e não a marca (R-002)."""
        if not self.ativo:
            return False
        if responsavel == CONDUZ:
            return self.conduz
        return self.pratica(responsavel)


def da_etapa(edital, ator, etapa_id, *, conteudo, panorama, resumo, minhas=0, agora=None):
    """`(a célula, as providências, sem_efeito)` de uma Etapa, para a tela da distribuição (293).

    **O leitor do Centro restrito, e não uma segunda regra**: a tela diz a situação e as ações com
    os nomes que o Centro usa. `panorama` e `resumo` são os que a tela já leu, e por isso perguntar
    aqui não custa a derivação do Edital inteiro (FR-20012). `minhas` são as avaliações que esperam
    pela própria pessoa, da carga que a tela também já leu: quem preside e avalia as tem na ordem.

    **A Etapa de que nenhum ato depende é lida como as outras**: o Centro não a cobra, e por isso
    não a deriva, mas quem abriu a tela dela veio distribuir ou consolidar. `sem_efeito` é o que a
    tela diz a mais.
    """
    from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes

    leitor = _Leitor(edital, ator, conteudo, agora or timezone.now())
    eid = str(etapa_id)
    leitor.periodo = periodo_de_inscricoes(
        leitor.conteudo, leitor.agora, suspensao=leitor.suspensao_das_inscricoes
    )
    leitor.trabalho = (
        [
            SimpleNamespace(
                natureza="avaliacao",
                chave=("avaliacao", edital.id, eid),
                quantidade=minhas,
                url=reverse("interface:minha-etapa", args=[edital.id, eid]),
            )
        ]
        if minhas
        else []
    )
    leitor.inscritos_por_perfil = {"": len(panorama["estados"])} if panorama["estados"] else {}
    leitor.etapas = [leitor.etapas_por_id[eid]] if eid in leitor.etapas_por_id else []
    leitor.lidos = {eid: (panorama, resumo)}
    sem_efeito = expectativa_das_etapas(leitor.conteudo).get(eid, SEM_EFEITO) == SEM_EFEITO
    lida = leitor._etapas_no_edital({eid: ESPERADA}).get(eid) or {}
    return lida.get("resumo"), leitor.providencias, sem_efeito


def _presidencias(processo):
    """`[(subject, acesso suspenso)]` das presidências do Processo, numa consulta (Q-MA-1; 227)."""
    from processo_seletivo.comissoes.domain import funcoes

    return list(
        funcoes.presidencias()
        .filter(processo=processo)
        .values_list("identity_subject", "acesso_suspenso")
    )


def do_edital(edital, ator, *, agora=None, em_curso=None, perfis=None, trabalho=None):
    """O andamento do Edital publicado ou encerrado, para este ator — ou `None` antes disso.

    `em_curso` são as Retificações em curso, que o detalhe já leu (103). Elas **não** viram
    providência (D-017): continuam ditas pelas frases da `104`, e servem aqui só à `104`.
    """
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from processo_seletivo.shared.api.problems import DomainError

    if edital.status not in ESTADOS_COM_ANDAMENTO:
        return None
    agora = agora or timezone.now()
    try:
        conteudo = effective_version(edital_id=edital.id, at=agora).content
    except DomainError:
        return None
    try:
        return _Leitor(edital, ator, conteudo, agora).andamento(
            em_curso=em_curso, perfis=perfis, trabalho=trabalho
        )
    except Exception:  # noqa: BLE001 — orientação não derruba a página (item 2 do code review)
        # **A orientação não pode derrubar o detalhe do Edital.** A derivação lê vinte funções de
        # outras features; um conteúdo que uma delas não espere faria o detalhe responder 500 para
        # todo papel. Sem andamento, o cartão volta a ser o de antes da 127 — e o defeito fica no
        # log, com o Edital, para ser corrigido.
        logger.exception("andamento_indisponivel", extra={"edital": str(edital.id)})
        return None


def da_lista(andamento, marco_id, lista_id, preferir=None, todas_as_listas=False, depois_de=None):
    """`(primeira em aberto desta lista, [(rótulo, célula)] das outras listas do marco, Perfil)`.

    `depois_de` é o tipo do ato que acabou de ser praticado: se ele agora espera a resposta de
    alguém, é essa a continuação da lista, e não o ato que outro papel deve ao marco (290,
    FR-19603) — convocadas doze pessoas, a tela mandava "publicar o resultado definitivo".

    É a leitura das transições (R-012). `todas_as_listas` lê o marco inteiro — a semente vale para
    todas as listas, e depois de observá-la o próximo passo é do marco, e não de uma lista (item 4
    do code review das transições); então não há "outras".
    """
    if andamento is None:
        return None, [], None
    alvo, marco_id = _chave(lista_id), str(marco_id)
    for perfil in andamento.perfis:
        pontos = [p for p in perfil.pontos if p.marco and str(p.marco.get("id")) == marco_id]
        if not pontos:
            continue
        rotulos = dict(perfil.listas)
        # **Primeiro o trecho do marco, na ordem da jornada** (FR-4090): depois do corte vem a Etapa
        # governada, se houver, e depois a apuração — e não uma Etapa que corre em paralelo, que só
        # entra se o marco não tiver nada em aberto nesta lista.
        indices = [n for n, p in enumerate(perfil.pontos) if p in pontos]
        trecho = perfil.pontos[min(indices) : max(indices) + 1]
        demais = [p for p in perfil.pontos if p.tipo == ETAPA and p not in trecho]
        listas = [lista for lista, _ in perfil.listas] if todas_as_listas else [lista_id]

        do_marco, paralelas = (
            [
                c
                for p in pontos_
                for lista in listas
                for c in [p.celula(lista)]
                if c is not None and c.em_aberto
            ]
            for pontos_ in (trecho, demais)
        )
        # Quem acabou de praticar um ato lê primeiro o que é dele nesta lista (`preferir`); sem
        # isso, o primeiro em aberto, que pode ser de outro papel.
        # Sem nada da pessoa, primeiro o que alguém pratica **no marco**, e só então o que espera
        # (133, FR-4543): depois da ordem, o que destrava a lista é divulgar, e não o corte em
        # espera. Só do trecho do marco: a Etapa paralela continua entrando só quando o marco não
        # tem nada em aberto (FR-4090 da `127`; a revisão do PR #432 acusou o atalho). **A da pessoa
        # só passa à frente do que espera**, e nunca do que alguém pratica no marco: sorteada a
        # última lista, a mensagem dizia "falta publicar a classificação" e, abaixo, "próximo:
        # designar avaliadores", de uma Etapa que o sorteio não lê. E o passo desta lista que só
        # espera as outras é dito como espera.
        espera = [
            c
            for p in trecho
            for lista in listas
            for c in [p.celula(lista)]
            if c is not None
            and c.situacao == DEPOIS
            and c.ato
            # A lista já sorteada não espera a semente: a que falta é da sucessora de outra.
            and not any(q.tipo == SORTEIO and feita(q.celula(lista)) for q in pontos)
        ]
        respostas = [
            c
            for p in pontos
            if p.tipo == depois_de
            for lista in listas
            for c in [p.celula(lista)]
            if c is not None and c.situacao == AGUARDA
        ]
        # Quem acumula papéis lê a continuação do ato antes do que deve por outro papel: convocada
        # uma lista, as outras a convocar, e não a publicação que também é dela.
        do_ato = {id(c) for p in pontos if p.tipo == depois_de for c in p.celulas.values()}
        minhas = [c for c in do_marco if preferir and preferir(c, perfil.perfil)]
        candidatas = [
            *(c for c in minhas if id(c) in do_ato),
            *respostas,
            *minhas,
            *(c for c in do_marco if c.situacao in A_PRATICAR),
            *espera,
            *(c for c in paralelas if preferir and preferir(c, perfil.perfil)),
            *do_marco,
            *paralelas,
        ]
        desta = candidatas[0] if candidatas else None
        outras = []
        for lista, rotulo in [] if todas_as_listas else perfil.listas:
            if _chave(lista) == alvo:
                continue
            # **A mesma preferência desta lista** (290, FR-19602): a primeira em aberto era a
            # publicação do definitivo, que vem antes da convocação na jornada, e a tela calava os
            # titulares que a própria pessoa tinha a chamar.
            abertas = [
                c for p in pontos for c in [p.celula(lista)] if c is not None and c.em_aberto
            ]
            minhas = [c for c in abertas if preferir and preferir(c, perfil.perfil)]
            preferidas = [
                *(c for c in minhas if id(c) in do_ato),
                *minhas,
                *(c for c in abertas if c.situacao in A_PRATICAR),
                *abertas,
            ]
            primeira = preferidas[0] if preferidas else None
            if primeira is not None:
                outras.append((rotulos.get(lista, rotulo), primeira))
        return desta, outras, perfil.perfil
    return None, [], None


class _Leitor:
    """Lê os fatos de um Edital uma vez, e monta o andamento com as regras puras acima."""

    def __init__(self, edital, ator, conteudo, agora):
        self.edital, self.ator, self.agora = edital, ator, agora
        self.conteudo = _com_os_metodos_resolvidos(conteudo)
        self.alcance = Alcance.de(ator, edital)
        self.etapas = [e for e in conteudo.get("stages") or [] if e.get("id")]
        self.etapas_por_id = {str(e["id"]): e for e in self.etapas}
        self.providencias = []
        self.atencoes = []
        self._conferencia = {}
        #: As agendas do Edital (167), lidas na primeira Etapa que as pede, e só então.
        self._agendas = None
        #: A recusa da porta da participação, `(código, frase)`, quando houve (182). Guardada na
        #: primeira: a aferição é do Edital inteiro, e repeti-la por Etapa custaria a partição de
        #: todas as inscrições a cada uma, para ouvir a mesma recusa.
        self._recusa_da_participacao = None
        #: O caminho da fila de coincidências, lido só quando um caso pendente o pede.
        self._url_da_fila = None
        #: `{marco: (a leitura da relação, {lista: Celula})}`: a semente de um marco pergunta pela
        #: relação dos que usam a mesma extração, e cada um se lê uma vez.
        self._relacoes = {}
        #: `{marco: {"vagas", "a_congelar"}}`: o que a extração de cada marco alcança (264).
        self.extracoes = {}
        #: O que `_pode_faltar_congelar` compara, lido uma vez para o Edital, e só se perguntado.
        self._congeladas = None
        self._com_inscricao = None
        #: `{etapa: (panorama, resumo)}` que a tela já leu (293): a Distribuição pergunta pela Etapa
        #: dela, e não relê o que acabou de contar.
        self.lidos = {}

    def _ler_participacao(self, ler):
        """`ler()`, ou `None` quando a porta da participação a recusa (182, sobre 127 e 138).

        **A trava da 182 é das operações, e não da leitura.** O panorama e a agenda perguntam a
        participação pela porta que distribuir e consolidar usam, e ela recusa enquanto há caso de
        CPF coincidente pendente ou ato anterior sem sucessor. Deixar a recusa subir perdia o
        andamento inteiro: a página caía no detalhe de antes da 127, sem caminho para a fila — no
        Edital em que a comissão mais precisa dele (o 101/2026 da homologação). Só essas recusas;
        qualquer outra continua sendo defeito, e chega ao log.
        """
        from processo_seletivo.coincidencias.application.divergencias import CADEIA_SEM_SUCESSOR
        from processo_seletivo.coincidencias.application.participacao import (
            CASO_PENDENTE,
            PERIODO_ABERTO,
        )
        from processo_seletivo.shared.api.problems import DomainError

        if self._recusa_da_participacao is not None:
            return None
        try:
            return ler()
        except DomainError as recusa:
            # A espera do período (193, FR-9540) é espera como a dos casos, e não defeito.
            if recusa.code not in (CASO_PENDENTE, CADEIA_SEM_SUCESSOR, PERIODO_ABERTO):
                raise
            self._recusa_da_participacao = (recusa.code, recusa.detail)
            return None

    def _fatos_da_recusa(self):
        """O que `situacoes_da_etapa` lê da recusa: a espera pelos casos ou pelo fim das
        inscrições, ou o impedimento."""
        from processo_seletivo.coincidencias.application.participacao import (
            CASO_PENDENTE,
            PERIODO_ABERTO,
        )

        codigo, frase = self._recusa_da_participacao
        if codigo == PERIODO_ABERTO:
            return {"aguarda_inscricoes": True}
        if codigo != CASO_PENDENTE:
            return {"participacao_impedida": frase}
        if self._url_da_fila is None:
            from processo_seletivo.coincidencias.application.selectors import casos_na_fila

            # O link só para quem alcança algum caso: a fila recusa os demais, e oferecer destino
            # que a autorização recusa é o `N-03` da 038.
            _, alcancados = casos_na_fila(ator=self.ator, edital=self.edital, agora=self.agora)
            self._url_da_fila = (
                reverse(
                    "interface:coincidencias-fila", args=[self.edital.processo_id, self.edital.id]
                )
                if alcancados
                else ""
            )
        return {"coincidencia_pendente": True, "url_da_fila": self._url_da_fila}

    # --- o todo ----------------------------------------------------------------------------

    @functools.cached_property
    def suspensao_das_inscricoes(self):
        """A suspensão aberta deste Edital (194, FR-9622): uma consulta, uma vez por leitura."""
        from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta

        return suspensao_aberta(self.edital.id)

    def andamento(self, *, em_curso=None, perfis=None, trabalho=None):
        """O andamento; `perfis` restringe a leitura dos marcos a esses Perfis.

        A transição de um ato (FR-4090) lê o Perfil do marco, e não o Edital inteiro (item 3 do
        code review). As Etapas continuam lidas no Edital, que é como valem.
        """
        from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes

        self.periodo = periodo_de_inscricoes(
            self.conteudo, self.agora, suspensao=self.suspensao_das_inscricoes
        )
        self.perfil_de, self.inscritos_por_perfil = self._perfis_das_inscricoes()
        # `trabalho` chega de quem leu a `104` uma vez para vários Editais (160): sem ele, cada
        # Edital relia as alocações da pessoa (revisão do #511).
        self.trabalho = (
            [o for o in trabalho if o.edital.id == self.edital.id]
            if trabalho is not None
            else self._trabalho_da_104(em_curso)
        )
        expectativa = expectativa_das_etapas(self.conteudo)
        self.expectativa_do_edital = expectativa
        self.etapas_no_edital = self._etapas_no_edital(expectativa)
        pedidos = {str(p) for p in perfis} if perfis is not None else None
        perfis = [
            self._perfil(perfil)
            for perfil in self.conteudo.get("profiles") or []
            if perfil.get("classificationMilestones")
            and (pedidos is None or str(perfil.get("id")) in pedidos)
        ]
        self._providencias_da_104(em_curso)
        formalizacao = self._providencias_da_formalizacao() if pedidos is None else None
        if pedidos is None:
            self._providencias_da_validade()
            self._providencias_da_publicacao_das_inscricoes()
            self._providencias_da_instrucao()
        return Andamento(
            perfis=perfis,
            providencias=self.providencias,
            atencoes=self.atencoes,
            ve_a_matriz=self.alcance.consulta,
            e_sua=self.e_sua,
            pode_praticar=self.pode_praticar,
            alcance=self.alcance,
            formalizacao=formalizacao,
            etapas=self._etapas_do_edital(),
            extracoes=self.extracoes,
            inscricoes={
                "estado": self.periodo.estado,
                "fim": self.periodo.fim,
                "cancelado": self.periodo.cancelado,
                "suspensa_desde": self.periodo.suspensa_desde,
                "enviadas": sum(self.inscritos_por_perfil.values()),
            },
        )

    def _perfis_das_inscricoes(self):
        """O Perfil de cada inscrição e quantas por Perfil, numa consulta para o Edital (D-013).

        **E a natureza da publicação das inscrições vigente** (196, FR-9815), na mesma consulta: a
        cobrança da publicação precisa dela em todo Edital com inscrição enviada, e uma leitura à
        parte custaria uma consulta por Edital presidido, acima dos tetos da `160` (sorteio 25 e
        pontuação 34, medidos em 18/12). A subconsulta não depende da linha: o PostgreSQL a avalia
        uma vez. Sem inscrição enviada não há linha, e não há o que cobrar.
        """
        from django.db.models import Exists, OuterRef, Subquery

        from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
        from processo_seletivo.divulgacao.models import PublicacaoDasInscricoes
        from processo_seletivo.inscricoes.models import Inscricao

        vigente = PublicacaoDasInscricoes.objects.filter(
            edital=OuterRef("edital"), sucessoras__isnull=True
        ).values("natureza")[:1]
        # Se o Edital tem algum caso de CPF coincidente: sem caso, nenhum pende, e a publicação não
        # precisa aferir a participação (a mesma razão de custo).
        caso = CasoDeCpfCoincidente.objects.filter(edital_id=OuterRef("edital"))
        perfil_de, quantas = {}, {}
        self.publicacao_das_inscricoes = None
        self.ha_caso_de_cpf = False
        for inscricao, perfil, publicada, ha_caso in (
            Inscricao.objects.filter(edital=self.edital, status=Inscricao.Status.SUBMETIDA)
            .annotate(_publicada=Subquery(vigente), _caso=Exists(caso))
            .values_list("id", "profile_id", "_publicada", "_caso")
        ):
            perfil_de[str(inscricao)] = str(perfil)
            quantas[str(perfil)] = quantas.get(str(perfil), 0) + 1
            self.publicacao_das_inscricoes = publicada
            self.ha_caso_de_cpf = ha_caso
        return perfil_de, quantas

    # --- as Etapas (no Edital inteiro, como a distribuição as lê) -------------------------

    def _etapas_do_edital(self):
        """As Etapas da versão vigente, com os participantes já lidos (161, R-004). Sem consulta."""
        saida = []
        for etapa in self.etapas:
            eid = str(etapa["id"])
            lida = self.etapas_no_edital.get(eid) or {}
            participantes = frozenset(lida["participantes"]) if lida.get("lida") else None
            saida.append(EtapaDoEdital(eid, etapa.get("name") or "", participantes))
        return saida

    def _etapas_no_edital(self, expectativa):
        from processo_seletivo.avaliacoes.application.selectors import resumo_da_etapa
        from processo_seletivo.avaliacoes.domain.conjunto import recusa_por_inscricoes_em_curso
        from processo_seletivo.resultados.application import prontidao

        em_curso = recusa_por_inscricoes_em_curso(
            self.conteudo, self.agora, suspensao=self.suspensao_das_inscricoes
        )
        governadas = etapas_governadas(self.conteudo)
        minhas = {
            str(objeto.chave[2]): objeto
            for objeto in self.trabalho
            if objeto.natureza == "avaliacao"
        }
        saida = {}
        for etapa in self.etapas:
            eid = str(etapa["id"])
            nome = etapa.get("name") or ""
            fatos = {"nome": nome, "expectativa": expectativa.get(eid, SEM_EFEITO)}
            if fatos["expectativa"] == SEM_EFEITO:
                self.atencoes.append(Atencao(nome))
                resumo, _ = situacoes_da_etapa(fatos)
                # A faixa da Lista (104) diz "Avaliar" a quem tem inscrição atribuída, e o detalhe
                # não pode calar (item 11 da revisão): a Atenção não cobra, mas a mesa existe.
                minha = minhas.get(eid)
                for celula in _avaliar_minhas(
                    {
                        "minhas": _pendentes_do_objeto(minha),
                        "url_da_mesa": minha.url if minha else "",
                    }
                ):
                    self._acrescentar(celula, onde=nome, chave=("etapa", eid, AVALIAR))
                # A agenda também: a Etapa sem efeito no GPS ainda pede comparecimento, e a agenda
                # é operacional, e não norma (D-001 da `167`). Sem panorama, a participação só é
                # lida se a Etapa tiver agenda (196: publicada também).
                agenda = None if em_curso else self._agenda(eid, resumo)
                if agenda is not None:
                    self._acrescentar(agenda, onde=nome, chave=("etapa", eid, AGENDA))
                saida[eid] = {"resumo": resumo, "estados": {}, "participantes": set()}
                continue
            url = (
                reverse("interface:distribuicao", args=[self.edital.id, eid])
                if self.alcance.conduz
                else ""
            )
            minha = minhas.get(eid)
            fatos.update(
                url=url,
                governada=eid in governadas,
                inscricoes_em_curso=_frase(em_curso.detail) if em_curso else "",
                fim_das_inscricoes=self.periodo.fim,
                minhas=_pendentes_do_objeto(minha),
                url_da_mesa=minha.url if minha else "",
            )
            panorama = {}
            if not em_curso:
                # **A faixa antes do panorama**, porque não depende dele: com a participação
                # recusada, a Etapa governada sem corte continua dizendo que espera o corte, e não
                # os casos de CPF — sem eles ela também não andaria.
                fatos["com_faixa"] = (
                    prontidao.faixas_que_governam(self.edital, eid, conteudo=self.conteudo).exists()
                    if eid in governadas
                    else True
                )
                lido, resumo_lido = self.lidos.get(eid) or (None, None)
                panorama = (
                    lido
                    or self._ler_participacao(
                        lambda etapa=etapa: prontidao.panorama_da_etapa(
                            edital=self.edital, etapa=etapa, conteudo=self.conteudo
                        )
                    )
                    or {}
                )
                if not panorama:
                    fatos.update(self._fatos_da_recusa())
            if panorama:
                resumo_da_tela = resumo_lido or resumo_da_etapa(
                    edital=self.edital, etapa=etapa, panorama=panorama
                )
                fatos.update(
                    bloqueio=panorama["bloqueio_da_etapa"],
                    participantes=resumo_da_tela.get("participantes", resumo_da_tela["inscricoes"]),
                    carentes=resumo_da_tela["carentes_abertas"],
                    # A ausente, com Resultado e sem avaliação, não espera avaliador nem avaliação:
                    # as duas contas a deixam de fora, ou a diferença a cobraria (293).
                    sem_conclusao=resumo_da_tela["sem_conclusao"] - resumo_da_tela["sem_avaliacao"],
                    paradas=resumo_da_tela["paradas"],
                    sem_quem_conclua=resumo_da_tela["sem_quem_conclua"],
                    prontas=resumo_da_tela.get("prontas", 0),
                    consolidadas=resumo_da_tela.get("consolidadas", 0),
                    reavaliacoes=resumo_da_tela.get("reavaliacoes", 0),
                )
                if alcance_da_etapa.restrita(etapa):
                    fatos.update(self._fatos_da_restrita(etapa, panorama, resumo_da_tela))
                if resumo_da_tela.get("sem_alocacao"):
                    processo_id = self.edital.processo_id
                    fatos.update(
                        sem_alocacao=True,
                        sem_presidencia=not self._presidencia_ativa(),
                        # Com o Edital: a página mostra um por vez, e as Etapas de dois Editais
                        # do mesmo Processo costumam ter o mesmo nome (250).
                        url_das_alocacoes=(
                            reverse("interface:comissao", args=[processo_id])
                            + f"?edital={self.edital.id}"
                            if self.alcance.conduz
                            else ""
                        ),
                        url_da_comissao=(
                            reverse("interface:comissao", args=[processo_id])
                            if self.alcance.conduz
                            else ""
                        ),
                    )
            fatos["fim"] = periodo_da_etapa(self.conteudo, etapa)[1]
            resumo, providencias = situacoes_da_etapa(fatos)
            for celula in providencias:
                # **Cada ato da Etapa tem a sua chave** (248, FR-15116). Com a da Etapa só, Minhas
                # atividades fundia numa linha os atos diferentes dela, como se fossem o mesmo ato
                # por duas bases, e o segundo sumia.
                self._acrescentar(
                    celula, onde=nome, chave=("etapa", eid, celula.natureza, celula.ato)
                )
            publicacao = None
            if declara_publicacao_propria(etapa) and not em_curso:
                publicacao = self._publicacao_propria(etapa)
                self._acrescentar(publicacao, onde=nome, chave=("etapa", eid, PUBLICAR_ETAPA))
                # A Etapa consolidada ainda não terminou enquanto o resultado dela não sai (185,
                # FR-8715): o ponto do mapa mostra a publicação que falta, e não "feito".
                if resumo.situacao == FEITO and publicacao.situacao != FEITO:
                    resumo = replace(publicacao, natureza=ETAPA)
            # **Sem panorama, sem agenda, de propósito.** Com a participação recusada (182), montar
            # e publicar a agenda leem a mesma participação e são recusados pela mesma porta:
            # cobrar "Publicar a agenda" mandaria a um ato que não acontece. A espera da Etapa já
            # diz o que falta, e a agenda volta quando a participação volta a ser lida.
            agenda = (
                self._agenda(
                    eid,
                    resumo,
                    panorama.get("participantes") or (),
                    exigida=publicacao is not None and publicacao.razao == _FALTA_A_AGENDA,
                )
                if panorama
                else None
            )
            if agenda is not None:
                self._acrescentar(agenda, onde=nome, chave=("etapa", eid, AGENDA))
            saida[eid] = {
                "resumo": resumo,
                "estados": panorama.get("estados") or {},
                "participantes": {str(i) for i in panorama.get("participantes") or ()},
                # `{inscrição: (Perfil, Modalidade)}` de quem a Etapa receberia e a verificação da
                # reserva ainda retém (225, FR-12768).
                "esperam": prontidao.esperam_a_verificacao(
                    edital=self.edital,
                    etapa_id=eid,
                    conteudo=self.conteudo,
                    lida=(panorama["aguardando"], panorama["fora"]),
                )
                if panorama
                else {},
                "publicacao": publicacao,
                # O panorama foi lido: os participantes são os da Mesa (161, R-004).
                "lida": bool(panorama),
            }
        return saida

    def _publicacao_propria(self, etapa):
        """A célula da publicação própria, pela recusa da tela de publicação (185, D-006)."""
        from processo_seletivo.divulgacao.application import etapas as publicacao_da_etapa
        from processo_seletivo.shared.api.problems import DomainError

        eid = str(etapa["id"])
        vigente = publicacao_da_etapa.vigente(self.edital, eid)
        natureza = getattr(vigente, "natureza", None)
        recusa = None
        if natureza != publicacao_da_etapa.DEFINITIVA:
            proxima = (
                publicacao_da_etapa.DEFINITIVA
                if natureza == publicacao_da_etapa.PRELIMINAR
                else publicacao_da_etapa.PRELIMINAR
            )
            try:
                publicacao_da_etapa.preparar(self.edital, eid, proxima, agora=self.agora)
            except DomainError as erro:
                recusa = (erro.code, erro.detail)
        url = ""
        if self.alcance.publica:
            url = reverse("interface:publicar-resultado-da-etapa", args=[self.edital.id, eid])
            if natureza == publicacao_da_etapa.PRELIMINAR:
                url += "?natureza=DEFINITIVA"
        return situacao_da_publicacao_propria(
            {
                "nome": etapa.get("name") or "",
                "vigente": str(natureza) if natureza else None,
                "recusa": recusa,
                "recurso_ate": getattr(vigente, "recurso_ate", None),
                "prevista": data_da_publicacao_propria(self.conteudo, eid, str(proxima))
                if natureza != publicacao_da_etapa.DEFINITIVA
                else None,
                "url": url,
            }
        )

    def _presidencia_ativa(self):
        """Se o Processo tem presidência ativa: do alcance, quando ele já sabe; senão, uma consulta,
        só na Etapa que pede alocação."""
        if self.alcance.presidencia_ativa is None:
            from processo_seletivo.comissoes.domain import funcoes

            self.alcance = replace(
                self.alcance, presidencia_ativa=funcoes.tem_presidente(self.edital.processo)
            )
        return self.alcance.presidencia_ativa

    def _fatos_da_restrita(self, etapa, panorama, resumo_da_tela):
        """Os fatos da Etapa restrita (171, T-006). Só para quem conduz: é a pendência dela.

        Do panorama já calculado, mais uma consulta para os pareceres por membro, uma para os já
        avisados e, só na Etapa que admite o vídeo, as do plano da consolidação.
        """
        from processo_seletivo.avaliacoes.application.selectors import pendentes_por_membro
        from processo_seletivo.avisos.application.destinatarios import avisadas_do_passo

        eid = str(etapa["id"])
        alcancadas, total = resumo_da_tela.get("alcancadas"), resumo_da_tela.get("total")
        fatos = {}
        if alcancadas is not None and total:
            # A frase do alcance da distribuição (163, UX-732; 171, FR-7322).
            fatos["nota_do_alcance"] = (
                f"{_n(alcancadas, 'inscrição alcançada', 'inscrições alcançadas')}, de {total}"
            )
        if not self.alcance.conduz:
            return fatos
        participantes = panorama.get("participantes") or ()
        resultados = panorama.get("resultados") or set()
        abertas = [i for i in participantes if i not in resultados]
        fim = periodo_da_etapa(self.conteudo, etapa)[1]
        vencido = fim is not None and self.agora > fim
        fatos["faltam_por_membro"] = pendentes_por_membro(
            edital=self.edital, etapa_id=etapa["id"], participantes=participantes
        )
        if abertas and not vencido:
            fatos["nao_avisadas"] = len(set(abertas) - avisadas_do_passo(self.edital, etapa["id"]))
            fatos["url_do_aviso"] = reverse("interface:aviso-do-passo", args=[self.edital.id, eid])
        if vencido:
            elegiveis = panorama.get("elegiveis") or {}
            fatos["sem_desfecho_vencido"] = sum(1 for i in abertas if not elegiveis.get(i))
        fatos.update(self._a_encaminhar(etapa, panorama))
        return fatos

    def _a_encaminhar(self, etapa, panorama):
        """As que o vídeo não confirmou (166, FR-7138), pelo plano da consolidação. Só com vídeo."""
        from processo_seletivo.verificacao.domain import admissao

        if not admissao.admite_video(etapa):
            return {}
        from processo_seletivo.inscricoes.models import Inscricao
        from processo_seletivo.resultados.application import consolidacao, prontidao
        from processo_seletivo.verificacao.application import ganchos

        prontas = [
            i
            for i, (estado, _) in (panorama.get("estados") or {}).items()
            if estado == prontidao.PRONTA
        ]
        if not prontas:
            return {}
        _, recusas = consolidacao._planejar(
            etapa, panorama, Inscricao.objects.filter(id__in=prontas), self.conteudo
        )
        quantas = sum(1 for recusa in recusas if recusa.motivo == ganchos.ENCAMINHAR_AO_VIVO)
        return {
            "a_encaminhar": quantas,
            "url_do_encaminhamento": reverse(
                "interface:encaminhar-ao-vivo", args=[self.edital.id, str(etapa["id"])]
            ),
        }

    def _agenda(self, eid, resumo, participantes=None, *, exigida=False):
        """A providência da agenda desta Etapa, ou `None` (167, T-023).

        `participantes` é o do panorama, quando a Etapa o tem; `None` é a Etapa sem efeito no GPS,
        que não o lê, e então a participação é lida aqui — **só** se ela tiver agenda (por publicar
        ou publicada, desde a `196`).

        **O Edital sem inscrição enviada não paga nada**, e o que tem paga uma consulta: as agendas
        do Edital são lidas uma vez, na primeira Etapa que as pede. O Centro e Minhas atividades têm
        orçamento de consultas por Edital, e a maior parte dos Editais não tem agenda nenhuma.
        **A Etapa concluída também não**: com todo participante consolidado, ninguém mais
        comparece, e cobrar a agenda dela mandaria trabalhar no que já está decidido.

        `exigida` é a exceção à regra de só cobrar a agenda de quem a configurou (D-001 da `167`): a
        Etapa que publica o próprio resultado não o publica sem ela (185, FR-8715).
        """
        from processo_seletivo.agendamento.application import leitura as da_agenda

        if resumo.situacao == FEITO or not self.inscritos_por_perfil:
            return None
        if self._agendas is None:
            self._agendas = da_agenda.estado_das_agendas(self.edital)
        estado = self._agendas.get(eid)
        # **A publicada também** (196, linha 37): quem passou a participar depois dela fica sem
        # horário, e a inclusão é ato de quem conduz. A guarda antiga a calava antes da regra.
        if estado is None:
            return self._agenda_a_configurar(eid, participantes) if exigida else None
        if participantes is None:
            lida = self._ler_participacao(lambda: da_agenda.participacao(self.edital, eid))
            if lida is None:
                # A Etapa sem efeito não tem célula própria que diga a espera: a agenda dela
                # simplesmente não é cobrada enquanto a participação estiver recusada (182), pela
                # mesma razão da Etapa com panorama — montar e publicar passam pela mesma porta.
                return None
            participantes = lida.participantes
        rotas = {
            "url_de_montar": "montar",
            "url_de_conferir": "conferir",
            # A tela da agenda publicada lista quem passou a participar depois e leva à inclusão
            # de cada um (FR-7240 da `167`); o `painel` é fragmento htmx da montagem.
            "url_da_publicada": "publicada",
        }
        return situacao_da_agenda(
            {
                "participantes": {str(i) for i in participantes},
                "agenda": estado,
                **{
                    campo: (
                        reverse(f"interface:agenda-{segmento}", args=[self.edital.id, eid])
                        if self.alcance.conduz
                        else ""
                    )
                    for campo, segmento in rotas.items()
                },
            }
        )

    def _agenda_a_configurar(self, eid, participantes):
        """A agenda que o resultado próprio exige e ninguém configurou (185, FR-8715).

        **Sem ela o Centro calava**: a comissão distribuía, avaliava e consolidava, e só na hora de
        publicar o preliminar descobria que a convocação da Etapa é a agenda publicada — quando as
        entrevistas já tinham passado (simulação do Edital com cotas, 27/12/2026).
        """
        if not participantes:
            return None
        return _c(
            PENDENTE,
            natureza=AGENDA,
            ato=ATO_DE_MONTAR_A_AGENDA,
            responsavel=CONDUZ,
            url=reverse("interface:agenda-configurar", args=[self.edital.id, eid])
            if self.alcance.conduz
            else "",
            contagem=len(participantes),
            nota="é a agenda publicada que convoca para esta Etapa, e sem ela o resultado não sai",
        )

    def _etapa_no_perfil(self, eid, perfil_id, expectativa_do_perfil, *, com_espera=True):
        lida = self.etapas_no_edital.get(eid)
        if lida is None:
            return _c(NAO_SE_APLICA, natureza=ETAPA)
        if expectativa_do_perfil.get(eid) == SEM_EFEITO:
            return _c(NAO_SE_APLICA, natureza=ETAPA, nota="sem efeito no GPS")
        do_perfil = [i for i in lida["participantes"] if self.perfil_de.get(i) == perfil_id]
        estados = lida["estados"]
        consolidadas = sum(
            1
            for i in do_perfil
            if (estados.get(_uuid(i)) or estados.get(i) or ("",))[0] == "consolidada"
        )
        reavaliacoes = sum(
            1
            for i in do_perfil
            if (estados.get(_uuid(i)) or estados.get(i) or ("",))[0] == "reavaliacao-determinada"
        )
        celula = situacao_da_etapa_no_perfil(
            lida["resumo"],
            participantes=len(do_perfil),
            consolidadas=consolidadas,
            reavaliacoes=reavaliacoes,
        )
        # **Quem a verificação ainda retém não é participante, e falta** (225, FR-12768). Sem isto,
        # a Etapa parecia feita com os cotistas à espera, e a ordem que a lê sairia sem eles.
        esperam = sum(
            1 for perfil, _ in (lida.get("esperam") or {}).values() if perfil == perfil_id
        )
        if com_espera and esperam and feita(celula):
            return _c(DEPOIS, natureza=ETAPA, razao=_esperam_a_verificacao(esperam), url=celula.url)
        # **Consolidada não é feita enquanto o resultado da Etapa não sai** (185, FR-8715): com
        # publicação própria, a fase só se conclui com a definitiva publicada.
        publicacao = lida.get("publicacao")
        if celula.situacao == FEITO and publicacao is not None and publicacao.situacao != FEITO:
            return replace(publicacao, natureza=ETAPA, nota=celula.nota)
        return celula

    # --- um Perfil -------------------------------------------------------------------------

    def _perfil(self, perfil):
        from processo_seletivo.editais.domain.recortes import recortes_do_perfil

        pid = str(perfil.get("id"))
        marcos = list(perfil.get("classificationMilestones") or [])
        expectativa = expectativa_das_etapas(self.conteudo, [perfil])
        # **A Etapa que outro Perfil lê fica fora da matriz deste** (item 3 da revisão do B2): para
        # ele ela não muda nada, mas "sem efeito no GPS" seria falso — o nível 1 a cobra pelo
        # Edital. "Sem efeito" é só a que nada consome no Edital inteiro (D-010).
        citadas = _citadas_pelos_marcos(marcos)
        etapas_do_perfil = [
            e
            for e in self.etapas
            if expectativa.get(str(e["id"])) == ESPERADA
            or self.expectativa_do_edital.get(str(e["id"])) == SEM_EFEITO
            # A que um marco do Perfil cita fica, ainda que sem efeito nele: sem ela a `jornada()`
            # perde a "última Etapa" do marco e o põe no começo (item 4 do code review do B2).
            or str(e["id"]) in citadas
        ]
        pontos = sequencia_do_perfil(etapas_do_perfil, marcos, expectativa)
        listas = recortes_do_perfil(self.conteudo, perfil_id=perfil.get("id"))
        inscritos = self.inscritos_por_perfil.get(pid, 0)
        formas = {"por sorteio" if por_sorteio(m) else "por pontuação" for m in marcos}
        no_perfil = PerfilNoAndamento(
            perfil=perfil,
            forma=" e ".join(sorted(formas, reverse=True)),
            listas=listas,
            pontos=pontos,
            inscritos=inscritos,
        )
        etapas_do_perfil = {}
        for ponto in pontos:
            if ponto.tipo == ETAPA:
                eid = str(ponto.etapa.get("id"))
                celula = self._etapa_no_perfil(eid, pid, expectativa)
                etapas_do_perfil[eid] = celula
                ponto.celulas = {_chave(lista): celula for lista, _ in listas}
        for marco in marcos:
            self._marco(no_perfil, marco, etapas_do_perfil, listas, expectativa)
        if not inscritos:
            # **O Perfil sem inscrição é uma linha só** (FR-4102): nada dele é providência, e o que
            # já existe (a ordem vazia emitida) continua dito como feito.
            self.providencias = [p for p in self.providencias if p.perfil_id != pid]
            self._sem_ato_no_perfil_vazio(pontos)
        # **Só as do Perfil** (item 3 do code review do B2): as das Etapas são do Edital inteiro e
        # entrariam na linha de cada Perfil que as vê; o andamento delas está em "Etapas X de Y".
        no_perfil.providencias = [p for p in self.providencias if p.perfil_id == pid]
        no_perfil.resumo = resumo_do_perfil(no_perfil)
        no_perfil.matricula_fora = matricula_fora(no_perfil)
        return no_perfil

    def _sem_ato_no_perfil_vazio(self, pontos):
        """As células do Perfil sem inscrição, na mesma leitura das providências dele (FR-4102).

        As providências já saíam, e as células ficavam: o mapa do Centro dizia "nada a fazer agora"
        e a tabela por lista, "ação: Classificar a lista" (auditoria de 31/12/2026). Encerrado o
        período, o que não foi feito não se aplica. Enquanto ele pode receber, o ato só não é a vez.
        A **lista** vazia de um Perfil com inscrição é outro caso, e continua pedindo o ato (135).
        """
        from processo_seletivo.inscricoes.domain.periodo import ABERTO, FUTURO, SUSPENSO

        pode_receber = self.periodo.estado in (ABERTO, FUTURO, SUSPENSO)
        for ponto in pontos:
            for chave, celula in ponto.celulas.items():
                no_ar = celula.divulgado in (PRELIMINAR, DEFINITIVO)
                if celula.situacao == OBSOLETO or (celula.situacao == PENDENTE and no_ar):
                    # **O que já existe continua dito como feito** (FR-4102): a ordem vazia emitida,
                    # ou o preliminar publicado dela, com a nota e o link.
                    ponto.celulas[chave] = replace(
                        celula, situacao=FEITO, razao="", ate=None, origem=""
                    )
                elif no_ar or celula.vigente_para_tras:
                    continue
                elif pode_receber and celula.situacao in A_PRATICAR:
                    ponto.celulas[chave] = _c(
                        DEPOIS, natureza=celula.natureza, razao="ninguém se inscreveu neste Perfil"
                    )
                elif not pode_receber and celula.situacao != FEITO:
                    ponto.celulas[chave] = _c(
                        NAO_SE_APLICA, natureza=celula.natureza, nota="nenhuma inscrição enviada"
                    )

    def _marco(self, no_perfil, marco, etapas_do_perfil, listas, expectativa):
        from processo_seletivo.classificacao.domain import faixa
        from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
        from processo_seletivo.interface import conducao_do_marco
        from processo_seletivo.ocupacao.domain import reversao
        from processo_seletivo.ocupacao.domain.nomes import REVERSAO_POR_SALDO
        from processo_seletivo.resultados.application import prontidao
        from processo_seletivo.shared.api.problems import DomainError

        perfil = no_perfil.perfil
        pontos = {p.tipo: p for p in no_perfil.pontos if p.marco is marco}
        try:
            indicador = conducao_do_marco.indicador_do_marco(
                self.edital,
                self.conteudo,
                perfil,
                marco,
                pode_classificar=self.alcance.consulta,
                pode_publicar=self.alcance.publica,
            )
        except DomainError as recusa:
            # **A recusa da condução não vira recomendação** (item 6 da revisão): sem células, a
            # ordem cairia em *Pendente*. Cada ponto do marco fica *Impedido*, com a frase dela.
            # Quem resolve não é dito (196, FR-9818, linha 50): a recusa tem causas variadas, e a
            # derivação não sabe qual papel a remove; a página diz que o GPS não o identifica.
            impedida = _c(
                IMPEDIDO, natureza=ORDEM, ato="Conduzir o marco", razao=_frase(recusa.detail)
            )
            for ponto in pontos.values():
                for lista, _ in listas:
                    ponto.celulas[_chave(lista)] = replace(impedida, natureza=ponto.tipo)
            self._acrescentar(impedida, onde=no_perfil.nome, marco=marco, perfil=perfil)
            return
        por_lista = {_chave(linha["lista_id"]): linha["celulas"] for linha in indicador["linhas"]}
        sorteado = por_sorteio(marco)
        sorteio_lido = self._sorteio(perfil, marco) if sorteado else None
        governada_id = faixa.etapa_governada(marco.get("cutRule"))
        # **Sem a espera pela verificação** (225, FR-12768): ela segura a apuração da lista que
        # cederia a vaga, e não quem já foi analisado, apurado e chamado.
        governada = (
            self._etapa_no_perfil(
                str(governada_id), str(perfil.get("id")), expectativa, com_espera=False
            )
            if str(governada_id) in etapas_do_perfil
            else None
        )
        esperam = {}
        for eid in (str(governada_id), *prontidao.etapas_que_formam_a_ordem(marco)):
            esperam.update((self.etapas_no_edital.get(eid) or {}).get("esperam") or {})
        cede_pelo_saldo = reversao.declarada(perfil) == REVERSAO_POR_SALDO
        nome_da_governada = (self.etapas_por_id.get(str(governada_id)) or {}).get("name")
        faltam = [
            (self.etapas_por_id.get(str(e)) or {}).get("name") or str(e)
            for e in ([] if sorteado else etapas_que_a_ordem_le(marco))
            if not feita(etapas_do_perfil.get(str(e)))
        ]
        semente = sorteio_lido["semente"] if sorteado else None
        if semente is not None and SEMENTE in pontos:
            for lista, _ in listas:
                pontos[SEMENTE].celulas[_chave(lista)] = semente
            self._acrescentar(
                semente,
                onde=no_perfil.nome,
                marco=None if sorteio_lido.get("chave_da_semente") else marco,
                perfil=perfil,
                chave=sorteio_lido.get("chave_da_semente"),
            )
        curtos = _rotulos_curtos(perfil)
        vazias = None
        # O reingresso é do marco, e não da lista: perguntado uma vez, na primeira que precisar.
        reingresso = None
        for lista, rotulo in listas:
            chave = _chave(lista)
            celulas = por_lista.get(chave) or {}
            onde = f"{no_perfil.nome} · {curtos.get(chave, rotulo)}"
            if sorteado:
                relacao = sorteio_lido["relacoes"].get(chave) or _c(DEPOIS, natureza=RELACAO)
                ordem = situacao_do_sorteio(
                    {
                        "relacao": relacao,
                        "semente": semente,
                        "ordem": celulas.get("ordenar"),
                        "anulavel": sorteio_lido["anulavel"].get(chave, False),
                        "extracao_retificada": chave in sorteio_lido["presas_a_antiga"],
                        "url": sorteio_lido["url"](lista),
                    }
                )
                derivadas = {RELACAO: relacao, SORTEIO: ordem}
            else:
                ordenar = celulas.get("ordenar") or {}
                # **Só pergunta quem vai ler a resposta** (a revisão do PR #441): com Etapa por
                # fazer, a ordem é *Depois* — a primeira e, desde a `141`, a sucessora —, e
                # `situacao_da_ordem` nem olha a lista vazia.
                estado = ordenar.get("estado")
                vazia = None
                if estado in ("obsoleto", "falta") and not faltam:
                    if vazias is None:
                        vazias = self._listas_vazias(perfil, marco)
                    vazia = vazias.get(chave)
                ordem = situacao_da_ordem(
                    {
                        "celula": ordenar,
                        "faltam": faltam,
                        "vazia": vazia is not None,
                        **self._por_que_vazia(vazia),
                    }
                )
                derivadas = {ORDEM: ordem}
            # **O resultado antes do corte** (133, FR-4541): a espera do corte lê a mesma aferição
            # da definitiva que a célula do resultado leu.
            resultado, definitiva = self._resultado(marco, lista, celulas.get("publicar"), ordem)
            if CORTE in pontos:
                corte = celulas.get("cortar") or {}
                # **Só pergunta quando o corte seria providência** (141, FR-4843): com a ordem à
                # espera, o corte já é *Depois* por ela, e a resposta não seria lida.
                if (
                    reingresso is None
                    and not sorteado
                    and (
                        corte.get("estado") == "obsoleto"
                        or (corte.get("estado") == "falta" and ordem.situacao == FEITO)
                    )
                ):
                    reingresso = self._reingresso_pendente(marco)
                derivadas[CORTE] = situacao_do_corte(
                    {
                        "celula": corte,
                        "ordem": ordem,
                        "reingresso": bool(reingresso),
                        "espera": self._espera_do_corte(
                            marco, lista, celulas.get("publicar") or {}, definitiva
                        )
                        if corte.get("estado") == "falta" and ordem.situacao == FEITO
                        else None,
                    }
                )
                if faixa.etapa_governada(marco.get("cutRule")):
                    derivadas[CORTE] = replace(derivadas[CORTE], avanca=True)
            derivadas[APURACAO] = situacao_da_apuracao(
                {
                    "celula": celulas.get("apurar"),
                    "ordem": ordem,
                    "corte": derivadas.get(CORTE),
                    "governada": governada,
                    "nome_da_governada": nome_da_governada,
                    "esperam": sum(
                        1 for onde in esperam.values() if onde == (str(perfil.get("id")), chave)
                    )
                    if cede_pelo_saldo
                    else 0,
                }
            )
            if derivadas[APURACAO].situacao in (PENDENTE, OBSOLETO) and (
                (lista and self._cede_pelo_saldo(perfil))
                or self.ha_caso_de_cpf
                or self._ha_empate(marco)
                or self._ha_vaga_destinada()
            ):
                derivadas[APURACAO] = self._apuracao_que_o_comando_aceita(
                    perfil, marco, lista, derivadas[APURACAO]
                )
            derivadas[RESULTADO] = resultado

            # O aviso do resultado que ainda pode mudar, lido só se há ato a praticar agora (291).
            do_resultado = (marco, lista, celulas.get("publicar") or {}, definitiva)
            derivadas[APURACAO] = self._com_a_ressalva(derivadas[APURACAO], *do_resultado)
            convocacao, da_convocacao = self._convocacao(
                perfil,
                marco,
                lista,
                derivadas[APURACAO],
                derivadas.get(CORTE),
                governada,
                nome_da_governada or "",
            )
            derivadas[CONVOCACAO] = convocacao
            da_convocacao = [
                self._com_a_ressalva(c, *do_resultado) if c.convoca else c for c in da_convocacao
            ]
            for tipo, celula in derivadas.items():
                if tipo in pontos:
                    pontos[tipo].celulas[chave] = celula
            for tipo in (RELACAO, SORTEIO, ORDEM, CORTE, APURACAO, RESULTADO):
                if tipo in derivadas:
                    self._acrescentar(
                        derivadas[tipo],
                        onde=onde,
                        marco=marco,
                        perfil=perfil,
                        lista=(lista, curtos.get(chave, rotulo)),
                    )
            for celula in da_convocacao:
                self._acrescentar(
                    celula,
                    onde=onde,
                    marco=marco,
                    perfil=perfil,
                    lista=(lista, curtos.get(chave, rotulo)),
                )

    # --- a apuração que o comando recusaria (265) --------------------------------------------

    def _cede_pelo_saldo(self, perfil):
        """Se a ocupação de uma lista reservada deste Perfil move vaga: a regra publicada, ou a que
        a comissão transcreveu. Perguntado uma vez por Perfil."""
        from processo_seletivo.ocupacao.application.sequencia import reversao_transcrita
        from processo_seletivo.ocupacao.domain import reversao
        from processo_seletivo.ocupacao.domain.nomes import REVERSAO_POR_SALDO

        if not hasattr(self, "_cedem_pelo_saldo"):
            self._cedem_pelo_saldo = {}
        chave = str(perfil.get("id"))
        if chave not in self._cedem_pelo_saldo:
            especie = reversao.declarada(perfil) or reversao_transcrita(
                edital=self.edital, perfil_id=perfil.get("id")
            )
            self._cedem_pelo_saldo[chave] = especie == REVERSAO_POR_SALDO
        return self._cedem_pelo_saldo[chave]

    def _ha_empate(self, marco):
        """Se alguma classificação vigente do marco tem empate sem solução — uma consulta por
        Edital. Sem empate, sem cessão, sem caso de CPF e sem vaga destinada, a emissão não
        recusaria o que a célula já oferece, e a conta dela não se refaz."""
        from processo_seletivo.classificacao.models import PosicaoNaOrdem

        if not hasattr(self, "_com_empate"):
            self._com_empate = {
                str(m)
                for m in PosicaoNaOrdem.objects.filter(
                    ato__edital=self.edital, ato__sucessores__isnull=True, empate_residual=True
                )
                .order_by()
                .values_list("ato__marco_id", flat=True)
                .distinct()
            }
        return str(marco.get("id")) in self._com_empate

    def _ha_vaga_destinada(self):
        """Se uma cota deste Edital já destinou vaga: a emissão recusa a que ficou com gente a mais
        (155). Uma consulta por Edital."""
        from processo_seletivo.ocupacao.models import MovimentoDeVaga

        if not hasattr(self, "_com_vaga_destinada"):
            self._com_vaga_destinada = MovimentoDeVaga.objects.filter(edital=self.edital).exists()
        return self._com_vaga_destinada

    def _apuracao_que_o_comando_aceita(self, perfil, marco, lista, celula):
        """A célula como está, ou a recusa que a emissão daria agora.

        **Perguntada ao comando, e só quando a apuração seria oferecida.** O empate que atravessa as
        vagas é impedimento, com quem o resolve; a pendência de quem ainda pode ocupar a vaga
        reservada é espera, e o que falta já é providência de alguém.
        """
        from processo_seletivo.ocupacao.application.emissao import conferir_apuracao
        from processo_seletivo.ocupacao.domain import nomes
        from processo_seletivo.shared.api.problems import DomainError

        try:
            conferir_apuracao(
                edital=self.edital,
                perfil_id=perfil.get("id"),
                marco_id=marco.get("id"),
                lista_id=lista,
                at=self.agora,
            )
        except DomainError as recusa:
            if recusa.code in (nomes.CESSAO_COM_PENDENCIA, nomes.CESSAO_ANTES_DA_VERIFICACAO):
                return _c(
                    DEPOIS,
                    natureza=APURACAO,
                    razao=_frase(recusa.detail),
                    vigente_para_tras=celula.situacao == OBSOLETO,
                )
            return _c(
                IMPEDIDO,
                natureza=APURACAO,
                ato=celula.ato,
                razao=_frase(recusa.detail),
                url=celula.url,
                quem_resolve=RETIFICA if recusa.code == nomes.EMPATE_NA_FRONTEIRA_DO_ALVO else "",
            )
        return celula

    # --- o reingresso pendente (141) ---------------------------------------------------------

    def _reingresso_pendente(self, marco):
        """Há inscrição reabilitada por recurso sem resultado numa Etapa que o marco enumera?

        **A função da publicação, e não uma cópia** (D-003): é ela que recusa divulgar, e uma
        segunda conta diria "o corte espera" num dia e "pode publicar" no outro. Custa uma consulta
        quando ninguém foi reabilitado no Edital, e uma por Etapa enumerada quando alguém foi.
        """
        from processo_seletivo.divulgacao.domain.publicabilidade import reingressos_pendentes

        return bool(reingressos_pendentes(edital=self.edital, marco=marco, at=self.agora))

    # --- a lista em que ninguém concorre ----------------------------------------------------

    def _listas_vazias(self, perfil, marco):
        """As chaves das listas reservadas em que ninguém concorre, perguntadas **uma vez por
        marco**, e só quando alguma lista lê a resposta (135, FR-4670, FR-4686): o marco já
        ordenado, e o que ainda espera Etapas, não pagam nada.

        O critério é o da tela da ordenação, numa função ao lado do cálculo dela (R-001).
        """
        from processo_seletivo.classificacao.application import lista_vazia
        from processo_seletivo.classificacao.application.calculo import listas_sem_concorrente

        return {
            _chave(lista): lista_vazia.ler(
                edital=self.edital,
                conteudo=self.conteudo,
                perfil_id=perfil.get("id"),
                marco=marco,
                lista_id=lista,
            )
            for lista in listas_sem_concorrente(
                edital=self.edital,
                conteudo=self.conteudo,
                perfil_id=perfil.get("id"),
                marco_id=marco.get("id"),
            )
        }

    @staticmethod
    def _por_que_vazia(vazia):
        """O que a derivação diz da lista vazia: quem ela ainda espera, ou por que não tem ninguém
        (265). Dizer "ninguém concorre" sem o motivo escondia a lista de gente eliminada."""
        from processo_seletivo.classificacao.application import lista_vazia
        from processo_seletivo.resultados.application import espera

        if vazia is None:
            return {}
        if vazia.motivo == lista_vazia.ESPERAM:
            return {"espera": espera.por_extenso(vazia.espera)}
        return {"nota_da_vazia": f"{NOTA_DA_LISTA_VAZIA}: {lista_vazia.por_extenso(vazia)}"}

    # --- o sorteio -------------------------------------------------------------------------

    def _url_no_sorteio(self, marco_id, lista, ancora):
        """O endereço de uma lista na tela do sorteio — a ampla também, cuja chave é `None`."""
        if not self.alcance.consulta:
            return ""
        base = reverse("interface:sorteio", args=[self.edital.id, marco_id])
        return com_ancora(f"{base}?lista={lista}" if lista else base, ancora(lista))

    def _relacoes_do_sorteio(self, perfil, marco):
        """`(a leitura do marco, {lista: Celula} da relação)`, lida uma vez por marco.

        A recusa também se guarda: a mesma vaga é perguntada por todas as que usam a extração dela.
        """
        from processo_seletivo.shared.api.problems import DomainError
        from processo_seletivo.sorteios.application import previa

        marco_id = str(marco.get("id"))
        guardada = self._relacoes.get(marco_id)
        if isinstance(guardada, DomainError):
            raise guardada
        if guardada is not None:
            return guardada
        expectativa = expectativa_das_etapas(self.conteudo, [perfil])
        try:
            lido = previa.recortes_do_marco(
                edital=self.edital, perfil_id=perfil.get("id"), marco_id=marco_id, at=self.agora
            )
        except DomainError as recusa:
            self._relacoes[marco_id] = recusa
            raise
        metodo = lido.get("metodo") or {}
        habilitacao_id = str(metodo.get("qualifyingStageId") or "")
        habilitacao = (
            self._etapa_no_perfil(habilitacao_id, str(perfil.get("id")), expectativa)
            if habilitacao_id
            else None
        )
        em_curso = lido.get("inscricoes_em_curso")
        relacoes = {}
        for recorte in lido["recortes"]:
            lista = recorte["lista_id"] or None
            relacoes[_chave(lista)] = situacao_da_relacao(
                {
                    "congelada": recorte["congelada"],
                    "participantes": len(recorte.get("participantes") or []),
                    "projetados": recorte["projetados"],
                    "diagnostico": recorte["diagnostico_da_relacao"],
                    "habilitacao": habilitacao,
                    "inscricoes_em_curso": _frase(em_curso.detail) if em_curso else "",
                    "fim_das_inscricoes": self.periodo.fim,
                    "congelar_inviavel": lido.get("congelar_agora_inviavel"),
                    "url": self._url_no_sorteio(marco_id, lista, ancora_do_recorte),
                }
            )
        self._relacoes[marco_id] = lido, relacoes
        return lido, relacoes

    def _da_mesma_extracao(self, marco):
        """`[(Perfil, marco)]` dos **outros** marcos do Edital que declaram a mesma extração.

        A mesma extração semeia todos eles, e observá-la por uma vaga condena a relação de outra que
        ainda não foi congelada, quando a fonte publica a hora.
        """

        def extracao(outro):
            metodo = outro.get("drawMethod") or {}
            return metodo.get("source"), str(metodo.get("occurrence") or "")

        return [
            (perfil, outro)
            for perfil in self.conteudo.get("profiles") or []
            for outro in perfil.get("classificationMilestones") or []
            if outro.get("id") != marco.get("id")
            and por_sorteio(outro)
            and extracao(outro) == extracao(marco)
        ]

    def _pode_faltar_congelar(self, perfil, marco):
        """Se vale ler a relação deste marco: `False` só quando ela certamente está em dia.

        Ler cada vaga custa mais de dez consultas, e a tela do sorteio lia todas as que usam a
        mesma extração: com 50, 700 consultas a cada abertura, para ouvir que nenhuma faltava. Duas
        consultas para o Edital respondem o caso comum. Na dúvida — lista com inscrito e sem
        relação, ou relação de outro método —, quem decide continua sendo a leitura da relação.
        """
        from processo_seletivo.editais.domain.recortes import recortes_do_perfil
        from processo_seletivo.inscricoes.models import Inscricao
        from processo_seletivo.sorteios.domain.metodo import resumo_do_metodo
        from processo_seletivo.sorteios.models import RelacaoDeHabilitados

        if self._congeladas is None:
            self._congeladas = {
                (str(marco_id), _chave(lista)): resumo
                for marco_id, lista, resumo in RelacaoDeHabilitados.objects.filter(
                    edital=self.edital, sucessoras__isnull=True
                ).values_list("marco_id", "lista_id", "metodo_hash")
            }
            self._com_inscricao = {
                (str(perfil_id), _chave(lista))
                for perfil_id, lista in Inscricao.objects.filter(
                    edital=self.edital, status=Inscricao.Status.SUBMETIDA
                )
                .values_list("profile_id", "modality_id")
                .distinct()
            }
        pid, metodo = str(perfil.get("id")), resumo_do_metodo(marco.get("drawMethod") or {})
        for lista, _ in recortes_do_perfil(self.conteudo, perfil_id=perfil.get("id")):
            congelada = self._congeladas.get((str(marco.get("id")), _chave(lista)))
            if congelada is None:
                if lista is None and any(p == pid for p, _ in self._com_inscricao):
                    return True
                if lista is not None and (pid, _chave(lista)) in self._com_inscricao:
                    return True
            elif congelada != metodo:
                return True
        return False

    def _vagas_a_congelar(self, marco):
        """`[(nome da vaga, endereço, quantas listas)]` das outras vagas da mesma extração com
        relação que quem conduz já pode congelar ou refazer."""
        from processo_seletivo.shared.api.problems import DomainError

        vagas = []
        for perfil, outro in self._da_mesma_extracao(marco):
            if str(outro.get("id")) not in self._relacoes and not self._pode_faltar_congelar(
                perfil, outro
            ):
                continue
            try:
                _, celulas = self._relacoes_do_sorteio(perfil, outro)
            except DomainError:
                # A recusa é do outro marco, e a célula dele a diz.
                continue
            pendentes = _a_congelar(celulas)
            if pendentes:
                vagas.append((perfil.get("name") or "", pendentes[0].url, len(pendentes)))
        return vagas

    def _sorteio(self, perfil, marco):
        from processo_seletivo.shared.api.problems import DomainError

        marco_id = str(marco.get("id"))
        base = reverse("interface:sorteio", args=[self.edital.id, marco_id])

        def url_do_sorteio(lista):
            """O da execução da lista, que desde a `142` não mora no cartão dela."""
            return self._url_no_sorteio(marco_id, lista, ancora_do_sorteio)

        def da_tela(ancora):
            """O endereço do que é do marco, e não de uma lista (D-002 da 139)."""
            return com_ancora(base, ancora) if self.alcance.consulta else ""

        try:
            lido, relacoes = self._relacoes_do_sorteio(perfil, marco)
        except DomainError as recusa:
            # A leitura dos recortes recusou: a tela diz por quê no alto dos recortes.
            impedida = _c(
                IMPEDIDO,
                natureza=SEMENTE,
                razao=_frase(recusa.detail),
                url=da_tela("titulo-recortes"),
            )
            return {
                "semente": impedida,
                "relacoes": {},
                "url": url_do_sorteio,
                "anulavel": {},
                "presas_a_antiga": set(),
                "chave_da_semente": None,
            }
        semente = situacao_da_semente(
            {
                "alguma_congelada": any(r["congelada"] for r in lido["recortes"]),
                "a_congelar": lambda: (
                    len(_a_congelar(relacoes)),
                    sum(quantas for *_, quantas in self._vagas_a_congelar(marco)),
                ),
                "observada": _ocorrencia_valida(lido.get("ocorrencia")),
                "sem_instante": lido.get("ocorrencia") is not None
                and not _ocorrencia_valida(lido.get("ocorrencia")),
                "recusa": lido.get("recusa_da_ocorrencia"),
                "ocorre_em": lido.get("ocorre_em"),
                "agora": self.agora,
                "referencia": lido.get("proxima_referencia") or "",
                # Observar é na seção da ocorrência, e não nos recortes (D-002 da 139).
                "url": da_tela("titulo-ocorrencia"),
            }
        )
        espera = semente.situacao in (AGUARDA, DEPOIS) and semente.ato
        self.extracoes[marco_id] = {
            "vagas": len(
                {
                    str(perfil.get("id")),
                    *(str(p.get("id")) for p, _ in self._da_mesma_extracao(marco)),
                }
            ),
            # Quais são custa ler a relação de cada uma: só enquanto a semente espera, que é quando
            # ainda há tempo de congelar.
            "a_congelar": (
                [(nome, url) for nome, url, _ in self._vagas_a_congelar(marco)] if espera else []
            ),
        }
        anulavel = {
            _chave(r["lista_id"] or None): bool(
                r.get("relacoes_sucessoras")
                and r.get("ocorrencias_disponiveis")
                and r["diagnostico_da_relacao"] is None
            )
            for r in lido["recortes"]
        }
        metodo = lido.get("metodo") or {}
        return {
            "semente": semente,
            "relacoes": relacoes,
            "url": url_do_sorteio,
            "anulavel": anulavel,
            "presas_a_antiga": {
                _chave(r["lista_id"] or None)
                for r in lido["recortes"]
                if (r["diagnostico_da_relacao"] or {}).get("metodo_retificado")
            },
            # Uma observação serve a todo marco da mesma fonte e referência (item 14 da revisão).
            "chave_da_semente": (SEMENTE, metodo.get("source") or "", semente.nota or ""),
        }

    # --- a espera do corte ------------------------------------------------------------------

    def _espera_do_corte(self, marco, lista, publicar, definitiva):
        """A leitura única (`espera_da_lista`), sem consulta quando a célula da publicação já diz.

        Sem publicação, a espera é a da divulgação; com a preliminar do ato vigente, a aferição que
        o resultado já leu. Só a publicação obsoleta (a de um ato anterior) ou a definitiva pedem a
        leitura do banco.
        """
        if not (marco.get("appealWindow") or {}).get("admits"):
            return None
        estado = publicar.get("estado")
        if estado not in ("feito", "obsoleto"):
            return espera_do_corte(marco, divulgado=False, definitiva=None)
        if estado == "feito" and divulgado_da_celula(publicar) != PRELIMINAR:
            return None
        return espera_da_lista(
            edital=self.edital, marco=marco, lista_id=lista, at=self.agora, definitiva=definitiva
        )

    def _com_a_ressalva(self, celula, marco, lista, publicar, definitiva):
        """A célula com o aviso do resultado preliminar desta lista (291, FR-19701). Só o texto
        muda: a situação, o link, a contagem e de quem é o ato ficam como estavam.

        **A aferição já lida basta quando ela fala do recurso**; qualquer outra recusa dela não diz
        nada do prazo, e então se pergunta de novo, pela leitura da tela.
        """
        from processo_seletivo.divulgacao.domain import publicabilidade as p
        from processo_seletivo.interface import resultado_preliminar

        if celula.situacao not in (PENDENTE, OBSOLETO):
            return celula
        divulgado = divulgado_da_celula(publicar)
        admite = bool((marco.get("appealWindow") or {}).get("admits"))
        if divulgado != PRELIMINAR:
            natureza = "DEFINITIVA" if divulgado == DEFINITIVO else None
            aviso = resultado_preliminar.compor(natureza=natureza, admite_recurso=admite)
        elif definitiva and definitiva.get("nivel") != p.IMPEDIMENTO:
            aviso = resultado_preliminar.compor(natureza="PRELIMINAR", admite_recurso=admite)
        elif definitiva and definitiva.get("codigo") == p.JANELA_ABERTA:
            aviso = resultado_preliminar.compor(
                natureza="PRELIMINAR", prazo=definitiva["ate"], admite_recurso=admite
            )
        else:
            aviso = resultado_preliminar.da_lista(self.edital, marco, lista, at=self.agora)
        return replace(celula, ressalva=aviso)

    # --- o resultado -----------------------------------------------------------------------

    def _resultado(self, marco, lista, celula, ordem):
        """`(célula do resultado, aferição da definitiva ou None)` — a segunda é o que a espera do
        corte lê (133, FR-4546)."""
        from processo_seletivo.classificacao.application.selectors import ato_vigente

        celula = celula or {}
        fatos = {"celula": celula, "ordem": ordem}
        estado = celula.get("estado")
        precisa_do_ato = (
            estado == "obsoleto"
            or (estado == "feito" and divulgado_da_celula(celula) == PRELIMINAR)
            or (estado == "falta" and ordem is not None and ordem.situacao == FEITO)
            or (estado == "falta" and ordem_para_tras(ordem))
        )
        if not precisa_do_ato:
            return situacao_do_resultado(fatos), None
        marco_id = str(marco.get("id"))
        ato = ato_vigente(edital=self.edital, marco_id=marco_id, lista_id=lista)
        if ato is not None and self.alcance.publica:
            fatos["url_da_previa"] = reverse(
                "interface:previa-de-publicacao", args=[self.edital.id, marco_id, ato.id]
            )
        if ato is not None and not ordem_para_tras(ordem):
            # **A mesma aferição da prévia** (item 1 da revisão): sucedido, desatualizado, corte
            # obsoleto e reingresso impedem as duas naturezas, e a prévia não oferece o botão.
            preliminar = estado == "feito"
            lida = leitura_da_definitiva(
                edital=self.edital,
                marco=marco,
                ato=ato,
                lista_id=lista,
                at=self.agora,
                preliminar=preliminar,
            )
            fatos["definitiva" if preliminar else "afericao"] = lida
            return situacao_do_resultado(fatos), (lida if preliminar else None)
        return situacao_do_resultado(fatos), None

    # --- a convocação ----------------------------------------------------------------------

    def _convocacao(self, perfil, marco, lista, apuracao, corte=None, governada=None, nome=""):
        from processo_seletivo.classificacao.application.corte import linha_do_quadro
        from processo_seletivo.classificacao.domain import faixa
        from processo_seletivo.convocacao.application import fluxo, situacao_dos_avisos
        from processo_seletivo.convocacao.application import selectors as convocacao
        from processo_seletivo.convocacao.domain import atendimento, nomes
        from processo_seletivo.interface import (
            agora_na_convocacao,
            conducao_da_convocacao,
            quadro_da_convocacao,
        )
        from processo_seletivo.shared.api.problems import DomainError

        marco_id = str(marco.get("id"))
        base = reverse("interface:convocacao", args=[self.edital.id, marco_id])
        url = (f"{base}?lista={lista}" if lista else base) if self.alcance.consulta else ""
        if corte is not None and not feita(corte):
            # **No marco que corta, a convocação também espera o corte** (D-018): a fila é de quem
            # a faixa alcançou, e a lista apurada sem corte não tem ninguém a chamar.
            return (
                _c(
                    DEPOIS,
                    natureza=CONVOCACAO,
                    razao="a fila é de quem a faixa do corte alcançou, e o corte desta lista ainda "
                    "não está vigente",
                ),
                [],
            )
        if apuracao.situacao != FEITO or (governada is not None and not feita(governada)):
            sem_apuracao = apuracao.situacao == NAO_SE_APLICA and lista is not None
            return situacoes_da_convocacao(
                {
                    "apuracao": apuracao,
                    "vaga": self._situacao_da_vaga(perfil, marco_id, lista)
                    if sem_apuracao
                    else None,
                    **self._caminhos_da_vaga(marco_id),
                    "url": url,
                    "governada": governada,
                    "nome_da_governada": nome,
                }
            )
        recorte = {
            "edital": self.edital,
            "perfil_id": perfil.get("id"),
            "marco_id": marco_id,
            "lista_id": lista,
            "at": self.agora,
        }
        try:
            leitura = convocacao.leitura_do_recorte(**recorte)
            titulares = fluxo.previa_dos_titulares(**recorte, leitura=leitura)
            pendentes = fluxo.previa_das_pendentes(**recorte, leitura=leitura)
        except DomainError as recusa:
            celula = _c(IMPEDIDO, natureza=CONVOCACAO, razao=_frase(recusa.detail), url=url)
            return celula, [celula]
        linhas = leitura["linhas"]
        # Quem renunciou já respondeu (208): sai da espera e dos documentos, e vira ato de registro.
        com_renuncia = [lin for lin in linhas if lin.get("renuncia")]
        em_curso = [
            lin
            for lin in linhas
            if lin["estado"] == nomes.CONVOCADO_PRAZO_EM_CURSO
            and not lin.get("renuncia")
            and not atendimento.nada_mais_se_espera(lin)
        ]
        documentos = self._documentos(linhas)
        # A situação do aviso, anotada antes: a relação dos que não saíram filtra por ela (214).
        envios = situacao_dos_avisos.dos_avisos(
            [lin["convocacao"] for lin in em_curso], agora=self.agora
        )
        for lin in linhas:
            lin["envio"] = envios.get(lin["convocacao"].id)
        destinos = self._destinos_da_convocacao(marco_id, lista, linhas)
        confere = self.alcance.conduz or self._confere(perfil)
        faltando = (leitura.get("ocupacao") or {}).get("faltando") or 0
        fatos = {
            "apuracao": apuracao,
            "impedimento": titulares.get("impedimento"),
            "titulares": len(titulares.get("pessoas") or []),
            "pendentes": len(pendentes.get("linhas") or []),
            "por_publicacao": bool(pendentes.get("porPublicacao")),
            "renuncia_desde": min(
                (lin["renuncia"].confirmada_em for lin in com_renuncia), default=None
            ),
            "em_curso": len(em_curso),
            # A reaberta sem vencimento, e a pronta que o lote não alcança (251): decidem-se antes
            # do prazo, e "vencida" seria falso.
            "sem_vencimento": any(
                lin["estado"] != nomes.CONVOCADO_VENCIMENTO_DECORRIDO
                for lin in quadro_da_convocacao.filtrar(linhas, quadro_da_convocacao.A_DECIDIR)
            ),
            "ate": min(
                (lin["convocacao"].vencimento for lin in em_curso if lin["convocacao"].vencimento),
                default=None,
            ),
            # **Só a chamada que ainda não ocupa** (133, FR-4547, CV-03): o titular conta como
            # ocupado desde a apuração, e descontá-lo de novo de `faltando` escondia a próxima da
            # fila depois de uma desistência. A conta é a do índice da convocação, e mora lá — com o
            # titular que a faixa seguinte trouxe depois da apuração, que também cobre a vaga.
            "em_aberto": max(faltando - conducao_da_convocacao.vagas_sem_chamada(leitura), 0),
            "faltando": faltando,
            "fila": 0 if leitura.get("esgotou") else len(leitura.get("fila") or []),
            "proxima": agora_na_convocacao.nome_da_proxima(leitura),
            "ha_quem_chamar": any(not x.get("noutra_lista") for x in leitura.get("fila") or []),
            "esgotou": leitura.get("esgotou"),
            "corte_vigente": corte is not None and corte.situacao == FEITO,
            # **O Edital que não admite continuação não tem faixa seguinte** (D-011 e FR-226 da
            # `014`): sugerir "Pedir a faixa seguinte" ali era mandar a um ato que o comando recusa
            # — e a vaga da cota sem concorrente ficava com essa sugestão para sempre (achado 02 do
            # estudo de 11/11/2026).
            "continuacao_admitida": faixa.admite_continuacao(marco.get("cutRule")),
            "com_quadro": linha_do_quadro(self.conteudo, perfil_id=perfil.get("id"), lista_id=lista)
            is not None,
            # **O número é o da relação para onde a providência leva** (216, FR-12150).
            **{chave: quantas for chave, (quantas, _) in destinos.items()},
            "relacoes": {
                # Quem só confere abre a convocação do Perfil dele (115, FR-3595), e não o resto.
                chave: endereco
                if self.alcance.consulta or (chave == "conferir" and confere)
                else ""
                for chave, (_, endereco) in destinos.items()
            },
            "aguardando_documentos": documentos["aguardando"],
            "a_mais": leitura.get("aMais") or 0,
            "convocadas": leitura.get("convocadas") or 0,
            "desfechadas": leitura.get("respondidas") or 0,
            "url": url,
            **self._caminhos_da_vaga(marco_id),
        }
        fatos["vaga"] = self._vaga_sem_quem_a_ocupe(perfil, marco_id, lista, fatos)
        fatos["faixa_vazia"] = self._faixa_vazia(perfil, marco_id, lista, fatos, leitura)
        return situacoes_da_convocacao(fatos)

    def _caminhos_da_vaga(self, marco_id):
        """Os endereços dos atos da vaga (155): a ocupação e, no Edital silente, a Retificação —
        esta só quando a fase a admite (FR-6321)."""
        return {
            "url_da_ocupacao": reverse("interface:ocupacao", args=[self.edital.id, marco_id])
            if self.alcance.consulta
            else "",
            "retificacao_admitida": self.edital.status == "PUBLICADO",
            "url_da_retificacao": reverse("interface:retificar", args=[self.edital.id])
            if self.alcance.retifica
            else "",
        }

    def _vaga_sem_quem_a_ocupe(self, perfil, marco_id, lista, fatos):
        """A situação da vaga do recorte, **só onde a providência a lê** (155, R-008, UX-602).

        Perguntada quando há vaga a ocupar sem chamada, sem titular a chamar e sem ninguém na fila
        — o único ramo que a diz. Os fatos externos de cada marco ficam na composição do pedido,
        para o Centro manter o custo fixo por Edital (FR-4686 da `135`).
        """
        sem_chamada = max((fatos.get("faltando") or 0) - (fatos.get("em_aberto") or 0), 0)
        # A linha geral pergunta também (155, D-014): a ampla sem ninguém que a ocupe admite a
        # declaração de não preenchida. **E só quando nenhuma providência vem antes** — chamada
        # com prazo correndo, documentos a conferir, desfecho a registrar —: a situação só é lida
        # por quem não tem outra providência, e lê-la ali custava ~48 consultas por recorte para
        # nada (`test_andamento_em_escala.py`).
        antes = (
            "titulares",
            "fila",
            "em_curso",
            "conferir",
            "decidir",
            "pendentes",
            "vencidos",
            "individuais",
            "renuncias",
            "avisos_que_nao_sairam",
            "a_rever",
        )
        if not sem_chamada or any(fatos.get(chave) for chave in antes):
            return None
        return self._situacao_da_vaga(perfil, marco_id, lista)

    def _faixa_vazia(self, perfil, marco_id, lista, fatos, leitura):
        """Se a próxima faixa não alcançaria ninguém, onde a situação da vaga não foi lida (263).

        Com outra providência em aberto, `_vaga_sem_quem_a_ocupe` não pergunta, e o Centro mandava
        pedir uma faixa vazia ao lado de chamadas ainda no prazo. A pergunta aqui é a da
        continuação, em poucas consultas, e só quando a faixa seria oferecida.
        """
        from processo_seletivo.ocupacao.application.selectors import (
            alem_da_faixa,
            quem_ocupa_a_ampla,
        )
        from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
        from processo_seletivo.publicacoes.application.selectors import effective_version

        sem_chamada = max((fatos.get("faltando") or 0) - (fatos.get("em_aberto") or 0), 0)
        ofereceria = (
            sem_chamada
            # Com a última vaga em empate, nada é oferecido, e não se sabe quem ocupa a ampla (265).
            and not leitura["empate"]
            and not fatos.get("titulares")
            and not fatos.get("fila")
            and not fatos.get("vaga")
            and all(
                fatos.get(chave)
                for chave in ("esgotou", "corte_vigente", "com_quadro", "continuacao_admitida")
            )
        )
        if not ofereceria:
            return False
        recorte = {"edital": self.edital, "perfil_id": perfil.get("id"), "marco_id": marco_id}
        # Quem desistiu do curso, ou já ocupa ou foi chamado por outra lista, não viria para esta.
        fora = {*leitura["desistentes"], *leitura["encerrados"], *leitura["noutraLista"]}
        if lista:
            versao = effective_version(edital_id=self.edital.id, at=self.agora)
            # O empate da ampla que não alcança esta lista deixa `leitura["empate"]` vazio, e
            # `ocupantes_da_ampla` estouraria aqui: o Edital inteiro perdia a orientação.
            fora |= quem_ocupa_a_ampla(disputam=(), **recorte, versao=versao)[0]
        fora = {chave_da_inscricao(i) for i in fora}
        return all(
            chave_da_inscricao(i) in fora
            for i in alem_da_faixa(**recorte, lista_id=lista, at=self.agora)
        )

    def _situacao_da_vaga(self, perfil, marco_id, lista):
        from processo_seletivo.interface import destinacao_da_vaga

        if getattr(self, "_composicao_da_destinacao", None) is None:
            self._composicao_da_destinacao = destinacao_da_vaga.Composicao(at=self.agora)
        return destinacao_da_vaga.situacao_do_recorte(
            edital=self.edital,
            perfil_id=perfil.get("id"),
            marco_id=marco_id,
            lista_id=lista,
            rotulo=destinacao_da_vaga.rotulo_do_recorte(self.conteudo, perfil.get("id"), lista),
            at=self.agora,
            composicao=self._composicao_da_destinacao,
        )

    def _destinos_da_convocacao(self, marco_id, lista, linhas):
        """`{chave: (quantas, endereço)}` das providências sobre pessoas convocadas.

        **A contagem e o destino saem da mesma consulta** (216, FR-12150): a classificação é a do
        domínio, a mesma que o lote e o quadro usam, e cada convocação vencida conta uma vez (211,
        FR-11553). Contando uma só, o destino é a página dela.
        """
        from processo_seletivo.convocacao.domain import atendimento
        from processo_seletivo.interface import quadro_da_convocacao as quadro

        consultas = {
            "renuncias": quadro.Consulta(passos=(atendimento.RENUNCIA,)),
            "avisos_que_nao_sairam": quadro.Consulta(aviso=quadro.NAO_SAIU),
            "conferir": quadro.Consulta(passos=(atendimento.CONFERIR,)),
            # O grupo, e não o passo (251, FR-15503): a contagem é a de quem o lote alcança.
            "decidir": quadro.Consulta(grupo=atendimento.PRONTAS),
            "individuais": quadro.A_DECIDIR,
            "vencidos": quadro.Consulta(grupo=atendimento.SEM_ENVIO),
            "a_rever": quadro.Consulta(passos=(atendimento.REVER,)),
            "em_curso": quadro.Consulta(grupo=atendimento.EM_CURSO),
        }
        saida = {}
        for chave, consulta in consultas.items():
            achadas = quadro.filtrar(linhas, consulta)
            if len(achadas) == 1:
                endereco = quadro.endereco(
                    reverse(
                        "interface:convocacao-da-pessoa",
                        args=[self.edital.id, marco_id, achadas[0]["convocacao"].id],
                    ),
                    lista,
                    consulta,
                )
            else:
                base = reverse("interface:convocacao", args=[self.edital.id, marco_id])
                endereco = quadro.endereco(base, lista, consulta) + "#chamadas"
            saida[chave] = (len(achadas), endereco)
        return saida

    def _documentos(self, linhas):
        """Quantas ainda esperam documento da pessoa (211, FR-11554): só de quem pode enviar.

        Lê a situação que a prévia dos vencidos já anotou nas linhas, sem consulta nova.
        """
        from processo_seletivo.convocacao.application import resposta as resposta_app
        from processo_seletivo.convocacao.domain import atendimento, nomes

        contagem = {"aguardando": 0}
        resposta_app.anotar(linhas)
        for linha in linhas:
            resposta = linha["resposta"]
            if resposta is None:
                continue
            documentos = resposta.documentos.estado
            if resposta.pronta or atendimento.nada_mais_se_espera(linha):
                continue
            if documentos in (nomes.DOCUMENTOS_AGUARDANDO, nomes.DOCUMENTOS_COM_PENDENCIA):
                # **Com pendência é o candidato que age** (item 3 da revisão): a conferência já
                # marcou o item, e ele complementa; não há o que conferir.
                contagem["aguardando"] += 1
        return contagem

    def _confere(self, perfil):
        """Se a pessoa confere documentos deste Perfil: uma consulta por Perfil, e não por lista."""
        from processo_seletivo.comissoes.domain.autorizacao import pode_conferir_documentos

        chave = str(perfil.get("id"))
        if chave not in self._conferencia:
            self._conferencia[chave] = (
                pode_conferir_documentos(self.ator, self.edital, perfil.get("id")) is not None
            )
        return self._conferencia[chave]

    # --- os objetos da 104 -----------------------------------------------------------------

    def _trabalho_da_104(self, em_curso):
        """Os objetos de trabalho da pessoa **neste** Edital, pela derivação da `104` (R-010)."""
        from processo_seletivo.interface import trabalho

        return [
            objeto
            for objeto in trabalho.do_ator(
                self.ator, [self.edital], em_curso={self.edital.id: em_curso or []}
            )
            if objeto.edital.id == self.edital.id
        ]

    def _providencias_da_104(self, em_curso):
        """O recurso: da pessoa, pela `104`; de outro papel, pela mesma contagem que a coluna lê."""
        from processo_seletivo.interface import acoes
        from processo_seletivo.interface.providencias import Providencia

        recursos = [o for o in self.trabalho if o.natureza == "recursos"]
        # A instrução só procura peça onde há recurso esperando decisão (196): a contagem já está
        # aqui, e sem ela a consulta da instrução custaria uma a mais em todo Edital.
        self._ha_recurso_esperando = bool(recursos)
        if recursos:
            objeto = recursos[0]
            self.providencias.append(
                Providencia.do_objeto(objeto, natureza=RECURSO, responsavel=JULGA)
            )
        else:
            quantos = acoes.recursos_aguardando_decisao(self.edital)
            self._ha_recurso_esperando = bool(quantos)
            if quantos:
                self.providencias.append(
                    Providencia(
                        natureza=RECURSO,
                        chave=("recursos", self.edital.id),
                        onde="Recursos",
                        ato=f"Decidir {_n(quantos, 'recurso', 'recursos')}",
                        situacao=PENDENTE,
                        responsavel=JULGA,
                        contagem=quantos,
                    )
                )
        # **A Retificação não entra aqui** (D-017): ela é trabalho sobre o documento, e o cartão já
        # a diz pelas frases da `104` (FR-2819, FR-2820), logo abaixo das providências. Repeti-la
        # aqui faria o mesmo trabalho aparecer duas vezes no mesmo cartão.

    def _providencias_da_instrucao(self):
        """Os recursos admitidos e sem decisão, **com o parecer atacado a anexar** (FR-9819, 197).

        A instrução é de quem conduz (a permissão de gerir a comissão ou a presidência, como a tela
        de instrução exige), e nenhuma lista a cobrava. **Só na leitura do Edital inteiro**, como a
        validade: uma consulta por Edital.

        **A pendência é o que o GPS sabe que falta, e não a ausência de anexo** (decisão do usuário
        de 18/12, FR-9964). O parecer atacado é concreto: existe, tem texto e ainda não foi anexado.
        O documento citado não é: a fundamentação é texto livre, e o GPS não sabe se ela pede um
        documento, nem qual. Por isso o recurso contra a publicação — que não tem parecer — e o
        recurso cujo parecer já foi anexado não geram linha para ninguém, nem impedida. Anexar
        documento por iniciativa continua na tela de instrução, para quem pode, sem virar pendência.

        "Tem texto" é a mesma pergunta do ato (`razao_sem_parecer`): o parecer da Avaliação que
        produziu o Resultado, ou, no Resultado deliberado, o de alguma das Avaliações da
        deliberação. Uma linha que pedisse o que o ato recusaria levaria a pessoa a uma tela sem o
        que fazer, que é o que a FR-9840 proíbe.
        """
        from django.db.models import Exists, OuterRef, Q

        from processo_seletivo.avaliacoes.models import Avaliacao
        from processo_seletivo.interface.providencias import Providencia
        from processo_seletivo.recursos.models import (
            AtoDeInstrucao,
            DecisaoRecurso,
            JuizoDeAdmissibilidade,
            Recurso,
        )

        if not getattr(self, "_ha_recurso_esperando", False):
            return

        com_texto = r"\S"
        parecer_a_anexar = Q(
            ~Q(resultado_atacado__origem="DELIBERACAO"),
            resultado_atacado__avaliacao__parecer__regex=com_texto,
        ) | Q(
            Exists(
                Avaliacao.objects.filter(
                    deliberacao__resultado_id=OuterRef("resultado_atacado_id"),
                    parecer__regex=com_texto,
                )
            ),
            resultado_atacado__origem="DELIBERACAO",
        )
        pecas = list(
            Recurso.objects.filter(inscricao__edital_id=self.edital.id)
            .filter(
                Exists(
                    JuizoDeAdmissibilidade.objects.filter(recurso_id=OuterRef("pk"), admitido=True)
                )
            )
            .exclude(Exists(DecisaoRecurso.objects.filter(recurso_id=OuterRef("pk"))))
            .exclude(
                Exists(
                    AtoDeInstrucao.objects.filter(
                        recurso_id=OuterRef("pk"), especie=AtoDeInstrucao.Especie.PARECER
                    )
                )
            )
            .filter(resultado_atacado__isnull=False)
            .filter(parecer_a_anexar)
            .order_by("id")
            .values_list("id", flat=True)
        )
        if not pecas:
            return
        # **A instrução é de quem conduz, e tem tela própria** (197, FR-9961, FR-9962). Até ali a
        # única tela era a peça de quem julga, que exige a permissão de julgar, e o #643 tornou a
        # linha impedida para quem conduzia sem julgar. A tela de instrução abre pela base da gestão
        # da comissão, que é a pergunta do próprio ato: a linha volta a ser pendente para quem
        # conduz, com ou sem o papel de julgar, e leva à tela, e não à peça.
        sua = self.alcance.pratica(CONDUZ)
        pode = self.alcance.pode(CONDUZ)
        url = (
            reverse("interface:recurso-instrucao", args=[pecas[0]])
            if len(pecas) == 1
            else reverse("interface:recursos-a-instruir", args=[self.edital.id])
        )
        self.providencias.append(
            Providencia(
                natureza=INSTRUIR,
                chave=(INSTRUIR, str(self.edital.id)),
                onde="Recursos",
                lugar="Recursos admitidos, com o parecer atacado a anexar",
                ato=f"Instruir {_n(len(pecas), 'recurso admitido', 'recursos admitidos')}",
                situacao=PENDENTE,
                responsavel=CONDUZ,
                sua=sua,
                url=url if (sua or pode) else "",
                contagem=len(pecas),
            )
        )

    def _providencias_da_publicacao_das_inscricoes(self):
        """As publicações das inscrições devidas (196, FR-9815, linhas 20 a 22).

        **Só na leitura do Edital inteiro**, como a validade: a publicação é do Edital. A natureza
        vigente vem com as inscrições enviadas (`_perfis_das_inscricoes`); a cadeia se lê só com o
        preliminar vigente, e os recursos e as reavaliações só com o prazo dele terminado, pelas
        perguntas da própria tela da `148`.
        """
        from processo_seletivo.avaliacoes.domain.conjunto import recusa_por_inscricoes_em_curso
        from processo_seletivo.divulgacao.application import inscricoes as publicacao

        enviadas = sum(self.inscritos_por_perfil.values())
        em_curso = recusa_por_inscricoes_em_curso(
            self.conteudo, self.agora, suspensao=self.suspensao_das_inscricoes
        )
        if not enviadas or em_curso is not None:
            return
        analise, ids = analise_das_inscricoes(self.conteudo)
        vigente = self.publicacao_das_inscricoes
        fatos = {
            "encerradas": True,
            "enviadas": enviadas,
            "vigente": vigente,
            "analise": analise,
            "analise_concluida": (
                self._ha_analise_por_publicar(ids)
                if analise == ANALISE_DEPOIS
                else analise == ANALISE_ANTES
                and vigente in (None, "RECEBIDAS")
                and self._analise_concluida(ids, enviadas)
            ),
            "url": (
                reverse("interface:publicacoes-das-inscricoes", args=[self.edital.id])
                if self.alcance.publica
                else ""
            ),
        }
        if analise == ANALISE_ANTES and vigente == "PRELIMINAR":
            # Só aqui a cadeia se lê: o prazo e a Etapa do preliminar, e as perguntas da tela.
            atos = publicacao.cadeia(self.edital)
            preliminar = publicacao.recurso_ate_do_preliminar(atos)
            if (
                preliminar is not None
                and preliminar.recurso_ate
                and self.agora <= (preliminar.recurso_ate)
            ):
                fatos["prazo_ate"] = preliminar.recurso_ate
            else:
                etapa_id = publicacao.etapa_da_cadeia(atos)
                disputa = (
                    publicacao.disputa_em_aberto(self.edital, etapa_id, atos, self.agora)
                    if etapa_id
                    else []
                )
                fatos["disputa"] = disputa[0][1] if disputa else ""
        fatos["cpf_pendente"] = self.ha_caso_de_cpf and self._caso_de_cpf_pendente()
        onde = "A publicação das inscrições"
        for celula in situacoes_da_publicacao_das_inscricoes(fatos):
            self._acrescentar(
                celula, onde=onde, chave=(PUBLICAR_INSCRICOES, celula.ato, celula.situacao)
            )

    def _caso_de_cpf_pendente(self):
        """Há caso de CPF coincidente pendente? A porta que a tela da `148` pergunta (`aferir`).

        Só no Edital que tem caso: a recusa já lida pelo panorama responde sem consulta; sem ela, a
        participação se afere como a tela afere.
        """
        from processo_seletivo.coincidencias.application import participacao

        recusa = self._recusa_da_participacao
        if recusa is not None and recusa[0] == participacao.CASO_PENDENTE:
            return True
        return bool(
            participacao.aferir(edital_id=self.edital.id, instante=self.agora).casos_pendentes
        )

    def _ha_analise_por_publicar(self, ids):
        """A análise que segue as chamadas tem gente analisada que o ato vigente não publicou?

        **Só com a leva inteira concluída** — a tela recusa enquanto alguém que o corte alcançou
        está sem resultado (FR-5411, revista). Lê a participação que o Centro já leu, e só pergunta
        ao banco quando há alguém com resultado consolidado.
        """
        from django.db.models import Exists, OuterRef

        from processo_seletivo.divulgacao.models import InscricaoNaPublicacao
        from processo_seletivo.resultados.models import ResultadoEtapa

        for eid in ids:
            lida = self.etapas_no_edital.get(eid)
            if lida is None or not lida["participantes"]:
                continue
            estados = lida["estados"]
            if any(
                (estados.get(_uuid(i)) or estados.get(i) or ("",))[0] != "consolidada"
                for i in lida["participantes"]
            ):
                continue
            # Pelo resultado, e não só pela pessoa: o recurso deferido também se publica, porque
            # ali não há homologação que o traga depois.
            publicado = InscricaoNaPublicacao.objects.filter(
                resultado_id=OuterRef("pk"), publicacao__sucessoras__isnull=True
            )
            if (
                ResultadoEtapa.vigentes.filter(~Exists(publicado), etapa_id=eid)
                .filter(edital=self.edital)
                .exists()
            ):
                return True
        return False

    def _analise_concluida(self, ids, enviadas):
        """Toda inscrição enviada tem resultado vigente numa Etapa de análise? (FR-5411 da `148`).

        A pergunta da tela, e não a situação da Etapa no Centro: a análise das inscrições muitas
        vezes não alimenta marco nenhum, e ali o Centro a diz "sem efeito no GPS", sem nunca a dar
        por concluída. Uma consulta, só no Edital com análise e sem o preliminar.
        """
        from django.db.models import Count

        from processo_seletivo.inscricoes.models import Inscricao
        from processo_seletivo.resultados.models import ResultadoEtapa

        analisadas = (
            ResultadoEtapa.vigentes.filter(
                inscricao__edital=self.edital,
                inscricao__status=Inscricao.Status.SUBMETIDA,
                etapa_id__in=ids,
            )
            .values("etapa_id")
            .annotate(quantas=Count("inscricao", distinct=True))
            .values_list("quantas", flat=True)
        )
        return any(quantas >= enviadas for quantas in analisadas)

    def _providencias_da_validade(self):
        """O início da validade pendente, e o término a 60 dias ou menos (187, FR-8942, FR-8943).

        **Só na leitura do Edital inteiro**, como a passagem ao setor: a leitura de um Perfil é a da
        transição de um ato, e a validade é do Edital (D-001). Lê o conteúdo que o Andamento já tem,
        e não a versão de novo — uma ou duas consultas por Edital, e nenhuma sem regra estruturada.

        **Sem agendador**: o término próximo é lido agora, por quem abre a tela.
        """
        from processo_seletivo.divulgacao.application import validade
        from processo_seletivo.divulgacao.domain import validade as conta
        from processo_seletivo.interface.providencias import Providencia

        if not isinstance((self.conteudo or {}).get("validity"), dict):
            return
        leitura = validade.situacao_pelo_conteudo(self.edital, self.conteudo, self.agora)
        situacao = leitura.situacao
        if leitura.cancelado:
            return
        # Seu é de quem responde pela condução; o link, de quem a tela aceita (R-002).
        sua = self.alcance.responde
        url = (
            reverse("interface:validade-do-processo-seletivo", args=[self.edital.id])
            if self.alcance.conduz
            else ""
        )
        onde = "A validade do processo seletivo"
        if situacao.condicao == conta.INICIO_PENDENTE:
            self.providencias.append(
                Providencia(
                    natureza=VALIDADE,
                    chave=(VALIDADE, "inicio"),
                    onde=onde,
                    lugar=onde,
                    ato=(
                        "Registrar início da validade: o resultado definitivo foi publicado, e "
                        "convocar depende do registro"
                    ),
                    situacao=PENDENTE,
                    responsavel=CONDUZ,
                    sua=sua,
                    url=url,
                )
            )
        elif situacao.proxima_do_fim:
            self.providencias.append(
                Providencia(
                    natureza=VALIDADE,
                    chave=(VALIDADE, "termino"),
                    onde=onde,
                    lugar=onde,
                    ato=(
                        f"A validade termina em {situacao.termino:%d/%m/%Y}. Prorrogue, se o "
                        "Edital permitir e for o caso"
                    ),
                    situacao=PENDENTE,
                    responsavel=CONDUZ,
                    sua=sua,
                    url=url,
                    ate=situacao.fim,
                    origem=ORIGEM_VALIDADE,
                )
            )

    def _providencias_da_formalizacao(self):
        """Uma providência por causa com pessoa apta pendente (153, FR-6108 a FR-6113).

        **A contagem é da `formalizacao`, e não daqui** (D-004 da `153`): o relatório e as duas
        confirmações de encerrar leem a mesma `Passagem`, e uma segunda conta divergiria delas.

        **"Sua" pelo predicado da tela de destino** (FR-6111), e não por `Alcance.pratica`: o
        encerramento do Processo fecha os atos da comissão, mas não a formalização (FR-3710 da
        `117`). Quem conduz continua definindo, quem administra os acessos e a presidência continuam
        designando, e o setor continua exportando.

        **Designar segue `pode_designar`** (FR-6708 da `117`, como a D-006 da `153` previa), e o
        link vai à tela de cada base: a de acessos para `acesso:gerir`, a da definição para a
        presidência.

        **Exportar se parte pela designação** (218, FR-12240, FR-12241). A contagem era a do Edital,
        e quem atende um Perfil recebia a atividade das pessoas de outro. Agora a da pessoa conta só
        os Perfis dela, com o link, e as demais ficam numa segunda providência do setor, sem link:
        as duas somam a causa, e o Centro continua dizendo o mesmo total.
        """
        from processo_seletivo.formalizacao.application import passagem as pa
        from processo_seletivo.formalizacao.application import situacao

        designacao = self._designacao_do_setor()
        leitura = pa.ler(self.edital, com_saidas=designacao is not None)
        minha = leitura.no_alcance(designacao) if leitura and designacao else None
        self._quem_deixou_de_ser_apto(minha)
        passagem = pa.da_leitura(self.edital, leitura)
        if passagem is None:
            return None
        edital_id = self.edital.id
        for causa, quantas in passagem.causas:
            pode = None
            if causa == pa.SEM_DEFINICAO:
                responsavel = CONDUZ
                # Seu é de quem responde pela condução; o link, de quem a tela aceita (R-002).
                sua = self.alcance.responde
                pode = self.alcance.conduz
                url = reverse("interface:formalizacao-definicao", args=[edital_id])
                url += "#documentos-definidos"
            elif causa == pa.SEM_QUEM_RECEBA:
                responsavel = ACESSOS
                sua, url = _onde_designar(self.ator, self.edital)
            else:
                responsavel = SETOR
                url = reverse("interface:formalizacao-edital", args=[edital_id])
                novas = passagem.com_documento_novo
                minhas = minha.quantas(situacao.A_EXPORTAR) if minha else 0
                if minhas and minhas < quantas:
                    self._da_formalizacao(
                        causa,
                        minhas,
                        onde=razao_de_exportar(
                            minhas, len(minha.faltas), quais=" nos Perfis que você atende"
                        ),
                        responsavel=responsavel,
                        sua=True,
                        url=url,
                    )
                    quantas -= minhas
                    self._da_formalizacao(
                        causa,
                        quantas,
                        onde=razao_de_exportar(
                            quantas, novas - len(minha.faltas), quais=" noutros Perfis"
                        ),
                        responsavel=responsavel,
                        sua=False,
                        url="",
                        chave="a_exportar_noutros_perfis",
                    )
                    continue
                sua = bool(minhas)
            self._da_formalizacao(
                causa,
                quantas,
                onde=razao_da_passagem(causa, quantas, passagem),
                responsavel=responsavel,
                sua=sua,
                url=url if (pode if pode is not None else sua) else "",
            )
        return passagem

    def _designacao_do_setor(self):
        """A designação vigente do ator neste Edital, se ele tem o papel; senão, `None`."""
        from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
        from processo_seletivo.formalizacao.domain.autorizacao import designacoes_vigentes

        if self.ator is None or not self.ator.can(nomes_da_formalizacao.CAPACIDADE):
            return None
        return (
            designacoes_vigentes(pessoa=self.ator.subject, edital=self.edital)
            .order_by("-designado_em", "-id")
            .first()
        )

    def _quem_deixou_de_ser_apto(self, minha):
        """A atividade de ver quem deixou de ser apto depois de exportado (218, FR-12242, D-003).

        Só para a pessoa designada, só com as pessoas dos Perfis dela, e por sessenta dias a partir
        do que tirou a aptidão: nada se grava, e sem prazo a linha não sairia nunca. A página não
        tem prazo. **Existe mesmo sem ninguém apto**: é quando todos desistiram que ela mais serve.
        """
        from processo_seletivo.formalizacao.application import situacao
        from processo_seletivo.interface import quadro_da_formalizacao

        agora = self.agora
        recentes = [saida for saida in minha.saidas if saida.recente(agora)] if minha else []
        if not recentes:
            return
        self._da_formalizacao(
            situacao.DEIXARAM,
            len(recentes),
            onde=(
                f"{_n(len(recentes), 'pessoa deixou de ser apta', 'pessoas deixaram de ser aptas')}"
                f"; a última, em {_data(max(saida.em for saida in recentes))}"
            ),
            responsavel=SETOR,
            sua=True,
            url=quadro_da_formalizacao.endereco(
                self.edital, grupo=situacao.DEIXARAM, ancora="#relacao"
            ),
        )

    def _da_formalizacao(self, causa, quantas, *, onde, responsavel, sua, url, chave=""):
        from processo_seletivo.interface.providencias import Providencia

        self.providencias.append(
            Providencia(
                natureza=FORMALIZACAO,
                chave=(FORMALIZACAO, chave or causa),
                onde=onde,
                lugar=onde,
                ato=ATOS_DA_PASSAGEM[causa],
                situacao=PENDENTE,
                responsavel=responsavel,
                sua=sua,
                url=url,
                contagem=quantas,
            )
        )

    # --- a providência ---------------------------------------------------------------------

    def _acrescentar(self, celula, *, onde, marco=None, perfil=None, lista=None, chave=None):
        from processo_seletivo.interface.providencias import Providencia

        if not celula.em_aberto:
            return
        sua = self.e_sua(celula, perfil)
        pode = self.pode_praticar(celula, perfil)
        if celula.quem_resolve == RETIFICA and self.edital.status != "PUBLICADO":
            # Só o Edital publicado se retifica (item 4 da revisão).
            celula = replace(celula, quem_resolve="")
        self.providencias.append(
            Providencia.da_celula(
                celula,
                onde=onde,
                sua=sua,
                pode=pode,
                url_do_marco=(
                    reverse("interface:marco", args=[self.edital.id, marco.get("id")])
                    if marco and (self.alcance.consulta or self.alcance.publica)
                    else ""
                ),
                pode_resolver=self.alcance.pode(celula.quem_resolve),
                url_da_saida=(
                    reverse("interface:retificar", args=[self.edital.id])
                    if celula.quem_resolve == RETIFICA and self.alcance.retifica
                    # Sem presidência, quem conduz a designa na comissão (248, FR-15113). A linha
                    # trazia o endereço e a tela não o mostrava: dizia à gestora que quem resolve
                    # é "quem conduz a seleção", que era ela.
                    else celula.url
                    if celula.natureza == ALOCAR and self.alcance.conduz
                    else ""
                ),
                chave=chave
                or (
                    celula.natureza,
                    str(marco.get("id")) if marco else "",
                    celula.situacao,
                    celula.responsavel,
                    celula.ato,
                    # "Convocar 3 titulares" em duas listas são dois atos, como em `agrupar`: sem a
                    # lista na chave, Minhas atividades mostrava um e perdia o outro (291).
                    *((lista,) if lista and re.search(r"\d", celula.ato) else ()),
                ),
                marco_id=str(marco.get("id")) if marco else "",
                perfil_id=str(perfil.get("id")) if perfil else "",
                lista=lista,
                lugar=(perfil.get("name") or "") if (perfil and lista) else onde,
            )
        )

    def e_sua(self, celula, perfil=None):
        """Se a pessoa pratica o ato desta célula agora — a regra única do nível 1 e das transições.

        As transições (FR-4090) a leem daqui, e não refazem a pergunta: a confirmação de "sua" tem
        três formas (a porta do papel, a mesa da `104`, a alocação à conferência), e uma cópia dela
        na view divergiria na primeira mudança (item 1 do code review das transições).
        """
        if celula.situacao not in A_PRATICAR:
            return False
        if celula.natureza == AVALIAR:
            # O link da mesa só existe para quem tem inscrição pendente nela (a carga da `104`).
            return bool(celula.url)
        if celula.responsavel == CONFERE:
            return self._pode_conferir(perfil)
        return self.alcance.pratica(celula.responsavel)

    def pode_praticar(self, celula, perfil=None):
        """Se a tela do ato aceitaria a pessoa agora — o link, e não a marca (196, R-002).

        Difere de `e_sua` só para o Gestor num Processo com presidência ativa: ele pode, e não é
        dele.
        """
        if celula.situacao not in A_PRATICAR:
            return False
        if celula.natureza == AVALIAR:
            return bool(celula.url)
        if celula.responsavel == CONFERE:
            return self.alcance.conduz or (perfil is not None and self._confere(perfil))
        return self.alcance.pode(celula.responsavel)

    def _pode_conferir(self, perfil):
        return self.alcance.responde or (perfil is not None and self._confere(perfil))


# ---------------------------------------------------------------------------------------------
# A passagem ao setor (153)
# ---------------------------------------------------------------------------------------------

#: O ato de cada causa (FR-6108). Sem número, para que o agrupamento da `127` não os junte (D-016).
ATOS_DA_PASSAGEM = {
    "sem_definicao": "Definir os documentos que vão ao setor",
    "sem_quem_receba": "Designar quem recebe os documentos",
    "a_exportar": "Exportar os documentos das pessoas aptas",
    # Quem já saiu num pacote e não está mais apto (218, FR-12242).
    "deixaram": "Ver quem deixou de ser apto depois de exportado",
}


def razao_de_exportar(quantas, com_documento_novo, *, quais=""):
    """Quantas pessoas falta exportar. Se alguma já saiu e tem documento novo, a frase não diz que
    ela está sem documento nenhum (218, FR-12207)."""
    todos = "todos os " if com_documento_novo else ""
    return (
        f"{_n(quantas, 'pessoa apta', 'pessoas aptas')}{quais} ainda sem {todos}documentos "
        "disponibilizados"
    )


def razao_da_passagem(causa, quantas, passagem):
    """A contagem da causa, numa frase só (FR-6110, FR-6113). Contagem do Edital, sem Perfil."""
    pessoas = _n(quantas, "pessoa apta", "pessoas aptas")
    if causa == "sem_definicao":
        return f"{pessoas} para formalização; nenhum documento definido para o setor"
    if causa == "sem_quem_receba":
        if not passagem.designadas:
            frase = "ninguém está designado para receber os documentos deste Edital"
        else:
            frase = f"{pessoas} de {'Perfil' if quantas == 1 else 'Perfis'} sem designação"
        if not passagem.com_o_papel:
            frase += ". Antes, é preciso conceder o papel Formalização a alguém do setor"
        return frase
    return razao_de_exportar(quantas, passagem.com_documento_novo)


# ---------------------------------------------------------------------------------------------
# Texto
# ---------------------------------------------------------------------------------------------


def _com_os_metodos_resolvidos(conteudo):
    """O conteúdo com cada marco por sorteio levando o método que o governa (item 7 da revisão).

    O método pode vir do marco ou ser o comum do Edital (029, FR-429), e a forma da ordem é a de
    `marco_ordena_por_sorteio`, que é a que a condução usa. As regras puras daqui leem só o marco;
    resolver uma vez, na entrada, é o que impede a composição (D-011) e a expectativa (D-019) de
    lerem o marco do Edital que declara o método uma vez só como se não sorteasse.
    """
    from processo_seletivo.editais.domain import marcos

    perfis = []
    for perfil in conteudo.get("profiles") or []:
        resolvidos = []
        for marco in perfil.get("classificationMilestones") or []:
            if marco.get("id") and marcos.marco_ordena_por_sorteio(
                conteudo, perfil_id=perfil.get("id"), marco_id=marco["id"]
            ):
                metodo = marcos.metodo_que_governa(
                    conteudo, perfil_id=perfil.get("id"), marco_id=marco["id"]
                )
                marco = {**marco, "orderProduction": "POR_SORTEIO", "drawMethod": metodo or {}}
            resolvidos.append(marco)
        perfis.append({**perfil, "classificationMilestones": resolvidos})
    return {**conteudo, "profiles": perfis}


def _citadas_pelos_marcos(marcos):
    """As Etapas que os marcos citam: enumeradas, governadas, de habilitação ou de desempate."""
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.classificacao.domain.desempate import etapas_do_desempate

    saida = set()
    for marco in marcos:
        saida.update(str(e) for e in marco.get("stages") or [])
        saida.update(etapas_do_desempate(marco))
        governada = faixa.etapa_governada(marco.get("cutRule"))
        if governada:
            saida.add(str(governada))
        habilitacao = (marco.get("drawMethod") or {}).get("qualifyingStageId")
        if habilitacao:
            saida.add(str(habilitacao))
    return saida


def _rotulos_curtos(perfil):
    """`{lista: rótulo}` para o nível 1: "Ampla concorrência" e o código de cada Modalidade (D-020).

    O rótulo da derivação única diz o que o recorte é ("Ampla concorrência (linha geral do
    quadro)", "Pessoa com Deficiência (PcD) (PCD)"), e é o certo na matriz e nas telas de ato. Na
    linha de uma providência, ao lado do nome do Perfil, ele dobrava a linha; o código é o que o
    Edital publica e o que a pessoa reconhece.
    """
    saida = {"": "Ampla concorrência"}
    for modalidade in perfil.get("competitionModalities") or []:
        if isinstance(modalidade, dict) and modalidade.get("id"):
            saida[str(modalidade["id"])] = modalidade.get("code") or modalidade.get("name") or ""
    return saida


def _ocorrencia_valida(ocorrencia):
    """A ocorrência com que a tela do sorteio oferece sortear (item 5 da revisão)."""
    return (
        ocorrencia is not None
        and not ocorrencia.indisponivel
        and ocorrencia.ocorrida_nao_antes_de is not None
    )


def _chave(lista_id):
    return str(lista_id) if lista_id else ""


def _uuid(texto):
    from uuid import UUID

    try:
        return UUID(str(texto))
    except ValueError:
        return texto


def _pendentes_do_objeto(objeto):
    """As pendentes do avaliador, pela quantidade que o objeto da `104` carrega."""
    return (objeto.quantidade or 0) if objeto is not None else 0


def _n(quantos, singular, plural=None):
    quantos = quantos or 0
    if plural is None:
        plural = singular + "s"
    return f"{quantos} {singular if quantos == 1 else plural}"


def _data(instante):
    if instante is None:
        return ""
    if isinstance(instante, datetime):
        return f"{timezone.localtime(instante):%d/%m/%Y}"
    return f"{instante:%d/%m/%Y}"


def _data_e_hora(instante):
    """O vencimento da convocação é instante, e não dia: o prazo pode acabar no meio da tarde."""
    if isinstance(instante, datetime):
        return f"{timezone.localtime(instante):%d/%m/%Y às %H:%M}"
    return _data(instante)


def _lista_de_nomes(nomes):
    nomes = list(nomes)
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _sem_marcacao(texto):
    return texto.replace("**", "")


def _frase(texto):
    """A frase da tela do ato, sem o ponto final — a apresentação acrescenta o dela."""
    texto = _sem_marcacao(texto or "").strip()
    return texto[:-1] if texto.endswith(".") else texto


# ---------------------------------------------------------------------------------------------
# O nível 2: o "Andamento da seleção" (B2, FR-4100 a FR-4110) — puro
# ---------------------------------------------------------------------------------------------

#: Como cada ponto de marco se diz no resumo em palavras ("sorteio 3 de 3").
NOMES_NO_RESUMO = {
    RELACAO: "relação",
    SORTEIO: "sorteio",
    ORDEM: "ordem",
    CORTE: "corte",
    APURACAO: "apuração",
}


def resumo_do_perfil(perfil):
    """A linha recolhida do Perfil, em palavras (FR-4101): quantas listas e onde cada ato está.

    **Contagem de feitos sobre os que se aplicam**, como a condução do marco conta (049, FR-814):
    contar o obsoleto faria o Perfil parecer pronto com um ato que o sistema sabe estar para trás. O
    resultado diz a natureza do que foi publicado, e a convocação diz quantas providências tem — a
    contagem que manda olhar, e não um percentual.
    """
    listas = len(perfil.listas)
    partes = [f"{listas} {'lista' if listas == 1 else 'listas'}"]
    etapas = [
        _primeira(p) for p in perfil.pontos if p.tipo == ETAPA and p.grupo != GRUPO_SEM_EFEITO
    ]
    # Sobre as que se aplicam, como os atos do marco (item 9 da revisão do B2): a Etapa em que
    # ninguém do Perfil participa não conta nem como feita nem como falta.
    etapas = [c for c in etapas if c is not None and c.situacao != NAO_SE_APLICA]
    if etapas:
        feitas = sum(1 for c in etapas if c.situacao == FEITO)
        partes.append(f"Etapas {feitas} de {len(etapas)}")
    for tipo, nome in NOMES_NO_RESUMO.items():
        celulas = [c for p in perfil.pontos if p.tipo == tipo for c in _por_lista(p, perfil)]
        aplicaveis = [c for c in celulas if c.situacao != NAO_SE_APLICA]
        if aplicaveis:
            feitas = sum(1 for c in aplicaveis if c.situacao == FEITO)
            partes.append(f"{nome} {feitas} de {len(aplicaveis)}")
    partes.append(_resultado_em_palavras(perfil))
    from processo_seletivo.interface.providencias import agrupar

    # Agrupadas como o nível 1 as agrupa (D-016), inclusive as que esperam; as das Etapas, que são
    # do Edital, ficam no nível 1 e em "Etapas X de Y". **E a frase diz isso** (135, D-004,
    # FR-4684): ao lado do "2 providências em aberto" do cartão, um "1 providência em aberto" sem
    # escopo parecia contradição (A-07 do estudo de 09/11). Somar as Etapas contaria duas vezes a
    # mesma providência num Edital de dois Perfis.
    em_aberto = len(agrupar(perfil.providencias))
    if em_aberto:
        providencias = "providência" if em_aberto == 1 else "providências"
        partes.append(f"{em_aberto} {providencias} em aberto nos marcos")
    return " · ".join(p for p in partes if p)


def _resultado_em_palavras(perfil):
    """A natureza do que o público lê, sobre as listas em que há o que divulgar (item 1).

    Lê o `divulgado` de qualquer situação (135, FR-4679): o preliminar na janela recursal é
    *Aguarda*, e continua publicado. "Definitivo" só quando todas as listas o têm; publicado em
    parte, diz quantas. Lia a palavra na nota, e por isso a célula *Depois* do preliminar com a
    ordem obsoleta, que não tem nota, contava como não publicada (research R-006).

    **O *Obsoleto* conta como publicado e nunca como definitivo**, como antes: o definitivo de um
    ato anterior não é o definitivo da lista.
    """
    resultados = [c for p in perfil.pontos if p.tipo == RESULTADO for c in _por_lista(p, perfil)]
    aplicaveis = [c for c in resultados if c.situacao != NAO_SE_APLICA]
    if not aplicaveis:
        return ""
    publicadas = [
        c for c in aplicaveis if c.divulgado in (PRELIMINAR, DEFINITIVO) or c.situacao == OBSOLETO
    ]
    definitivas = [c for c in publicadas if c.divulgado == DEFINITIVO and c.situacao != OBSOLETO]
    if not publicadas:
        return "resultado não publicado"
    if len(publicadas) < len(aplicaveis):
        return f"resultado publicado em {len(publicadas)} de {len(aplicaveis)} listas"
    if len(definitivas) == len(aplicaveis):
        return "resultado definitivo"
    return "resultado preliminar"


def _por_lista(ponto, perfil):
    return [c for lista, _ in perfil.listas for c in [ponto.celula(lista)] if c is not None]


def _primeira(ponto):
    return next(iter(ponto.celulas.values()), None)


def matricula_fora(perfil):
    """FR-4109, D-003: toda convocação do Perfil tem desfecho, e nada falta ocupar."""
    convocacoes = [c for p in perfil.pontos if p.tipo == CONVOCACAO for c in _por_lista(p, perfil)]
    aplicaveis = [c for c in convocacoes if c.situacao != NAO_SE_APLICA]
    # `contagem` da célula feita é quantas convocações seguem sem desfecho (item 5 da revisão).
    return bool(aplicaveis) and all(
        c.situacao == FEITO and c.nota and c.contagem == 0 for c in aplicaveis
    )


def linha_das_inscricoes(inscricoes):
    """ "Inscrições encerradas em 20/10/2026 · 14 enviadas" (FR-4101), do período publicado."""
    from processo_seletivo.inscricoes.domain import periodo

    enviadas = inscricoes.get("enviadas") or 0
    quantas = f"{enviadas} {'enviada' if enviadas == 1 else 'enviadas'}"
    fim = inscricoes.get("fim")
    estado = inscricoes.get("estado")
    if inscricoes.get("cancelado"):
        # O período cancelado é encerrado sem ter terminado (`periodo.Periodo`, item 2 da revisão
        # do B2): "encerradas em" com o término publicado poria uma data que não aconteceu.
        return f"Período de inscrições cancelado · {quantas}"
    suspensa = inscricoes.get("suspensa_desde")
    if estado == periodo.SUSPENSO:
        # Suspensas, e não "não designado" (194, T-005, FR-9657): é o ramo que um estado novo
        # pegaria por omissão, e o pior que poderia pegar.
        return f"Inscrições suspensas desde {_data(suspensa)} · {quantas}"
    if estado == periodo.ENCERRADO and suspensa:
        # O término passou com a suspensão aberta (194, `QE-2`, FR-9674).
        return (
            f"Inscrições suspensas em {_data(suspensa)} e encerradas no término publicado, "
            f"{_data(fim)}, sem retomada · {quantas}"
        )
    if estado == periodo.ENCERRADO:
        quando = f" em {_data(fim)}" if fim else ""
        return f"Inscrições encerradas{quando} · {quantas}"
    if estado == periodo.ABERTO:
        ate = (
            f" até {timezone.localtime(fim):%d/%m/%Y às %H:%M}"
            if fim
            else ", sem término declarado"
        )
        return f"Inscrições abertas{ate} · {quantas} até agora"
    if estado == periodo.FUTURO:
        return "Inscrições ainda não abertas"
    return f"Período de inscrições não designado · {quantas}"


__all__ = [
    "AGUARDA",
    "DEPOIS",
    "FEITO",
    "IMPEDIDO",
    "NAO_SE_APLICA",
    "OBSOLETO",
    "PENDENTE",
    "REINGRESSO_NO_CORTE",
    "Andamento",
    "Celula",
    "da_lista",
    "do_edital",
    "expectativa_das_etapas",
    "linha_das_inscricoes",
    "resumo_do_perfil",
    "sequencia_do_perfil",
]


def _onde_designar(ator, edital):
    """Se o ator designa neste Edital, e a tela em que ele o faz (FR-6708 da `117`).

    A de acessos para `acesso:gerir`, que é a dele desde a `117`; a seção "Quem acessa os
    documentos" da definição para a presidência, que não alcança a de acessos.
    """
    from processo_seletivo.formalizacao.domain.autorizacao import pode_designar
    from processo_seletivo.seguranca.acessos import GERIR

    base = pode_designar(ator, edital)
    if base is None:
        return False, ""
    if base == GERIR:
        return True, f"{reverse('interface:acessos-formalizacao')}?edital={edital.id}"
    return True, f"{reverse('interface:formalizacao-definicao', args=[edital.id])}#quem-acessa"

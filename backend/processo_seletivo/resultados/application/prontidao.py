"""Quem participa da Etapa, e o que impede cada um de ser consolidado.

Uma leitura, um número de consultas **constante**, e uma partição: cada participante ocupa
exatamente um estado, e a soma deles é o total. Sem isso, resumo e detalhe filtrado divergiriam, e
a presidência teria dois números para a mesma Etapa.

**Por que a classificação é Python sobre conjuntos, e não SQL.** A compatibilidade normativa
compara conteúdo publicado de duas Versões Consolidadas; isso não se exprime em agregação. O que
não se pode é pagar uma consulta por inscrição — e não se paga: o conjunto elegível vem numa
consulta só, com a versão junto, e a comparação acontece em memória sobre ele.

**A participação tem duas regras, e elas têm alcances diferentes** (D-003). A eliminação em
qualquer Etapa anterior exclui sempre; a exigência de habilitação é da imediatamente anterior e só
vale depois que ela produz Resultado, e só se ela puder habilitar (RC-112, decisão de 28/09). A
verificação da reserva — a Etapa restrita e eliminatória — é exigida desde o começo e em toda Etapa
seguinte (225, FR-12767, decisão de 26/12). Fora disso, a Etapa seguinte conserva o conjunto da 012
— e é isso que impede esta feature de esvaziar permanentemente a Etapa seguinte de um Edital de
leitura múltipla, que a V1 não consolida.
"""

from collections import namedtuple
from functools import reduce
from operator import or_
from uuid import UUID

from django.db.models import BooleanField, Exists, ExpressionWrapper, OuterRef, Q

from processo_seletivo.avaliacoes.application.selectors import avaliacoes_elegiveis
from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas

# **Só `classificacao.models`, e nunca `classificacao.application.*`.**
# `classificacao/application/calculo.py` já importa **este** arquivo: o primeiro import do pacote de
# aplicação daquele app fecharia o ciclo, e o erro apareceria na primeira importação de qualquer um
# dos dois, num arquivo sorteado, longe da causa. `classificacao/models.py` não importa
# `resultados`, e é o que mantém o caminho aberto (014, R-005).
from processo_seletivo.classificacao.models import Corte, ItemDoCorte
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.recursos.application.selectors import reavaliacoes_pendentes
from processo_seletivo.resultados.application.selectors import (
    conteudos_das_versoes,
    eliminadas_ate,
    ha_resultado_em,
    inscricoes_com_resultado,
    seguem_de,
)
from processo_seletivo.resultados.domain import deliberacao
from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho
from processo_seletivo.resultados.domain.compatibilidade import incompatibilidade
from processo_seletivo.resultados.domain.progressao import etapas_anteriores
from processo_seletivo.resultados.domain.regra import impedimento_da_regra
from processo_seletivo.resultados.models import ResultadoEtapa

# Os cinco estados de prontidão. Formam partição: toda inscrição submetida do Edital ocupa um, e
# apenas um. `PENDENTE` e `CONSOLIDADO` da spec aparecem aqui como ausência e presença de linha —
# não há coluna de workflow, e ela não diria nada que a existência do Resultado já não diga.
ELIMINADA_ANTES = "eliminada-antes"
# **O que satisfaz a exigência de habilitação da anterior** (164, FR-7011). A retirada da reserva
# não é eliminação: a inscrição continua na ampla, e as Etapas seguintes são da ampla também.
# Tratá-la como não habilitada a pararia na Etapa seguinte, e a ampla seria letra morta.
SEGUEM = ("HABILITADA", "RETIRADA_DA_RESERVA")
AGUARDANDO_ANTERIOR = "aguardando-anterior"
CONSOLIDADA = "consolidada"
PRONTA = "pronta"
# **Não se chama `IMPEDIDA`, e o nome é a correção de um defeito de leitura.** "Impedimento" já
# tem dono neste sistema: é o conflito de interesse que a `012` manda declarar entre avaliador e
# candidato (`FR-042`). O contador da Mesa dizia "6 com impedimento" na mesma tela que oferece
# "Impedimentos", e a leitura natural — "seis candidatos têm conflito com a banca" — era o
# contrário do que o número conta: são seis que ainda não podem ser consolidados, quase sempre
# porque ninguém avaliou. Os motivos abaixo mostram por que "aguardando avaliação" também não
# serviria: conclusões demais e divergência de conteúdo caem aqui e não são espera.
NAO_CONSOLIDAVEL = "nao-consolidavel"
# O sexto estado, e o único que a 018 acrescenta. Ele existe porque a inscrição com reavaliação
# determinada **tem** Resultado — e por isso a prontidão a chamava de `consolidada`, escondendo
# justamente a pendência que a decisão criou. Quem organiza a Etapa precisa vê-la como trabalho a
# fazer, e não como trabalho feito (FR-067).
REAVALIACAO = "reavaliacao-determinada"

REAVALIACAO_PENDENTE = "reavaliação determinada por recurso, ainda não cumprida"

# O sétimo estado, e o único que a 014 acrescenta. Ele existe porque quem ficou fora da faixa **não
# é** eliminado nem está aguardando a Etapa anterior: ele foi considerado, tem posição na ordem, e a
# norma publicada o deixou de fora. Chamá-lo de qualquer um dos outros seis apagaria a diferença que
# é do candidato — "não fui chamado" contra "não sei por quê" (014, FR-210, UX-026).
FORA_DO_CORTE = "fora-do-corte"

# O oitavo estado, e o único que a 163 acrescenta. A inscrição fora do alcance **não participa** da
# Etapa, como a fora do corte, mas por outra razão, que é do Edital e não da ordem: a Etapa não se
# aplica à Modalidade dela. Ele precede todos os outros — eliminação anterior, espera e faixa são
# perguntas sobre quem a Etapa alcança, e para quem ela não alcança nenhuma delas se faz (FR-6976).
FORA_DO_ALCANCE = "fora-do-alcance"
FORA_DO_ALCANCE_MOTIVO = "a Modalidade da inscrição está fora do alcance desta Etapa"

#: A conclusão elegível, reduzida ao que a prontidão precisa saber sobre ela.
#:
#: Tupla, e não modelo: comparar a norma de mil avaliações exige a pontuação, a identidade e o
#: conteúdo da versão — e materializar mil `Avaliacao` com `select_related("versao")` traria mil
#: cópias do Edital inteiro em JSON para ler quatro campos. Quem precisa do objeto é a
#: consolidação, que o busca para as inscrições selecionadas, e não para a Etapa inteira.
# A conclusão como o Resultado precisa copiá-la: a forma diz qual dos dois campos vale, e o
# outro vem vazio (013, D-008). `versao_id` entra porque o Resultado passou a **guardar** a norma,
# em vez de alcançá-la por `avaliacao__versao` — e ela já vinha na mesma leitura, para resolver o
# conteúdo (D-1).
Conclusao = namedtuple(
    "Conclusao",
    ("avaliacao_id", "forma", "pontuacao", "sentido", "versao_id", "conteudo", "concluida_em"),
    defaults=(None, None, None),
)

SEM_CONCLUSAO = "ainda não há avaliação concluída para esta inscrição"
# **A Etapa colegiada espera os N pareceres** (165, FR-7062, D-005). Continua sendo
# `NAO_CONSOLIDAVEL` — o estado de quem ainda não pode ser consolidado —, com o motivo que diz
# quanto falta, e as contagens a separam das demais (FR-7079). Um estado novo obrigaria toda tela
# que lê a partição a aprender um nome para a mesma pergunta: "por que esta não está pronta?".
FALTAM_PARECERES = "{verbo} {faltam} de {previstos} pareceres"


class FaltamPareceres(str):
    """O motivo de quem espera pareceres, marcado pelo tipo, e não pela redação (FR-7079).

    É uma `str`, e continua sendo o motivo que toda tela lê; a contagem pergunta pelo tipo, e uma
    revisão de redação da frase não a zera em silêncio.
    """


PARECERES_DEMAIS = (
    "há {quantos} pareceres concluídos onde o Edital prevê {previstos}, e o sistema não escolhe "
    "quais contam"
)
CONCLUSOES_DEMAIS = (
    "há {quantas} avaliações concluídas onde o Edital prevê uma, e o sistema não escolhe qual vale"
)


def participacao_detalhada(*, edital, etapa_id, vigentes=None, conteudo=None, exigir_periodo=True):
    """A partição de `_participacao` sem quem espera o corte, que já está em `aguardando`."""
    return _participacao(
        edital=edital,
        etapa_id=etapa_id,
        vigentes=vigentes,
        conteudo=conteudo,
        exigir_periodo=exigir_periodo,
    )[:6]


def _participacao(*, edital, etapa_id, vigentes=None, conteudo=None, exigir_periodo=True):
    """`(participantes, eliminadas, aguardando)` — as duas regras de D-003, nesta ordem.

    **É a única fonte da participação**, e é por isso que ela vive aqui e não em cada superfície.
    A distribuição, a Mesa, a inscrição de trabalho, o documento e a próxima pendente perguntam
    todas a mesma coisa, e a resposta precisa ser a mesma nas cinco — senão a organização exclui e
    a Mesa entrega, que é a pior combinação possível.

    `vigentes` chega por parâmetro quando quem chama já o resolveu: a tela da Etapa lê o conteúdo
    publicado uma vez e o entrega, em vez de cada seletor relê-lo.
    """
    # **Uma leitura do conteúdo publicado serve às duas perguntas.** As Etapas anteriores e os
    # marcos que governam esta Etapa saem do mesmo documento, e lê-lo duas vezes é a consulta a mais
    # que os orçamentos da 011, da 012 e da 015 não têm.
    if conteudo is None:
        conteudo = conteudo_vigente(edital)
    if vigentes is None:
        vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    # **A condição do corte entra como anotação da consulta que já ia acontecer**, e não como uma
    # segunda leitura: `fora_do_corte` sozinho custaria a consulta a mais que o orçamento da tela da
    # Etapa não tem — foi o que a primeira redação fazia, e o teste de orçamento a reprovou.
    faixas = faixas_que_governam(edital, etapa_id, conteudo=conteudo)
    casos, proprio = _casos_da_progressao(edital, etapa_id, vigentes, conteudo)
    verificacoes = _verificacoes_anteriores(edital, etapa_id, vigentes, conteudo)
    # A porta em todo Edital (193, FR-9500): a `182` a pulava no Edital sem a regra.
    # `exigir_periodo=False` para as leituras que não são ato da FR-8451 — a tela da distribuição,
    # que espera o fim do período com aviso próprio, a agenda e o aviso da Etapa. Os atos recusam
    # sozinhos, pela própria porta (`exigir_inscricoes_efetivas`, `aferir_e_exigir`).
    from django.utils import timezone

    from processo_seletivo.coincidencias.application.divergencias import RESULTADO
    from processo_seletivo.coincidencias.application.participacao import aferir_e_exigir

    afericao_de_cpf, _ = aferir_e_exigir(
        edital=edital,
        instante=timezone.now(),
        operacao="determinar a participação na Etapa",
        cadeia=RESULTADO,
        corrige_cadeia=True,
        exigir_periodo=exigir_periodo,
    )
    efetivas_de_cpf = set(afericao_de_cpf.inscricoes_efetivas)
    linhas = [
        linha
        for linha in (
            Inscricao.objects.filter(edital=edital, status=Inscricao.Status.SUBMETIDA)
            .annotate(
                na_faixa=ExpressionWrapper(
                    _dentro_da_faixa(
                        faixas,
                        OuterRef("pk"),
                        OuterRef("profile_id"),
                        OuterRef("modality_id"),
                        _que_retiram(vigentes, etapa_id),
                        perfis_que_cortam(edital, etapa_id, conteudo),
                    ),
                    output_field=BooleanField(),
                ),
                # **A segunda anotação sai de graça na mesma consulta**, e é ela que evita a
                # pergunta "existe corte?" custar um round-trip só para decidir se vale conferir
                # a obsolescência.
                ha_corte=ExpressionWrapper(
                    Exists(_do_recorte(faixas, OuterRef("profile_id"), OuterRef("modality_id"))),
                    output_field=BooleanField(),
                ),
            )
            .values_list("id", "na_faixa", "ha_corte", "modality_id")
        )
        if linha[0] in efetivas_de_cpf
    ]
    submetidas = {identidade for identidade, _, _, _ in linhas}
    modalidades = {identidade: modalidade for identidade, _, _, modalidade in linhas}
    # **A quarta regra, da 163: o alcance** (FR-6971). Vem da mesma consulta, pela Modalidade que
    # ela já trazia, e não custa nada onde a Etapa alcança todas.
    fora_do_alcance = (
        set()
        if proprio is None
        else {
            identidade
            for identidade, modalidade in modalidades.items()
            if not _satisfaz(modalidade, proprio, frozenset())
        }
    )
    fora = {identidade for identidade, dentro, existe, _ in linhas if not dentro and existe}
    # **Sem faixa que a alcance e sem estar dentro, ela espera o corte** (FR-214, emendada), e não
    # ficou fora de um: ninguém a cortou ainda.
    esperam_o_corte = {i for i, dentro, existe, _ in linhas if not dentro and not existe}
    # **`None` quando não houve linha para perguntar**, e não `False`: com a coleção vazia a
    # anotação não responde nada, e tratar isso como "não há corte" faria a tela de uma Etapa sem
    # inscrição submetida afirmar que está em dia quando o corte dela está obsoleto. Quem precisar
    # da resposta ali pergunta ao banco — é uma consulta, e não há listagem a proteger.
    ha_corte = any(existe for _, _, existe, _ in linhas) if linhas else None
    anteriores = [identidade for identidade, _ in etapas_anteriores(vigentes, etapa_id)]
    eliminadas = eliminadas_ate(edital=edital, etapas_ids=anteriores) & submetidas

    aguardando = esperam_o_corte - eliminadas
    # O gate, e só ele: a exigência de habilitação fica dormente enquanto a Etapa anterior não
    # produziu Resultado nenhum, ou não pode produzir habilitação. A exclusão por eliminação, acima,
    # não tem gate. **A anterior é a que alcança a inscrição** (163, FR-6972): cada caso diz para
    # quais Modalidades a sua Etapa é a última anterior que as alcança. Sem Etapa restrita há um
    # caso só, com todas, e é a leitura de antes — uma consulta, a mesma.
    # **As verificações da reserva entram na mesma conta, sem gate** (225, FR-12767).
    exigencias = [caso for caso in casos if caso[0] is not None]
    exigencias += [(identidade, alcanca, frozenset()) for identidade, alcanca in verificacoes]
    seguem = {}
    for exigir, incluir, excluir in exigencias:
        if exigir not in seguem:
            seguem[exigir] = seguem_de(edital=edital, etapa_id=exigir)
        habilitadas = seguem[exigir]
        aguardando |= {
            identidade
            for identidade in submetidas - eliminadas - habilitadas
            if _satisfaz(modalidades.get(identidade), incluir, excluir)
        }
    # **A terceira regra, da 014, entra aqui pelo mesmo lugar das duas primeiras.** Quem ficou fora
    # da faixa sai de `participantes` — ele não é distribuível, não é avaliável e não conta como
    # pendente —, e quem precisa **nomeá-lo** o pede por `fora_do_corte`, que é o que a tela da
    # Etapa faz. A assinatura não muda, e os quatro consumidores desta função continuam corretos
    # sem tocar em nenhum deles (FR-208, FR-210).
    #
    # **A quarta, da 163, sai das três de cima**: quem a Etapa não alcança não está eliminado nem
    # aguardando nem fora da faixa *nela* — está fora dela. Contá-lo também numa das três faria a
    # partição somar mais que o total.
    eliminadas -= fora_do_alcance
    aguardando -= fora_do_alcance
    fora -= fora_do_alcance
    participantes = submetidas - eliminadas - aguardando - fora - fora_do_alcance
    return (
        participantes,
        eliminadas,
        aguardando,
        fora,
        ha_corte,
        fora_do_alcance,
        esperam_o_corte & aguardando,
    )


CORTE_OBSOLETO = "corte-obsoleto"


def impedimento_do_corte(edital, etapa_id, *, at=None):
    """`(codigo, frase)` enquanto a faixa que governa esta Etapa estiver obsoleta (014, FR-228).

    **É impedimento da Etapa inteira**, na forma que a `013` já usa para "regra insuficiente": a
    presidência o vê na prontidão antes de tentar consolidar, e nenhum estado novo de inscrição
    nasce — a partição continua fechando.

    **O caso que obriga a bloquear é o reingresso.** Deferido o recurso que devolve alguém ao
    universo da ordem, continuar trabalhando sob a faixa antiga é exatamente excluir quem teve o
    direito reconhecido — e o sistema já sabe disso, porque foi ele que marcou a causa. Seguir sem
    bloquear deixaria a operação construir, sobre uma faixa que o próprio sistema sabe estar para
    trás, trabalho que a sucessão invalida.

    **A leitura continua, e o registrado é preservado**: o que fica bloqueado é trabalho **novo**.
    """
    from processo_seletivo.classificacao.application.corte import estado_do_corte

    for corte in faixas_que_governam(edital, etapa_id).filter(raiz__isnull=True):
        estado = estado_do_corte(
            edital=edital,
            perfil_id=corte.perfil_id,
            marco_id=corte.marco_id,
            lista_id=corte.lista_id,
            at=at,
        )
        if estado["obsoleto"]:
            # Sem o ponto final de cada causa: quem monta a frase acrescenta o dela, e as duas
            # pontuações juntas saíam como ".." na tela da Mesa.
            causas = "; ".join(item["descricao"].rstrip(".") for item in estado["causas"])
            return (
                CORTE_OBSOLETO,
                "a faixa que governa esta Etapa está para trás, e o caminho é emitir a geração "
                f"sucessora — {causas}",
            )
    return None


def participacao(*, edital, etapa_id, vigentes=None, conteudo=None):
    """`(participantes, eliminadas, aguardando)` — o contrato que os quatro consumidores conhecem.

    A `014` acrescentou duas informações à mesma leitura — quem ficou fora da faixa, e se há corte
    governando —, e elas saem por `participacao_detalhada`. Mudar a aridade desta função obrigaria
    quatro chamadores a mudar para receber o que três deles não usam.
    """
    participantes, eliminadas, aguardando, _fora, _ha_corte, _alcance = participacao_detalhada(
        edital=edital, etapa_id=etapa_id, vigentes=vigentes, conteudo=conteudo
    )
    return participantes, eliminadas, aguardando


def fora_do_corte(edital, etapa_id, candidatas):
    """Quem a faixa vigente deixou de fora, entre as inscrições dadas (014, FR-210).

    Conjunto **vazio** quando nenhuma regra publicada governa esta Etapa: sem corte não há ninguém
    fora dele, e é isso que preserva o comportamento de todo Edital anterior à feature.
    """
    conteudo = conteudo_vigente(edital)
    faixas = faixas_que_governam(edital, etapa_id, conteudo=conteudo)
    vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    return set(
        Inscricao.objects.filter(pk__in=candidatas)
        .exclude(
            _dentro_da_faixa(
                faixas,
                OuterRef("pk"),
                OuterRef("profile_id"),
                OuterRef("modality_id"),
                # A mesma condição da participação (164, FR-7013): sem ela, a recusa diria que a
                # retirada não está fora do corte, e a participação a excluiria sem motivo.
                _que_retiram(vigentes, etapa_id),
                perfis_que_cortam(edital, etapa_id, conteudo),
            )
        )
        .values_list("pk", flat=True)
    )


NAO_PARTICIPA = (
    "Uma ou mais inscrições selecionadas não participam desta Etapa: elas foram eliminadas numa "
    "Etapa anterior ou ainda aguardam o resultado da anterior."
)
FORA_DA_FAIXA = (
    "Uma ou mais inscrições selecionadas estão fora do corte: a faixa publicada para esta Etapa "
    "não as alcançou. Elas continuam registradas no corte emitido, com posição e causa."
)
AGUARDANDO_O_CORTE = "aguardando o corte da lista dela"
# Ninguém as deixou de fora: a classificação do Perfil delas ainda não disse até onde se chama.
ESPERA_O_CORTE = (
    "Uma ou mais inscrições selecionadas esperam o corte da lista delas: esta Etapa só recebe quem "
    "a classificação do Perfil alcançar. Defina antes até onde se chama."
)
E_TAMBEM_FORA = " Outras estão fora do corte: a faixa publicada para esta Etapa não as alcançou."
# A recusa da 163 (FR-6973). Vem primeiro: para quem a Etapa não alcança, as outras causas nem se
# perguntam, e dizer "eliminada ou aguardando" a ela seria a mentira que a 014 corrigiu no corte.
FORA_DO_ALCANCE_RECUSA = (
    "Uma ou mais inscrições selecionadas estão fora do alcance desta Etapa: a Modalidade em que se "
    "inscreveram não está entre as que a Etapa alcança."
)


def a_espera_do_corte(edital, etapa_id, conteudo, candidatas):
    """Quem é de Perfil que corta para esta Etapa, e nenhuma faixa vigente alcança o recorte."""
    cortam = perfis_que_cortam(edital, etapa_id, conteudo)
    if not cortam:
        return set()
    faixas = faixas_que_governam(edital, etapa_id, conteudo=conteudo)
    return set(
        Inscricao.objects.filter(pk__in=candidatas, profile_id__in=cortam)
        .exclude(Exists(_do_recorte(faixas, OuterRef("profile_id"), OuterRef("modality_id"))))
        .values_list("pk", flat=True)
    )


def motivo_de_nao_participar(edital, etapa_id, candidatas):
    """A recusa diz **qual** das causas incide, e não uma lista de todas (014, FR-210, UX-025).

    A frase era uma só, escrita antes desta feature, e afirmava eliminação ou espera. Com o corte
    ela passou a mentir: tentar distribuir quem a faixa não alcançou devolvia "foi eliminada numa
    Etapa anterior ou aguarda o resultado da anterior" para alguém que não foi eliminado, não
    aguarda nada e tem posição na ordem (E2E14-008). A diferença é do candidato, e a mensagem é
    onde ela aparece para quem conduz o certame.
    """
    proprio = _alcance_proprio(edital, etapa_id)
    if proprio is not None:
        alheias = set(
            Inscricao.objects.filter(pk__in=set(candidatas))
            .exclude(modality_id__in=list(proprio))
            .values_list("pk", flat=True)
        )
        if alheias:
            return FORA_DO_ALCANCE_RECUSA
    conteudo = conteudo_vigente(edital)
    a_espera = a_espera_do_corte(edital, etapa_id, conteudo, set(candidatas))
    if a_espera:
        return ESPERA_O_CORTE
    cortadas = fora_do_corte(edital, etapa_id, set(candidatas))
    if not cortadas:
        return NAO_PARTICIPA
    if set(candidatas) - cortadas:
        return NAO_PARTICIPA + E_TAMBEM_FORA
    return FORA_DA_FAIXA


def marcos_que_governam(edital, etapa_id, *, conteudo=None, at=None):
    """Os marcos que a **norma vigente** declara governando esta Etapa (014, FR-208, FR-224).

    Lista vazia significa dormência, e ela tem duas causas que precisam ser a mesma coisa aqui:
    Edital que nunca declarou regra de corte, e Edital cuja Retificação a **removeu**. No segundo
    caso a faixa emitida continua no banco, e perguntá-la sem consultar a norma faria um corte
    revogado continuar governando a Etapa para sempre (edge case da §*Edge Cases*).

    **A regra é encontrada pela declaração**, nunca pela ordem das Etapas: num marco de sorteio a
    Etapa enumerada não significa nada, e derivar dali moveria em silêncio quem continua no certame.
    """
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente

    conteudo = conteudo_vigente(edital, at=at) if conteudo is None else conteudo
    alvo = str(etapa_id)
    return [
        str(marco.get("id"))
        for perfil in conteudo.get("profiles") or []
        if isinstance(perfil, dict)
        for marco in perfil.get("classificationMilestones") or []
        if isinstance(marco, dict) and faixa.etapa_governada(marco.get("cutRule")) == alvo
    ]


def faixas_que_governam(edital, etapa_id, *, marcos=None, conteudo=None, at=None):
    """As faixas da geração vigente dos cortes que governam esta Etapa (014, FR-208).

    **Devolve um queryset preguiçoso, e nunca ids materializados.** Ele entra como subconsulta
    dentro da consulta que já ia acontecer, e não custa round-trip nenhum: materializar custaria uma
    leitura por listagem, e os orçamentos de consulta da `011`, da `012` e da `015` não têm folga
    para isso — eles existem justamente para que uma feature seguinte não os corroa em silêncio.

    `marcos` chega pronto de quem já leu o conteúdo publicado, que é o caso das duas portas quentes.

    Vigente é a geração cuja **raiz** ninguém sucedeu, e vigente é toda faixa dela — a raiz e as
    continuações, juntas. Perguntar pela faixa sem sucessor devolveria só a continuação e esconderia
    a raiz, que continua governando quem progrediu primeiro (FR-227).
    """
    if marcos is None:
        marcos = marcos_que_governam(edital, etapa_id, conteudo=conteudo, at=at)
    return Corte.objects.filter(
        edital=edital, etapa_governada_id=etapa_id, marco_id__in=marcos
    ).filter(
        Q(raiz__isnull=True, sucessores__isnull=True)
        | Q(raiz__isnull=False, raiz__sucessores__isnull=True)
    )


def _do_recorte(faixas, perfil, modalidade):
    """As faixas que alcançam **esta** inscrição: as do Perfil dela, na lista dela.

    O recorte da feature é `(Perfil, marco, lista)`, e não só o Perfil. Um marco de cotas tem três
    atos raiz e três cortes, emitidos em instantes diferentes — e enquanto só o da PPI existisse, um
    filtro por Perfil despertaria o gate para o Perfil **inteiro**: as inscrições de PcD, ausentes
    dos itens da PPI, sairiam da Etapa sem que corte nenhum as tivesse cortado.

    **Corte sem lista alcança o Perfil inteiro**, porque é o recorte da ampla concorrência, de que
    todas as inscrições participam — é o que a cláusula 8.7 do 57 e do 28 manda. Corte **com** lista
    alcança quem declarou aquela Modalidade.
    """
    return faixas.filter(perfil_id=perfil).filter(Q(lista_id__isnull=True) | Q(lista_id=modalidade))


def perfis_que_cortam(edital, etapa_id, conteudo):
    """Os Perfis cuja norma vigente manda um corte alimentar esta Etapa (014, FR-214, emendada).

    **Fora quem lê na ordem a nota da própria Etapa** (114, D-007: o 14/2026 desempata por ela):
    com empate na fronteira o corte espera a nota, e a Etapa, se esperasse o corte, nunca a daria.
    """
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le

    def le_a_etapa(marco):
        # No sorteio a Etapa enumerada só dá visibilidade: a ordem não a lê.
        sorteia = marco.get("orderProduction") == "POR_SORTEIO" or marco.get("drawMethod")
        return not sorteia and str(etapa_id) in {str(e) for e in etapas_que_a_ordem_le(marco)}

    marcos = set(marcos_que_governam(edital, etapa_id, conteudo=conteudo))
    return [
        str(perfil.get("id"))
        for perfil in conteudo.get("profiles") or []
        if isinstance(perfil, dict)
        and any(
            isinstance(marco, dict) and str(marco.get("id")) in marcos and not le_a_etapa(marco)
            for marco in perfil.get("classificationMilestones") or []
        )
    ]


def _sem_corte_que_a_segure(faixas, referencia, perfil, modalidade, cortam):
    """Nenhuma faixa alcança o recorte da inscrição, **e a norma do Perfil dela não manda cortar**.

    Até 27/12/2026 bastava a primeira metade, e o polo com regra e sem corte emitido entrava inteiro
    na Etapa: a comissão recebia para analisar quem a classificação ainda não tinha alcançado (014,
    FR-214, emendada). Agora ele espera o corte dele.
    """
    sem_faixa = ~Exists(_do_recorte(faixas, perfil, modalidade))
    if not cortam:
        return sem_faixa
    return sem_faixa & ~Exists(Inscricao.objects.filter(pk=referencia, profile_id__in=cortam))


def _dentro_da_faixa(faixas, referencia, perfil, modalidade, retiram=(), cortam=()):
    """A condição inteira, **incluindo a dormência e o recorte** — sem perguntar antes se há corte.

    **A correlação com o Perfil é o que impede o corte de um alcançar os outros.** A Etapa é do
    Edital e alcança todos os Perfis, mas a inscrição pertence a um só, e o corte também: sem esta
    metade, um Edital de sete polos em que **um** emitiu corte deixaria os outros seis fora da Etapa
    inteira — o `~Exists` global veria faixas existindo e cobraria de todo mundo a presença num item
    que só existe para o polo que cortou.

    `~Exists(...)` não é correlacionado à **linha**, mas é correlacionado ao Perfil dela, e o banco
    o resolve dentro da mesma consulta. A alternativa — um `.exists()` em Python para decidir se
    aplica o filtro — custaria a consulta a mais que os orçamentos não têm. É também o que faz a
    condição ficar dormente onde ela deve ficar: o Perfil sem regra conduz a Etapa exatamente como
    antes desta feature. O Perfil com regra e sem corte emitido, `cortam`, espera o corte (FR-214).
    """
    # **A correlação entra pelos campos do `corte`, e não filtrando o queryset de faixas antes.**
    # Um queryset já correlacionado, usado como `corte__in=...`, vira subconsulta de subconsulta: o
    # `OuterRef` passaria a resolver contra `ItemDoCorte`, e o Django recusa com `FieldError`. Aqui
    # cada `OuterRef` sobe exatamente um nível, que é o que ele sabe fazer.
    if not retiram:
        return _sem_corte_que_a_segure(faixas, referencia, perfil, modalidade, cortam) | Exists(
            ItemDoCorte.objects.filter(
                Q(corte__lista_id__isnull=True) | Q(corte__lista_id=modalidade),
                inscricao_id=referencia,
                corte__in=faixas,
                corte__perfil_id=perfil,
                consequencia=ItemDoCorte.Consequencia.PROGREDIU,
            )
        )
    # **A retirada da reserva conta só pela faixa da ampla** (164, FR-7013). Quem uma Etapa
    # anterior tirou da lista reservada não concorre mais por ela, e estar na faixa dela não o faz
    # participar da Etapa governada; a faixa da ampla, sim. As três metades ficam na mesma
    # subconsulta correlacionada: nenhuma consulta a mais, e só onde alguma anterior retira — sem
    # isso a condição é a de antes, palavra por palavra.
    progrediu = ItemDoCorte.objects.filter(
        inscricao_id=referencia,
        corte__in=faixas,
        corte__perfil_id=perfil,
        consequencia=ItemDoCorte.Consequencia.PROGREDIU,
    )
    retirada = ResultadoEtapa.vigentes.filter(
        inscricao_id=referencia,
        etapa_id__in=list(retiram),
        consequencia=ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
    )
    return (
        _sem_corte_que_a_segure(faixas, referencia, perfil, modalidade, cortam)
        | Exists(progrediu.filter(corte__lista_id__isnull=True))
        | (Exists(progrediu.filter(corte__lista_id=modalidade)) & ~Exists(retirada))
    )


def _que_retiram(vigentes, etapa_id):
    """As Etapas anteriores que podem retirar da reserva — as que declaram o efeito (164).

    Vazio em todo Edital sem Etapa restrita e eliminatória que retire, e é isso que deixa a condição
    da faixa idêntica à de antes nele (`_dentro_da_faixa`).
    """
    return [
        identidade
        for identidade, etapa in etapas_anteriores(vigentes, etapa_id)
        if efeito_do_desfecho.pode_retirar(etapa)
    ]


def _anteriores_e_gate(edital, etapa_id, vigentes=None, conteudo=None):
    """`(identidades anteriores, casos da exigência, conteúdo lido, alcance da própria Etapa)`.

    Uma leitura do conteúdo publicado e, sem Etapa restrita, no máximo uma pergunta de existência.
    É todo o custo fixo que a progressão impõe às superfícies da 012 — o resto vira junção dentro da
    consulta que já ia acontecer. Os casos e o alcance são os de `_casos_da_progressao`.
    """
    # **O conteúdo publicado é lido aqui, e devolvido a quem chamou.** A condição do corte precisa
    # dos marcos que governam a Etapa, e eles saem do mesmo documento de onde saem as Etapas
    # anteriores: lê-lo duas vezes é a consulta a mais que os orçamentos da 011, da 012 e da 015
    # não têm — e foi o que reprovou três testes de uma vez quando a leitura era separada. Quem já
    # o leu o passa, e a Etapa restrita não o relê para saber quem alcança (163).
    if vigentes is None and conteudo is None:
        conteudo = conteudo_vigente(edital)
    if vigentes is None:
        vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    anteriores = [identidade for identidade, _ in etapas_anteriores(vigentes, etapa_id)]
    casos, proprio = _casos_da_progressao(edital, etapa_id, vigentes, conteudo)
    verificacoes = _verificacoes_anteriores(edital, etapa_id, vigentes, conteudo)
    return anteriores, casos, conteudo, proprio, _que_retiram(vigentes, etapa_id), verificacoes


def _casos_da_progressao(edital, etapa_id, vigentes=None, conteudo=None):
    """`(casos, alcance)` — a exigência da anterior por Modalidade, e o alcance desta Etapa (163).

    Cada caso é `(Etapa a exigir ou None, Modalidades incluídas ou None, Modalidades excluídas)`:
    para as inscrições cujas Modalidades estão em `incluídas` (todas, se `None`) e fora de
    `excluídas`, a anterior que conta é a desse caso (FR-6972). **A Etapa que não alcança a
    inscrição não existe na progressão dela**: a anterior é a última anterior que a alcança, e a
    exigência é dela. O último caso, com Etapa `None`, é o de quem nenhuma anterior alcança.

    **Sem Etapa restrita, há um caso só** — a imediata, para todas — e nenhuma leitura a mais: o
    conteúdo não é relido, e a pergunta de existência é a de sempre. O alcance só pede o conteúdo
    (as identidades de Modalidade) quando alguma Etapa em jogo é restrita.

    `alcance` é `None` quando a Etapa alcança todas, ou o conjunto de identidades de Modalidade.
    """
    if vigentes is None:
        conteudo = conteudo_vigente(edital) if conteudo is None else conteudo
        vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    pares = etapas_anteriores(vigentes, etapa_id)
    corrente = vigentes.get(_uuid(etapa_id))
    restritas = alcance_da_etapa.restrita(corrente) or any(
        alcance_da_etapa.restrita(etapa) for _, etapa in pares
    )
    if not restritas:
        imediata = pares[0] if pares else None
        exigir = imediata[0] if _exige_habilitacao_da_anterior(edital, imediata) else None
        return [(exigir, None, frozenset())], None
    if conteudo is None:
        conteudo = conteudo_vigente(edital)
    casos = []
    excluir = frozenset()
    for identidade, anterior in pares:
        incluir = alcance_da_etapa.modalidades_alcancadas(conteudo, anterior)
        exige = _exige_habilitacao_da_anterior(edital, (identidade, anterior))
        casos.append((identidade if exige else None, incluir, excluir))
        if incluir is None:
            break
        excluir = excluir | incluir
    else:
        casos.append((None, None, excluir))
    return casos, alcance_da_etapa.modalidades_alcancadas(conteudo, corrente)


def _alcance_proprio(edital, etapa_id):
    """Só o alcance desta Etapa, em identidades de Modalidade — sem os casos da progressão.

    A recusa precisa saber quem a Etapa alcança, e não da exigência da anterior: perguntar pelos
    casos pagaria uma pergunta de existência por Etapa anterior para descartá-las.
    """
    conteudo = conteudo_vigente(edital)
    alvo = _uuid(etapa_id)
    etapa = next(
        (item for item in conteudo.get("stages") or [] if _uuid(item.get("id")) == alvo), None
    )
    return alcance_da_etapa.modalidades_alcancadas(conteudo, etapa)


def _uuid(valor):
    if isinstance(valor, UUID):
        return valor
    try:
        return UUID(str(valor))
    except (TypeError, ValueError, AttributeError):
        return None


def _satisfaz(modalidade, incluir, excluir) -> bool:
    """A Modalidade da inscrição cai neste caso? `None` é a inscrição sem Modalidade (a ampla)."""
    chave = None if modalidade is None else str(modalidade)
    if incluir is not None and chave not in incluir:
        return False
    return chave is None or chave not in excluir


def _condicao_de_modalidade(campo, incluir, excluir):
    """A mesma pergunta de `_satisfaz`, como condição da consulta. `None` quando não restringe."""
    condicao = Q()
    if incluir is not None:
        condicao &= Q(**{f"{campo}__in": list(incluir)})
    if excluir:
        # Explícito com o nulo: a inscrição sem Modalidade nunca está entre as excluídas.
        condicao &= Q(**{f"{campo}__isnull": True}) | ~Q(**{f"{campo}__in": list(excluir)})
    return condicao if condicao else None


def _exige_habilitacao_da_anterior(edital, imediata):
    """O gate da Regra 2 de `D-003`: a Etapa imediatamente anterior exige habilitação?

    **Duas perguntas, e a primeira é a que a decisão de 28/09 acrescentou** (RC-112,
    `doc/decisao-rc112-portao-da-habilitacao.md`). A Ocorrência é Resultado, e é aceita em Etapa
    que não consolida (`ocorrencia.py`, I-1). Com o gate perguntando só pelo primeiro Resultado,
    uma ausência registrada numa Etapa assim acordava a exigência de uma habilitação que ninguém
    mais podia obter, e quem compareceu ficava *"aguardando a Etapa anterior"* para sempre — o
    oposto do que a `D-003` diz que o gate existe para evitar. Diante de Etapa que não pode
    habilitar, a exigência fica dormente, haja ou não Resultado nela; a Regra 1 continua absoluta,
    e quem recebeu a Ocorrência sai das Etapas seguintes como antes.

    **"Pode habilitar" é perguntado à regra, e não reescrito aqui.** `impedimento_da_regra` é o
    impedimento que a consolidação aplica à Etapa inteira, e o mesmo que a `046` consulta para
    publicar (`editais/domain/validation.py`, `_etapa_sem_resultado`). Toda Etapa que ele não
    impede produz `HABILITADA` para alguém: a eliminatória, de quem atinge o critério; a outra, de
    todos. O impedimento do corte obsoleto fica de fora de propósito: é transitório, e o caminho
    dele é emitir a geração sucessora, e não mudar a norma.

    Função pura primeiro, consulta depois: a Etapa que não pode habilitar não paga a pergunta de
    existência, e a que pode paga exatamente o que pagava.
    """
    if imediata is None:
        return False
    identidade, anterior = imediata
    if impedimento_da_regra(anterior) is not None:
        return False
    return ha_resultado_em(edital=edital, etapa_id=identidade)


def _verificacoes_anteriores(edital, etapa_id, vigentes, conteudo):
    """`[(Etapa, Modalidades)]` — as verificações da reserva que vêm antes desta (225, FR-12767).

    Verificação é a Etapa restrita e eliminatória que pode habilitar. Ao contrário da exigência da
    imediatamente anterior, a dela vale desde o começo e em toda Etapa seguinte: com o gate, quem
    fosse analisado antes do primeiro Resultado dela ocuparia a vaga reservada, e seria convocado,
    sem ninguém o ter verificado. A Etapa que não pode habilitar não retém ninguém (RC-112).
    """
    verificacoes = [
        (identidade, anterior)
        for identidade, anterior in etapas_anteriores(vigentes, etapa_id)
        if efeito_do_desfecho.declara_efeito(anterior) and impedimento_da_regra(anterior) is None
    ]
    if verificacoes and conteudo is None:
        conteudo = conteudo_vigente(edital)
    return [
        (identidade, alcance_da_etapa.modalidades_alcancadas(conteudo, anterior))
        for identidade, anterior in verificacoes
    ]


def esperam_a_verificacao(*, edital, etapa_id, conteudo, lida=None):
    """`{inscrição: (Perfil, Modalidade)}` de quem a verificação ainda retém (225, FR-12768).

    Só quem **não tem resultado** numa verificação anterior a esta Etapa e ainda pode concorrer:
    quem espera outra Etapa, foi eliminado em qualquer uma ou ficou fora do corte que alimenta esta
    não conta. **Fora, só com o corte da lista dele emitido**: com o da ampla e sem o da lista, o
    cotista aparece fora de uma faixa que ainda pode alcançá-lo. `lida` é `(aguardando, fora)` da
    participação, para quem já a leu. Sem verificação anterior, vazio e sem consulta.
    """
    vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    verificacoes = _verificacoes_anteriores(edital, etapa_id, vigentes, conteudo)
    if not verificacoes:
        return {}
    if lida is None:
        _, _, aguardando, fora, _, _ = participacao_detalhada(
            edital=edital,
            etapa_id=etapa_id,
            vigentes=vigentes,
            conteudo=conteudo,
            exigir_periodo=False,
        )
    else:
        aguardando, fora = lida
    if not aguardando:
        return {}
    dela = ResultadoEtapa.vigentes.filter(inscricao_id=OuterRef("pk"))
    falta = reduce(
        or_,
        (
            Q(modality_id__in=list(modalidades)) & ~Exists(dela.filter(etapa_id=identidade))
            for identidade, modalidades in verificacoes
        ),
    )
    corte_da_lista = faixas_que_governam(edital, etapa_id, conteudo=conteudo).filter(
        perfil_id=OuterRef("profile_id"), lista_id=OuterRef("modality_id")
    )
    return {
        inscricao: (str(perfil), str(modalidade))
        for inscricao, perfil, modalidade, cortada in Inscricao.objects.filter(falta, edital=edital)
        .filter(~Exists(dela.filter(consequencia=ResultadoEtapa.Consequencia.ELIMINADA)))
        .annotate(
            cortada=ExpressionWrapper(Exists(corte_da_lista), output_field=BooleanField()),
        )
        .values_list("id", "profile_id", "modality_id", "cortada")
        if inscricao in aguardando and not (cortada and inscricao in fora)
    }


def sem_a_verificacao(*, edital, conteudo, lista_id, inscricoes):
    """`{inscrição: nome da Etapa}` de quem ainda não passou pela verificação da reserva (164).

    É a pergunta da chamada, e vale para a verificação **em qualquer lugar** do Edital: a que vem
    antes do corte já reteve a pessoa, e a que vem depois dele, não (FR-7014, emendada). Sem Etapa
    de verificação para esta Modalidade, vazio e sem consulta.
    """
    verificacoes = {
        UUID(str(etapa["id"])): etapa.get("name") or ""
        for etapa in conteudo.get("stages") or []
        if efeito_do_desfecho.declara_efeito(etapa)
        and impedimento_da_regra(etapa) is None
        and str(lista_id) in alcance_da_etapa.modalidades_alcancadas(conteudo, etapa)
    }
    if not verificacoes or not inscricoes:
        return {}
    feitas = set(
        ResultadoEtapa.vigentes.filter(
            edital=edital, etapa_id__in=list(verificacoes), inscricao_id__in=list(inscricoes)
        ).values_list("inscricao_id", "etapa_id")
    )
    return {
        inscricao: nome
        for inscricao in inscricoes
        for etapa, nome in verificacoes.items()
        if (inscricao, etapa) not in feitas
    }


def etapas_que_formam_a_ordem(marco):
    """As Etapas de que depende **estar** na ordem do marco: quem uma delas não recebe não entra.

    No sorteio, é só a de habilitação: a enumerada não entra em conta nenhuma, e está ali para o
    marco poder publicar (`faixa.etapa_governada`).
    """
    from processo_seletivo.editais.domain.marcos import ordena_por_sorteio

    metodo = marco.get("drawMethod") or {}
    if ordena_por_sorteio(marco.get("orderProduction") or "", metodo_declarado=bool(metodo)):
        return [str(metodo["qualifyingStageId"])] if metodo.get("qualifyingStageId") else []
    return [str(etapa) for etapa in marco.get("stages") or []]


def esperam_fora_da_ordem(*, edital, conteudo, perfil_id, marco):
    """`{inscrição: Modalidade}` de quem concorre no Perfil e a verificação deixa fora da ordem."""
    return {
        inscricao: modalidade
        for etapa in etapas_que_formam_a_ordem(marco)
        for inscricao, (perfil, modalidade) in esperam_a_verificacao(
            edital=edital, etapa_id=etapa, conteudo=conteudo
        ).items()
        if perfil == str(perfil_id)
    }


def esperam_na_lista(*, edital, conteudo, perfil_id, marco_id, lista_id, faixa):
    """As inscrições da lista reservada deste marco que a verificação ainda retém (225, FR-12768).

    **São duas leituras do marco, e a espera tira a pessoa de lugares diferentes.** Na Etapa que o
    corte alimenta, quem espera está em `faixa`. Na que forma a ordem, quem espera nem está nela, e
    por isso se pergunta por toda a lista. A Etapa vem da **regra** do marco, e não do corte
    emitido: sem corte, a conta das vagas cederia do mesmo jeito.
    """
    from processo_seletivo.classificacao.domain.faixa import etapa_governada
    from processo_seletivo.classificacao.domain.universo import por_identidade

    perfil = por_identidade(conteudo.get("profiles"), perfil_id) or {}
    marco = por_identidade(perfil.get("classificationMilestones"), marco_id) or {}
    fora_da_ordem = esperam_fora_da_ordem(
        edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco
    )
    retidas = {i for i, modalidade in fora_da_ordem.items() if modalidade == str(lista_id)}
    alimentada = etapa_governada(marco.get("cutRule"))
    if alimentada:
        espera = esperam_a_verificacao(edital=edital, etapa_id=alimentada, conteudo=conteudo)
        retidas |= set(faixa).intersection(espera)
    return retidas


def restringir_a_participantes(
    consulta, *, edital, etapa_id, vigentes=None, prefixo="inscricao", conteudo=None
):
    """Aplica as duas regras de D-003 a um queryset que já fala de inscrições.

    **Restringir a consulta, e não materializar o conjunto.** Devolver ids e passá-los em `__in`
    custaria duas leituras completas de população por listagem, e as superfícies da 012 têm
    orçamento de consulta declarado em teste — a 011 e a 012 os escreveram justamente para que uma
    feature seguinte não os corroesse em silêncio. Dobradas em junção, as duas regras não custam
    round-trip nenhum: o que sobra é a leitura do conteúdo publicado e a pergunta do gate.

    `prefixo` diz como o queryset alcança a inscrição — `"inscricao"` a partir de `Atribuicao`,
    `""` quando a própria linha é a inscrição.

    **Subconsulta correlacionada, e não `exclude()` com dois campos.** A primeira redação usava
    `exclude(rel__etapa_id__in=..., rel__consequencia=ELIMINADA)`, e Django **não** garante que as
    duas condições recaiam sobre a mesma linha relacionada: ele gera dois `EXISTS` independentes.
    O efeito é uma exclusão indevida — quem foi eliminado numa Etapa *posterior* e habilitado numa
    anterior satisfaz as duas metades separadamente, e sairia do conjunto de uma Etapa em que
    deveria estar. `Exists` amarra Etapa e consequência na mesma linha, que é o que a regra diz.
    """
    anteriores, casos, lido, proprio, retiram, verificacoes = _anteriores_e_gate(
        edital, etapa_id, vigentes, conteudo
    )
    conteudo = conteudo or lido
    referencia = OuterRef(f"{prefixo}_id") if prefixo else OuterRef("pk")
    campo = f"{prefixo}__modality_id" if prefixo else "modality_id"
    # **Regra 4, da 163: o alcance** (FR-6971). Antes das outras porque é a mais barata e porque,
    # para quem a Etapa não alcança, nenhuma das outras se pergunta.
    if proprio is not None:
        consulta = consulta.filter(**{f"{campo}__in": list(proprio)})
    # **`vigentes` nos quatro `Exists`, e é aqui que o deferimento produz efeito** (018, T-004).
    # Uma eliminação **superada** por recurso deferido continuaria excluindo a pessoa de toda
    # Etapa seguinte — da distribuição, da Mesa, da prontidão e da próxima pendente. O
    # deferimento seria simbólico exatamente onde ele mais importa. O filtro se dobra nas
    # subconsultas correlacionadas que já existiam: nenhum round-trip a mais, e os orçamentos de
    # consulta da 011, da 012 e da 015 continuam valendo.
    if anteriores:
        # Regra 1, sem gate: eliminada em qualquer Etapa anterior está fora, sempre.
        consulta = consulta.filter(
            ~Exists(
                ResultadoEtapa.vigentes.filter(
                    inscricao_id=referencia,
                    etapa_id__in=anteriores,
                    consequencia=ResultadoEtapa.Consequencia.ELIMINADA,
                )
            )
        )
    # Regra 2, com gate: só depois que a anterior produziu Resultado — a anterior **que alcança a
    # inscrição** (163, FR-6972). Um caso por grupo de Modalidades; sem Etapa restrita há um só, e a
    # condição é a de antes.
    partes = []
    for exigir, incluir, excluir in casos:
        parte = _condicao_de_modalidade(campo, incluir, excluir)
        if exigir is not None:
            habilitada = Exists(
                ResultadoEtapa.vigentes.filter(
                    inscricao_id=referencia,
                    etapa_id=exigir,
                    consequencia__in=SEGUEM,
                )
            )
            parte = habilitada if parte is None else parte & habilitada
        if parte is None:
            # Um caso sem condição nenhuma admite todas: a disjunção inteira não restringe.
            partes = []
            break
        partes.append(parte)
    if partes:
        consulta = consulta.filter(reduce(or_, partes))
    # **As verificações da reserva, sem gate e em toda Etapa seguinte** (225, FR-12767).
    for identidade, modalidades in verificacoes:
        consulta = consulta.filter(
            _condicao_de_modalidade(campo, None, modalidades)
            | Exists(
                ResultadoEtapa.vigentes.filter(
                    inscricao_id=referencia, etapa_id=identidade, consequencia__in=SEGUEM
                )
            )
        )
    # **Regra 3, da 014: o corte se soma, e não revoga** (FR-209). Eliminada em Etapa anterior
    # continua fora ainda que dentro da faixa, e por isso esta condição vem **depois** das duas —
    # ela restringe o que sobrou, e não o substitui. Dormente onde nenhuma regra publicada governa
    # esta Etapa, que é o que preserva o comportamento de todo Edital anterior à feature (FR-214).
    perfil = OuterRef(f"{prefixo}__profile_id") if prefixo else OuterRef("profile_id")
    modalidade = OuterRef(f"{prefixo}__modality_id") if prefixo else OuterRef("modality_id")
    # Uma leitura do conteúdo serve à faixa e aos Perfis que cortam.
    conteudo = conteudo_vigente(edital) if conteudo is None else conteudo
    consulta = consulta.filter(
        _dentro_da_faixa(
            faixas_que_governam(edital, etapa_id, conteudo=conteudo),
            referencia,
            perfil,
            modalidade,
            retiram,
            perfis_que_cortam(edital, etapa_id, conteudo),
        )
    )
    return consulta


_SEM_MODALIDADE = object()


def participa_da_etapa(
    *, edital, etapa_id, inscricao_id, vigentes=None, conteudo=None, modalidade=_SEM_MODALIDADE
):
    """A mesma pergunta, para **uma** inscrição — na rota individual, onde ela cabe.

    Duas perguntas de existência no pior caso, e nenhuma listagem passa por aqui: o docstring de
    `autorizacao.py` registra que listagem usa a forma em conjunto, e é ela que está acima.

    **`conteudo` e `modalidade`, quando quem chama já os tem** (171, T-001): o acompanhamento do
    portal já leu a versão vigente e já tem a inscrição, e sem eles a pergunta relia as duas — a
    versão duas vezes, para o alcance e para a faixa.
    """
    anteriores, casos, conteudo, proprio, retiram, verificacoes = _anteriores_e_gate(
        edital, etapa_id, vigentes, conteudo=conteudo
    )
    if modalidade is _SEM_MODALIDADE:
        modalidade = None
        if proprio is not None or len(casos) > 1 or verificacoes:
            modalidade = (
                Inscricao.objects.filter(pk=inscricao_id)
                .values_list("modality_id", flat=True)
                .first()
            )
    if proprio is not None and not _satisfaz(modalidade, proprio, frozenset()):
        return False
    if (
        anteriores
        and ResultadoEtapa.vigentes.filter(
            inscricao_id=inscricao_id,
            etapa_id__in=anteriores,
            consequencia=ResultadoEtapa.Consequencia.ELIMINADA,
        ).exists()
    ):
        return False
    conteudo = conteudo_vigente(edital) if conteudo is None else conteudo
    if (
        not Inscricao.objects.filter(pk=inscricao_id)
        .filter(
            _dentro_da_faixa(
                faixas_que_governam(edital, etapa_id, conteudo=conteudo),
                OuterRef("pk"),
                OuterRef("profile_id"),
                OuterRef("modality_id"),
                retiram,
                perfis_que_cortam(edital, etapa_id, conteudo),
            )
        )
        .exists()
    ):
        return False
    exigir = next(
        (caso for caso, incluir, excluir in casos if _satisfaz(modalidade, incluir, excluir)),
        None,
    )
    exigidas = {
        identidade
        for identidade, modalidades in verificacoes
        if _satisfaz(modalidade, modalidades, frozenset())
    }
    if exigir is not None:
        exigidas.add(exigir)
    if not exigidas:
        return True
    # Uma pergunta para todas: o vigente é um por Etapa.
    seguiu = ResultadoEtapa.vigentes.filter(
        inscricao_id=inscricao_id, etapa_id__in=exigidas, consequencia__in=SEGUEM
    )
    return seguiu.values("etapa_id").distinct().count() == len(exigidas)


def panorama_da_etapa(*, edital, etapa, etapas_vigentes=None, conteudo=None, exigir_periodo=True):
    """Participação e prontidão da Etapa inteira, em consultas de número constante.

    Devolve `estados` como `{inscricao_id: (estado, motivo)}` cobrindo **toda** inscrição
    submetida, mais o bloqueio da Etapa quando ele existe. É a única fonte dos números: o resumo
    conta a partir daqui, e a listagem filtra a partir daqui, de modo que os dois não podem
    divergir.
    """
    # **O conteúdo publicado, e não só as Etapas.** A condição do corte precisa dos marcos que
    # governam esta Etapa, e `effective_version` custa duas consultas: lê-lo aqui de novo, quando
    # quem chamou já o tinha, é o que reprovou três orçamentos. Quem ainda passa só as Etapas
    # continua funcionando — e pagando a leitura.
    (
        participantes,
        eliminadas,
        aguardando,
        fora,
        ha_corte,
        fora_do_alcance,
        esperam_o_corte,
    ) = _participacao(
        edital=edital,
        etapa_id=etapa["id"],
        vigentes=etapas_vigentes,
        conteudo=conteudo,
        exigir_periodo=exigir_periodo,
    )
    resultados = inscricoes_com_resultado(edital=edital, etapa_id=etapa["id"])
    bloqueio = impedimento_da_regra(etapa)
    # A conferência da obsolescência só é feita onde há corte — e `ha_corte` veio da mesma consulta
    # que já buscou as submetidas, de modo que a Etapa sem corte não paga nada por esta linha.
    if bloqueio is None and ha_corte is not False:
        bloqueio = impedimento_do_corte(edital, etapa["id"])
    # Duas consultas para a Etapa inteira, e nenhuma por inscrição — o mesmo orçamento que o resto
    # deste módulo respeita.
    reavaliacoes = reavaliacoes_pendentes(edital, etapa_id=etapa["id"])

    elegiveis = {}
    if bloqueio is None:
        # `values_list` sobre o contrato herdado: o conjunto é o mesmo, e o que muda é o que vem
        # dentro dele. Os conteúdos das versões são resolvidos **uma vez por versão distinta** —
        # duas ou três por Edital —, e não uma por avaliação.
        linhas = list(
            avaliacoes_elegiveis(edital=edital, etapa_id=etapa["id"]).values_list(
                "inscricao_id",
                "id",
                "forma",
                "pontuacao",
                "sentido",
                "versao_id",
                "concluida_em",
            )
        )
        conteudos = conteudos_das_versoes({linha[-2] for linha in linhas})
        for inscricao_id, avaliacao_id, forma, nota, sentido, versao_id, quando in linhas:
            elegiveis.setdefault(inscricao_id, []).append(
                Conclusao(
                    avaliacao_id,
                    forma,
                    nota,
                    sentido,
                    versao_id,
                    conteudos.get(versao_id),
                    quando,
                )
            )

    estados = {}
    for identidade in eliminadas:
        estados[identidade] = (ELIMINADA_ANTES, "eliminada em Etapa anterior")
    for identidade in aguardando:
        estados[identidade] = (AGUARDANDO_ANTERIOR, "aguardando o resultado da Etapa anterior")
    for identidade in esperam_o_corte:
        estados[identidade] = (AGUARDANDO_ANTERIOR, AGUARDANDO_O_CORTE)
    # **Quem ficou fora da faixa é nomeado, e não some da partição** (FR-210, UX-026). Sem esta
    # linha ele não ocuparia estado nenhum, e a soma dos estados deixaria de fechar com o total —
    # que é exatamente o defeito que este módulo existe para não ter.
    for identidade in fora - eliminadas - aguardando:
        estados[identidade] = (FORA_DO_CORTE, "fora da faixa que progride para esta Etapa")
    # **E quem a Etapa não alcança também** (163, FR-6976), pela mesma razão.
    for identidade in fora_do_alcance:
        estados[identidade] = (FORA_DO_ALCANCE, FORA_DO_ALCANCE_MOTIVO)
    for identidade in participantes:
        estados[identidade] = _estado_do_participante(
            identidade, etapa, resultados, elegiveis, bloqueio, reavaliacoes
        )
    panorama = {
        "participantes": participantes,
        "fora_do_alcance": fora_do_alcance,
        # As decisões pendentes viajam **dentro** do panorama pela mesma razão que as contagens: a
        # consolidação precisa saber qual decisão está cumprindo, e recalculá-la lá seria a segunda
        # leitura do mesmo fato — com risco de as duas discordarem.
        "reavaliacoes": reavaliacoes,
        "eliminadas": eliminadas,
        "aguardando": aguardando,
        "fora": fora,
        "resultados": resultados,
        "elegiveis": elegiveis,
        "bloqueio_da_etapa": bloqueio,
        "estados": estados,
    }
    # As contagens viajam **dentro** do panorama porque o resumo as lê daqui: um segundo cálculo,
    # em outro lugar, é exatamente o painel paralelo que D-004 recusa.
    panorama["contagens"] = contagens(panorama)
    return panorama


def identificador_da_etapa(etapa):
    """A identidade da Etapa como as chaves do domínio a guardam — `UUID`, e não texto."""
    from processo_seletivo.comissoes.application.comissao import identificador

    return identificador(etapa["id"])


def _estado_do_participante(identidade, etapa, resultados, elegiveis, bloqueio, reavaliacoes):
    if (identidade, identificador_da_etapa(etapa)) in reavaliacoes:
        # **Antes de "já consolidada"**, e é toda a questão: ela tem Resultado, e por isso caía no
        # ramo de baixo e sumia da lista de trabalho. A decisão determinou reavaliar, e enquanto
        # ninguém o fizer a Etapa tem uma pendência nomeada (FR-067).
        return (REAVALIACAO, REAVALIACAO_PENDENTE)
    if identidade in resultados:
        # Já consolidada vem antes de tudo: reconsolidar não é o caminho normal esbarrando numa
        # regra, e apresentá-la como "pronta" convidaria a um ato que será recusado.
        return (CONSOLIDADA, "esta inscrição já possui Resultado nesta Etapa")
    if bloqueio is not None:
        return (NAO_CONSOLIDAVEL, bloqueio[1])
    conclusoes = elegiveis.get(identidade, [])
    if deliberacao.colegiada(etapa):
        return _estado_colegiado(etapa, conclusoes)
    if not conclusoes:
        return (NAO_CONSOLIDAVEL, SEM_CONCLUSAO)
    if len(conclusoes) > 1:
        # Só alcançável quando a quantidade prevista mudou depois das conclusões. Escolher uma
        # seria o sistema decidindo qual nota vale.
        return (NAO_CONSOLIDAVEL, CONCLUSOES_DEMAIS.format(quantas=len(conclusoes)))
    divergencia = incompatibilidade(
        conteudo=conclusoes[0].conteudo, etapa_id=etapa["id"], etapa_vigente=etapa
    )
    if divergencia is not None:
        return (NAO_CONSOLIDAVEL, divergencia[1])
    return (PRONTA, "pronta para consolidar")


def _estado_colegiado(etapa, conclusoes):
    """Na Etapa colegiada: pronta com exatamente N pareceres compatíveis (165, FR-7062, FR-7063).

    Nenhuma antecipação: com dois de três "Indeferido" sob "confirma só por unanimidade", o terceiro
    não muda o desfecho, e mesmo assim a inscrição espera. O Edital publicou N pareceres, e não
    "até decidir" — e a tela que dissesse "já decidido" contaria a quem ainda vai avaliar que alguém
    indeferiu (D-005).
    """
    previstos = avaliacoes_previstas(etapa)
    if len(conclusoes) < previstos:
        return (
            NAO_CONSOLIDAVEL,
            FaltamPareceres(
                FALTAM_PARECERES.format(
                    verbo="falta" if previstos - len(conclusoes) == 1 else "faltam",
                    faltam=previstos - len(conclusoes),
                    previstos=previstos,
                )
            ),
        )
    if len(conclusoes) > previstos:
        return (
            NAO_CONSOLIDAVEL,
            PARECERES_DEMAIS.format(quantos=len(conclusoes), previstos=previstos),
        )
    for conclusao in conclusoes:
        divergencia = incompatibilidade(
            conteudo=conclusao.conteudo, etapa_id=etapa["id"], etapa_vigente=etapa
        )
        if divergencia is not None:
            return (NAO_CONSOLIDAVEL, divergencia[1])
    return (PRONTA, "pronta para consolidar")


def aguardando_pareceres(panorama) -> int:
    """Quantas inscrições da Etapa colegiada esperam pareceres (165, FR-7079)."""
    return sum(
        1
        for estado, motivo in panorama["estados"].values()
        if estado == NAO_CONSOLIDAVEL and isinstance(motivo, FaltamPareceres)
    )


def contagens(panorama):
    """Os totais da Etapa, derivados do mesmo dicionário que a listagem filtra.

    A partição é verificável por construção: `participantes + eliminadas + aguardando` é o total, e
    os quatro estados dos participantes somam `participantes`.
    """
    por_estado = {
        estado: 0
        for estado in (
            CONSOLIDADA,
            PRONTA,
            NAO_CONSOLIDAVEL,
            REAVALIACAO,
            FORA_DO_CORTE,
            FORA_DO_ALCANCE,
        )
    }
    for estado, _ in panorama["estados"].values():
        if estado in por_estado:
            por_estado[estado] += 1
    return {
        "participantes": len(panorama["participantes"]),
        "eliminadas_antes": len(panorama["eliminadas"]),
        "aguardando_anterior": len(panorama["aguardando"]),
        "consolidadas": por_estado[CONSOLIDADA],
        "prontas": por_estado[PRONTA],
        "nao_consolidaveis": por_estado[NAO_CONSOLIDAVEL],
        # **Contida em `nao_consolidaveis`**, e não somada à partição (165, FR-7079): a inscrição
        # que espera pareceres continua não consolidável, e a tela diz quantas delas só esperam.
        "aguardando_pareceres": aguardando_pareceres(panorama),
        "reavaliacoes": por_estado[REAVALIACAO],
        # **Sem esta contagem a partição deixava de fechar** (014, FR-210, UX-026). O estado já
        # existia no panorama, mas nenhuma tela o contava: a Mesa da Etapa governada mostrava
        # catorze submetidas e onze participantes, e os três que a faixa não alcançou não
        # apareciam em número nenhum — sumiam, que é exatamente o que a UX-026 proíbe. Quem
        # conduz a Etapa precisa somar a tela e fechar com o total (E2E14-007).
        "fora_do_corte": por_estado[FORA_DO_CORTE],
        # A 163 (UX-732): quem a Etapa não alcança. `alcancadas` é o total menos eles — o número que
        # a tela diz ao lado do total, para o recorte não parecer perda de inscrição.
        "fora_do_alcance": por_estado[FORA_DO_ALCANCE],
        "alcancadas": len(panorama["estados"]) - por_estado[FORA_DO_ALCANCE],
        "total": len(panorama["estados"]),
    }

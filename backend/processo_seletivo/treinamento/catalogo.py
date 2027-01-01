"""O catálogo de cenários de treinamento (134, FR-4650 a FR-4655).

Cada cenário é **uma ficha e uma receita**: a ficha diz à pessoa o que ela vai encontrar e o que
fazer (os campos da seção 7 do pedido), e a receita monta o estado inicial pelos passos de
`construcao.py`. As receitas se apoiam umas nas outras — a convocação parte da classificação, que
parte das inscrições encerradas — porque é assim que o certame chega lá: nenhum estado avançado é
gravado sem o histórico que o produz (FR-4641).

**A versão da definição** sobe quando a receita muda o estado que produz. A rodada gravada guarda a
versão com que nasceu, e a verificação acusa quando ela é anterior à do código: o cenário continua
válido, mas não é mais o que o roteiro descreve, e restaurá-lo traz a versão nova.
"""

import hashlib
from dataclasses import dataclass, field
from datetime import timedelta

from django.utils import timezone

from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    ATENDE_PESSOALMENTE,
    NADA_A_FAZER,
)
from processo_seletivo.treinamento import construcao as c
from processo_seletivo.treinamento.construcao import (
    AVALIACAO_1,
    AVALIACAO_2,
    ELABORACAO,
    ETAPA_DOCUMENTAL,
    ETAPA_PROVA,
    ETAPA_TITULOS,
    FORMALIZACAO,
    GESTAO,
    HOMOLOGACAO,
    JULGAMENTO,
    PRESIDENCIA,
    PUBLICACAO,
    notas_de,
)


@dataclass(frozen=True)
class Cenario:
    codigo: str
    nome: str
    objetivo: str
    tipo_de_selecao: str
    metodo: str
    estado_inicial: str
    precondicoes: tuple
    papeis: tuple
    proxima_acao: str
    resultado_esperado: str
    dependencias: tuple
    montar: object
    versao: str = "1"
    # Quantos dias depois de gerado o cenário continua no estado da ficha, quando há prazo que
    # corre: o período de inscrições aberto, a janela recursal. `None` é sem prazo.
    validade_dias: int | None = None
    exige_fonte_de_demonstracao: bool = False
    # O C19 só monta com a chave do vídeo (171, FR-7337), que produção recusa.
    exige_verificacao_por_video: bool = False
    # O C16, o C17 e o C26 provisionam a pessoa do setor e o vínculo dela (FR-6720 a FR-6729); só
    # eles.
    provisiona_formalizacao: bool = False
    restauracao: str = (
        "restaurar_cenario_de_treinamento cria uma rodada nova, no estado inicial e com datas "
        "contadas do dia da restauração; a rodada anterior é cancelada pelo comando de "
        "cancelamento, e nada é excluído."
    )
    limitacoes: tuple = field(default=())


# ---------------------------------------------------------------------------------------------
# As receitas
# ---------------------------------------------------------------------------------------------

# Notas de dez candidatos na prova (peso 2, mínima 6,0) e nos títulos (peso 1). Os pares foram
# escolhidos para que o exercício tenha o que conferir: 1 e 2 empatam no total e o desempate pela
# prova os separa; 3 e 4 são idênticos e permanecem empatados; 8 é eliminado na prova; 9 e 10
# concorrem na modalidade reservada.
NOTAS_DA_CLASSIFICACAO = (
    ("9.0", "8.0"),
    ("8.5", "9.0"),
    ("8.0", "7.0"),
    ("8.0", "7.0"),
    ("7.5", "6.0"),
    ("7.0", "5.0"),
    ("6.5", "4.0"),
    ("5.0", None),
    ("7.0", "8.0"),
    ("6.0", "6.0"),
)
RESERVADAS_DA_CLASSIFICACAO = (9, 10)

# Seis candidatos, todos da ampla, para a cadeia que chega à convocação — o recorte que o
# `seed_demo` percorre até convocar, e que a suíte prova a cada commit.
NOTAS_DA_CONVOCACAO = (
    ("9.0", "9.0"),
    ("8.5", "8.0"),
    ("8.0", "8.0"),
    ("7.5", "7.0"),
    ("7.0", "6.0"),
    ("6.5", "5.0"),
)


def _edital_de_notas(
    m,
    *,
    inscritos,
    reservada=(),
    encerrar=True,
    janela="declarada",
    documentos=None,
    perfis=None,
    eventos=(),
    **do_rascunho,
):
    m.criar()
    m.elaborar(
        perfis=perfis or c.perfil_de_notas(janela=janela),
        eventos_a_mais=eventos,
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_notas() if documentos is None else documentos,
        **do_rascunho,
    )
    m.publicar()
    inscricoes = m.inscrever(inscritos, reservada=reservada) if inscritos else []
    if encerrar:
        m.encerrar_inscricoes(timezone.now())
    return inscricoes


def _avaliar_as_pontuadas(m, inscricoes, notas):
    """As duas Etapas pontuadas, concluídas e consolidadas; a segunda só para quem passou."""
    prova = notas_de(inscricoes, [nota for nota, _ in notas])
    m.avaliar(ETAPA_PROVA, prova)
    titulos = {
        inscricao: valor
        for inscricao, (_, valor) in zip(inscricoes, notas, strict=True)
        if valor is not None
    }
    m.avaliar(ETAPA_TITULOS, notas_de(list(titulos), list(titulos.values())))


def montar_c01(m):
    """Elaboração: o rascunho com Perfil, Cronograma e Etapas, e sem os Documentos Exigidos."""
    m.criar()
    m.elaborar(
        perfis=c.perfil_de_notas(),
        inicio=m.agora + timedelta(days=7),
        duracao_dias=30,
        documentos=[],
    )


def montar_c02(m):
    _edital_de_notas(m, inscritos=3, encerrar=False)


def montar_c03(m):
    _edital_de_notas(m, inscritos=8, reservada=(7, 8))


def montar_c04(m):
    inscricoes = _edital_de_notas(
        m, inscritos=len(NOTAS_DA_CLASSIFICACAO), reservada=RESERVADAS_DA_CLASSIFICACAO
    )
    m.constituir_comissao(alocar_em=(ETAPA_PROVA, ETAPA_TITULOS, ETAPA_DOCUMENTAL))
    _avaliar_as_pontuadas(m, inscricoes, NOTAS_DA_CLASSIFICACAO)


def montar_c05(m):
    """Avaliação pendente: a prova distribuída à avaliação 1, com três de oito concluídas."""
    inscricoes = _edital_de_notas(m, inscritos=8, reservada=(7, 8))
    m.constituir_comissao(alocar_em=(ETAPA_PROVA, ETAPA_TITULOS, ETAPA_DOCUMENTAL))
    m.distribuir(ETAPA_PROVA, inscricoes)
    from processo_seletivo.avaliacoes.application.avaliacao import concluir
    from processo_seletivo.publicacoes.application.selectors import effective_version

    versao = effective_version(edital_id=m.edital.id)
    for inscricao, nota in zip(inscricoes[:3], ("8.5", "7.0", "5.5"), strict=True):
        concluir(
            ator=m.ator(AVALIACAO_1),
            edital=m.edital,
            etapa_id=m.id(ETAPA_PROVA),
            inscricao_id=inscricao.id,
            pontuacao=c.Decimal(nota),
            parecer=f"Avaliação de treinamento. {c.MARCA}.",
            expected_revision=1,
            versao_reconhecida=versao.id,
            correlation_id=m.correlacao,
        )


def _ate_o_resultado(
    m, notas, *, natureza="PRELIMINAR", janela="declarada", documentos=None, **do_edital
):
    inscricoes = _edital_de_notas(
        m, inscritos=len(notas), janela=janela, documentos=documentos, **do_edital
    )
    m.constituir_comissao(alocar_em=(ETAPA_PROVA, ETAPA_TITULOS, ETAPA_DOCUMENTAL))
    _avaliar_as_pontuadas(m, inscricoes, notas)
    ato = m.emitir_ordem()
    # O marco que nega o recurso publica o definitivo sem declaração nenhuma (209, FR-11330): a de
    # "encerramento do prazo", que o cenário escrevia aqui, deixou de existir.
    m.divulgar(ato, natureza)
    return inscricoes


# Quem já recorreu no C08: o candidato 03, do empate residual com o 04. **Não o 07 nem o 08**: o
# exercício do candidato é o do 08, eliminado na prova, e a mesma pessoa não recorre duas vezes do
# mesmo resultado (FR-011 da `018`).
RECORRENTE_DO_C08 = 3


def montar_c08(m):
    """O preliminar divulgado, e um recurso já interposto **e admitido** (V-8 do estudo de 12/11).

    Sem ele, o Julgador abria o cenário com a fila vazia, e a frente dele — que a presidência
    precisa enxergar em "quem faz o quê" — não tinha trabalho nenhum a mostrar.
    """
    inscricoes = _ate_o_resultado(m, NOTAS_DA_CLASSIFICACAO[:8])
    recurso = m.recorrer(
        inscricoes[RECORRENTE_DO_C08 - 1],
        "Empatei em tudo com o candidato 04. Peço a revisão da nota de títulos: o certificado de "
        "especialização que anexei não foi pontuado",
        f"{RECORRENTE_DO_C08:02d}",
    )
    m.admitir_recurso(recurso, f"{RECORRENTE_DO_C08:02d}")


def montar_c09(m):
    """O definitivo sem preliminar: o marco declara que não admite recurso (`--janela negada`)."""
    _ate_o_resultado(m, NOTAS_DA_CONVOCACAO, natureza="DEFINITIVA", janela="negada")


def _ate_a_apuracao(m, notas, *, habilitadas=None, documentos=None, **do_edital):
    inscricoes = _ate_o_resultado(m, notas, documentos=documentos, **do_edital)
    habilitadas = inscricoes if habilitadas is None else habilitadas
    m.cortar()
    alcancadas = m.participantes(ETAPA_DOCUMENTAL)
    m.avaliar(
        ETAPA_DOCUMENTAL,
        {
            inscricao: ("FAVORAVEL" if inscricao in habilitadas else "DESFAVORAVEL")
            for inscricao in inscricoes
            if inscricao.id in alcancadas
        },
    )
    m.apurar()
    return inscricoes


def montar_c10(m):
    _ate_a_apuracao(m, NOTAS_DA_CONVOCACAO)


def _convocar_e_comunicar(m, inscricoes):
    convocacoes = []
    for ordem, inscricao in enumerate(inscricoes, 1):
        convocacao = m.convocar(inscricao, ordem)
        m.comunicar(convocacao, ordem)
        convocacoes.append(convocacao)
    return convocacoes


def montar_c11(m):
    """Três convocados: nada entregue; diploma entregue e devolvido como pendente; tudo entregue."""
    inscricoes = _ate_a_apuracao(m, NOTAS_DA_CONVOCACAO)
    primeira, segunda, terceira = _convocar_e_comunicar(m, inscricoes[:3])
    diploma = m.apresentar(segunda, inscricoes[1], c.DOC_DIPLOMA)
    m.conferir(
        segunda,
        c.DOC_DIPLOMA,
        diploma,
        "PENDENTE",
        motivo="Arquivo ilegível: envie novamente, com todas as páginas (treinamento).",
    )
    m.apresentar(terceira, inscricoes[2], c.DOC_DIPLOMA)
    m.apresentar(terceira, inscricoes[2], c.DOC_RESIDENCIA)


def montar_c12(m):
    """Três convocados com diploma e residência entregues, nenhum item conferido ainda.

    **Nenhum já conforme, e é regra, não escolha**: conferir como conforme exige que o próprio
    conferente tenha aberto o arquivo (FR-3611 da `115`), e a abertura é registrada pela tela que o
    serve. O gerador não a fabrica — a primeira conferência é do operador, como deve ser.
    """
    inscricoes = _ate_a_apuracao(m, NOTAS_DA_CONVOCACAO)
    convocacoes = _convocar_e_comunicar(m, inscricoes[:3])
    for convocacao, inscricao in zip(convocacoes, inscricoes[:3], strict=True):
        m.apresentar(convocacao, inscricao, c.DOC_DIPLOMA)
        m.apresentar(convocacao, inscricao, c.DOC_RESIDENCIA)
    # **Um membro que não preside, alocado à conferência** (V-8 do estudo de 12/11): é a outra base
    # de quem confere, e sem ela a conferência deste Edital só tinha a presidência para mostrar.
    m.alocar_a_conferencia(AVALIACAO_2)


def montar_c13(m):
    _edital_de_notas(m, inscritos=2, encerrar=False)


def montar_c14(m):
    _ate_o_resultado(m, NOTAS_DA_CONVOCACAO, natureza="DEFINITIVA", janela="negada")


def montar_c15(m):
    """Vagas que sobram: três inscritos para quatro vagas, um inabilitado na análise documental."""
    notas = NOTAS_DA_CONVOCACAO[:3]
    inscricoes = _ate_o_resultado(m, notas)
    m.cortar()
    m.avaliar(
        ETAPA_DOCUMENTAL,
        {
            inscricoes[0]: "FAVORAVEL",
            inscricoes[1]: "FAVORAVEL",
            inscricoes[2]: "DESFAVORAVEL",
        },
    )
    m.apurar()


def _aptas_para_formalizacao(m):
    """Três convocados com aceite, e a definição com a identificação (FR-6720, FR-6728, D-010).

    O Edital não pede documento na convocação: o aceite passa sem conferência, e a pessoa nasce
    apta. A pessoa do setor nasce habilitada — o vínculo Formalização na unidade (FR-6722).
    """
    inscricoes = _ate_a_apuracao(m, NOTAS_DA_CONVOCACAO, documentos=c.documentos_da_formalizacao())
    for ordem, convocacao in enumerate(_convocar_e_comunicar(m, inscricoes[:3]), 1):
        m.desfechar(convocacao, ordem)
    m.definir_formalizacao([c.DOC_IDENTIFICACAO])
    return m.habilitar_formalizacao()


def montar_c16(m):
    """Exportar: a pessoa do setor habilitada **e** designada (FR-6723)."""
    m.designar_formalizacao(_aptas_para_formalizacao(m))


def montar_c17(m):
    """Designar: a pessoa do setor só habilitada, sem designação (FR-6723)."""
    _aptas_para_formalizacao(m)


def montar_c24(m):
    """Entrega pessoal: um convocado sem registro, um recebido e um com documento a levar (217)."""
    inscricoes = _ate_a_apuracao(
        m,
        NOTAS_DA_CONVOCACAO,
        perfis=c.que_atendem(c.perfil_de_notas(), ATENDE_PESSOALMENTE, evento=c.EVENTO_ATENDIMENTO),
        eventos=(c.evento_do_atendimento(m.agora, m.agora + timedelta(days=30)),),
    )
    _, segunda, terceira = _convocar_e_comunicar(m, inscricoes[:3])
    m.receber(segunda, 2)
    m.receber(
        terceira,
        3,
        faltou={c.DOC_RESIDENCIA: "Comprovante com mais de três meses: traga um recente."},
    )


def montar_c25(m):
    """Nada a fazer: três convocados que o Edital não manda enviar nem levar nada (217)."""
    inscricoes = _ate_a_apuracao(
        m,
        NOTAS_DA_CONVOCACAO,
        documentos=c.documentos_da_formalizacao(),
        perfis=c.que_atendem(c.perfil_de_notas(), NADA_A_FAZER),
    )
    _convocar_e_comunicar(m, inscricoes[:3])


def montar_c26(m):
    """Da convocação ao setor, com o Requerimento de Matrícula (225, FR-12770).

    Três convocados pela página do GPS, em pontos diferentes: a 01 com o Requerimento enviado, o
    aceite e já no quadro do setor; o 02 com o Requerimento enviado e o documento devolvido; a 03
    sem nada feito. A convocação leva a orientação da comissão (214, T083).

    **O documento é condicional**, e a 01 não está na condição: é o que deixa o aceite dela ser de
    verdade sem o gerador fabricar a abertura de um arquivo (D-007). O 02 precisa ser homem.
    """
    from processo_seletivo.convocacao.domain.orientacao import PRESENCIAL, Orientacao
    from processo_seletivo.requerimentos.domain.nomes import FEMININO, MASCULINO

    inscricoes = _ate_a_apuracao(
        m,
        NOTAS_DA_CONVOCACAO,
        documentos=c.documentos_do_requerimento(),
        perfis=c.que_convocam_por_publicacao(c.perfil_de_notas()),
        requerimento_na_convocacao=True,
        publica_no_gps=True,
    )[:3]
    orientacao = Orientacao(
        tipo=PRESENCIAL,
        o_que_fazer="Participar do acolhimento da turma",
        local="Auditório (treinamento)",
        horario="das 14h às 16h",
        outras_instrucoes=(
            "O Requerimento de Matrícula e o comprovante são enviados por aqui, antes do "
            "acolhimento."
        ),
    )
    primeira, segunda, _ = [
        m.convocar(inscricao, ordem, orientacao=orientacao)
        for ordem, inscricao in enumerate(inscricoes, 1)
    ]
    m.publicar_convocados()
    m.dizer("Enviando o Requerimento de Matrícula da 01 e do 02 pelo caminho do portal…")
    m.enviar_requerimento(inscricoes[0], FEMININO)
    m.enviar_requerimento(inscricoes[1], MASCULINO)
    quitacao = m.apresentar(segunda, inscricoes[1], c.DOC_QUITACAO_MILITAR)
    m.conferir(
        segunda,
        c.DOC_QUITACAO_MILITAR,
        quitacao,
        "PENDENTE",
        motivo="Falta o verso do documento: envie novamente, frente e verso (treinamento).",
    )
    m.conferir(
        primeira,
        c.DOC_QUITACAO_MILITAR,
        None,
        "NAO_SE_APLICA",
        motivo="O Edital pede este documento só a pessoas do sexo masculino (treinamento).",
    )
    m.desfechar(primeira, 1)
    m.definir_formalizacao([c.DOC_IDENTIFICACAO, c.DOC_QUITACAO_MILITAR], com_requerimento=True)
    m.designar_formalizacao(m.habilitar_formalizacao())


# Quem declara a cota PPP no cenário de sorteio: três dos dez, de modo que a relação da cota tenha
# mais inscritos que a única vaga reservada e o sorteio dela também decida alguma coisa.
COTISTAS_DO_SORTEIO = (2, 5, 9)


def _edital_de_sorteio(m, *, inscritos=10):
    m.criar()
    m.elaborar(
        perfis=c.perfil_de_sorteio(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_sorteio(),
        metodo=c.metodo_do_sorteio(concurso_da_rodada(m.unidade, m.codigo, m.rodada)),
        etapas=(ETAPA_TITULOS,),
    )
    m.publicar()
    m.inscrever(inscritos, reservada=COTISTAS_DO_SORTEIO)
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao()


def concurso_da_rodada(unidade, codigo, rodada):
    """`807001NNN` para o C07 na rodada 1 da unidade NNN — acima do 5000 que a fonte de
    demonstração dá por feito.

    **A ocorrência é única por fonte e referência no banco inteiro**, e não por unidade: sem a
    unidade no número, o C07 da segunda unidade a carregar era recusado, porque o concurso dele já
    tinha sido observado pela primeira. Os três últimos dígitos são um resumo do código da
    unidade; duas unidades que caíssem no mesmo resumo teriam o cenário de sorteio recusado na
    pré-visualização, com o motivo — não há colisão silenciosa. A rodada tem três dígitos, para que
    a rodada 100 de um cenário não se confunda com a 10 de outra unidade.
    """
    resumo = int(hashlib.sha256(unidade.encode()).hexdigest(), 16) % 1000
    return f"8{int(codigo[1:]):02d}{rodada:03d}{resumo:03d}"


#: A fonte do C21: a de demonstração que publica **só a data**, como a Caixa (102, D-007). Com a
#: outra, que responde "agora", nenhum congelamento é condenado, e o impedimento não existiria.
FONTE_SO_A_DATA = "Fonte de demonstração (só a data)"
#: Às 20h05, a hora da extração da Loteria Federal: a do Edital 72/2026, que motivou a `102`.
HORA_DA_EXTRACAO = (20, 5)


def extracao_do_c21(agora, dias):
    """`occurrenceAt` às 20h05 do dia `dias` depois de `agora`, no fuso institucional."""
    from processo_seletivo.shared.tempo import ZONA

    dia = timezone.localtime(agora, ZONA) + timedelta(days=dias)
    hora, minuto = HORA_DA_EXTRACAO
    return dia.replace(hour=hora, minute=minuto, second=0, microsecond=0).isoformat()


def montar_c21(m):
    """O sorteio condenado pela data da extração: o Edital 72/2026, em treinamento (102; 196).

    **Publicado viável**, com a extração no dia seguinte ao fim das inscrições — a publicação recusa
    o outro caso (`_extracao_inviavel`). **Uma Retificação** encerra as inscrições agora e, na mesma
    peça, antecipa a extração para hoje às 20h05: na Retificação o achado é só advertência (D-005 da
    `102`), porque ela é a saída do Edital condenado e recusá-la tiraria dele também a saída. Com a
    fonte que publica só a data, a extração vale desde 00h00 de hoje, e nenhum congelamento possível
    vem antes dela.

    É o que faltava aos C01–C20 (CEN-1; linha 41 da matriz da `196`): uma providência **impedida**
    de quem conduz, com quem resolve — a presidência lê "Congelar a relação" em "Impedidas", e a
    saída é de quem elabora Retificações.
    """
    metodo = c.metodo_do_sorteio(concurso_da_rodada(m.unidade, m.codigo, m.rodada))
    metodo["source"] = FONTE_SO_A_DATA
    # O dia seguinte ao fim das inscrições (`inicio` + 40 dias = agora + 30).
    metodo["occurrenceAt"] = extracao_do_c21(m.agora, 31)
    metodo["derivation"] = (
        f"Concurso {metodo['occurrence']} da fonte de demonstração que publica só a data, como a "
        "Loteria Federal (cenário de treinamento, sem valor legal)."
    )
    m.criar()
    m.elaborar(
        perfis=c.perfil_de_sorteio(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_sorteio(),
        metodo=metodo,
        etapas=(ETAPA_TITULOS,),
    )
    m.publicar()
    m.inscrever(10, reservada=COTISTAS_DO_SORTEIO)
    m.dizer("Encerrando as inscrições e antecipando a extração, numa Retificação…")
    m.retificar(
        [
            {
                "targetPath": f"/schedule/id={m.id(c.EVENTO_INSCRICOES)}/endAt",
                "operation": "REPLACE",
                "newValue": timezone.now().isoformat(),
            },
            {
                "targetPath": "/drawMethod/occurrenceAt",
                "operation": "REPLACE",
                "newValue": extracao_do_c21(m.agora, 0),
            },
        ],
        "Encerramento do prazo de inscrições e antecipação da extração do sorteio.",
        "encerrar",
    )
    m.constituir_comissao()


# Os estados do C22 e do C23 (185; 196, CEN-1), pela ordem dos candidatos: quatro na cota, três
# confirmados e um não, e o 05, só na ampla, que a Etapa não alcança.
NAO_CONFIRMADO_DO_C22 = 4
NA_AMPLA_DO_C22 = 5


def periodos_da_verificacao_publicada(agora):
    """Os períodos do C22 e do C23, em dias locais contados da carga.

    A convocação três dias antes; a verificação de anteontem até hoje, com a agenda de ontem; a
    preliminar amanhã, o recurso de depois de amanhã a quatro dias, e a definitiva no quinto. **O
    recurso no futuro é o que o C23 precisa**: a definitiva espera o fim dele, e é essa espera, com
    a data, que o Publicador lê em "Aguardando prazo".
    """
    from datetime import datetime, time

    from processo_seletivo.shared.tempo import ZONA

    hoje = timezone.localtime(agora, ZONA).date()

    def dia(deslocamento, inicio=8, fim=18, dias=0):
        primeiro = hoje + timedelta(days=deslocamento)
        return (
            datetime.combine(primeiro, time(inicio), tzinfo=ZONA),
            datetime.combine(primeiro + timedelta(days=dias), time(fim), tzinfo=ZONA),
        )

    return {
        "CONVOCACAO": dia(-3),
        "VERIFICACAO": dia(-2, dias=2),
        "AGENDA": hoje - timedelta(days=1),
        "PRELIMINAR": dia(1),
        "RECURSO": dia(2, dias=2),
        "DEFINITIVA": dia(5),
    }


def _verificacao_deliberada(m):
    """A Etapa restrita com resultado próprio, convocada pela agenda e consolidada (185, FR-8715).

    **Pronta para a preliminar**: todos os convocados têm desfecho, e a recusa da publicação —
    a régua do Centro (D-006 da `185`) — não acusa nada. O 04 não foi confirmado, e o documento
    mostra os dois desfechos: "Permanece na reserva" e "Segue apenas na ampla concorrência".
    """
    from datetime import time

    periodos = periodos_da_verificacao_publicada(m.agora)
    m.criar()
    m.elaborar(
        perfis=c.perfil_de_notas(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_notas(),
        etapas_a_mais=[c.etapa_da_verificacao_com_resultado_proprio()],
        eventos_a_mais=[
            c.evento_da_verificacao(*periodos["VERIFICACAO"]),
            *c.eventos_do_resultado_da_verificacao(periodos),
        ],
        ordem_cronologica=True,
    )
    m.publicar()
    inscricoes = m.inscrever(NA_AMPLA_DO_C22, reservada=tuple(range(1, NA_AMPLA_DO_C22)))
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao(alocar_em=(c.ETAPA_VERIFICACAO,))
    m.publicar_agenda(c.ETAPA_VERIFICACAO, periodos["AGENDA"], ((time(8), time(12)),))
    m.deliberar(
        c.ETAPA_VERIFICACAO,
        {
            inscricao: ("DESFAVORAVEL" if posicao == NAO_CONFIRMADO_DO_C22 else "FAVORAVEL")
            for posicao, inscricao in enumerate(inscricoes[: NA_AMPLA_DO_C22 - 1], 1)
        },
    )


def montar_c22(m):
    """O resultado da verificação pronto para a preliminar: a linha 38 da matriz da `196`."""
    _verificacao_deliberada(m)


def montar_c23(m):
    """A preliminar publicada, e o prazo de recurso correndo: a linha 39 da matriz da `196`."""
    _verificacao_deliberada(m)
    m.publicar_resultado_da_etapa(c.ETAPA_VERIFICACAO, "PRELIMINAR")


def montar_c06(m):
    _edital_de_sorteio(m)


def montar_c07(m):
    _edital_de_sorteio(m)
    m.congelar_relacao()
    m.congelar_relacao(reservada=True)


# ---------------------------------------------------------------------------------------------
# As fichas
# ---------------------------------------------------------------------------------------------

# Os estados do C18 (171), pela ordem dos candidatos: os quatro que a Etapa restrita alcança, e o
# 05, na ampla.
SEM_AVALIADOR_DO_C18 = 1
SEM_PARECER_DO_C18 = 2
UM_PARECER_DO_C18 = 3
DOIS_PARECERES_DO_C18 = 4
NA_AMPLA_DO_C18 = 5


def montar_c18(m):
    """A Etapa restrita em curso, sem ninguém avisado (171, FR-7333).

    Quatro alcançados, em quatro estados do mesmo período: sem avaliador; distribuído, sem parecer;
    com um parecer de dois; com os dois, à espera da consolidação. O quinto está só na ampla, e a
    Etapa não o alcança. **Ninguém avisado**: o aviso do passo é um gesto só sobre todos os que
    participam, e um cenário de um período não mostra avisado e não avisado ao mesmo tempo — o
    exercício é a presidência avisar.
    """
    from processo_seletivo.avaliacoes.application.avaliacao import concluir
    from processo_seletivo.publicacoes.application.selectors import effective_version

    m.criar()
    m.elaborar(
        perfis=c.perfil_de_notas(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_notas(),
        etapas_a_mais=[c.etapa_da_verificacao()],
        eventos_a_mais=[
            c.evento_da_verificacao(m.agora - timedelta(hours=1), m.agora + timedelta(days=7))
        ],
    )
    m.publicar()
    inscricoes = m.inscrever(
        NA_AMPLA_DO_C18,
        reservada=(
            SEM_AVALIADOR_DO_C18,
            SEM_PARECER_DO_C18,
            UM_PARECER_DO_C18,
            DOIS_PARECERES_DO_C18,
        ),
    )
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao(alocar_em=(c.ETAPA_VERIFICACAO,))
    distribuidas = inscricoes[SEM_PARECER_DO_C18 - 1 : DOIS_PARECERES_DO_C18]
    m.distribuir(c.ETAPA_VERIFICACAO, distribuidas, avaliadores=(AVALIACAO_1, AVALIACAO_2))
    versao = effective_version(edital_id=m.edital.id)
    pareceres = [
        (inscricoes[UM_PARECER_DO_C18 - 1], AVALIACAO_1),
        (inscricoes[DOIS_PARECERES_DO_C18 - 1], AVALIACAO_1),
        (inscricoes[DOIS_PARECERES_DO_C18 - 1], AVALIACAO_2),
    ]
    for inscricao, avaliador in pareceres:
        concluir(
            ator=m.ator(avaliador),
            edital=m.edital,
            etapa_id=m.id(c.ETAPA_VERIFICACAO),
            inscricao_id=inscricao.id,
            pontuacao=None,
            sentido="FAVORAVEL",
            parecer=f"Parecer de treinamento. {c.MARCA}.",
            expected_revision=1,
            versao_reconhecida=versao.id,
            correlation_id=m.correlacao,
        )


# Os estados do C19 (171, FR-7337), pela ordem dos candidatos: três na cota, cada um num ponto do
# caminho do vídeo, e o 04, na ampla.
VAI_GRAVAR_DO_C19 = 1
VIDEO_A_ASSISTIR_DO_C19 = 2
VIDEO_QUE_NAO_CONFIRMOU_DO_C19 = 3
NA_AMPLA_DO_C19 = 4


def _enviar_o_video_de_treinamento(m, inscricao, etapa_id):
    """O vídeo de treinamento, enviado pelo serviço do portal, em partes, como o titular enviaria.

    Pelo mesmo `envio` do portal, e não por gravação direta: o resumo, a duração lida do contêiner e
    o comprovante saem da mesma conferência que vale para o vídeo de verdade (166).
    """
    from processo_seletivo.portal.identidade import IdentidadeDoCandidato
    from processo_seletivo.verificacao.application import envio
    from processo_seletivo.verificacao.domain import conteiner, roteiro

    dados = c.VIDEO_DE_TREINAMENTO.read_bytes()
    with c.VIDEO_DE_TREINAMENTO.open("rb") as arquivo:
        duracao = float(conteiner.ler(arquivo).duracao)
    passo = duracao / len(roteiro.CHAVES)
    marcas = [
        {"passo": chave, "instante": round(i * passo, 3)} for i, chave in enumerate(roteiro.CHAVES)
    ]
    identidade = IdentidadeDoCandidato(
        subject=inscricao.identity_subject, nome=inscricao.nome, cpf="", email=""
    )
    chaves = {"identidade": identidade, "inscricao_id": inscricao.id, "etapa_id": etapa_id}
    novo = envio.iniciar(
        **chaves,
        tamanho=len(dados),
        formato="video/mp4",
        duracao=duracao,
        marcas=marcas,
        roteiro_versao=roteiro.VERSAO,
        maioridade=True,
    )
    parte = 64 * 1024
    for inicio in range(0, len(dados), parte):
        envio.receber_parte(
            **chaves, envio_id=novo.id, deslocamento=inicio, dados=dados[inicio : inicio + parte]
        )
    return envio.concluir(
        **chaves,
        envio_id=novo.id,
        sha256=hashlib.sha256(dados).hexdigest(),
        correlation_id=m.correlacao,
    )


def montar_c19(m):
    """A Etapa restrita do C18, admitindo o vídeo, para a equipe gravar e avaliar (171, FR-7337).

    Três alcançados, nos três pontos do caminho do vídeo que um período só comporta: o 01 ainda vai
    gravar — é a equipe que grava, pelo portal —; o 02 enviou, e a comissão ainda não abriu; o 03
    enviou, os dois avaliadores abriram, e um parecer não confirma, de modo que a consolidação pede
    o encaminhamento à entrevista ao vivo (R-11: o vídeo só confirma). Os três estão distribuídos
    aos dois avaliadores, para que o vídeo que a equipe gravar no 01 chegue à Mesa sem passo a
    mais. O 04 está só na ampla. **Ninguém avisado**, como no C18.

    **Só com a chave do vídeo** (`VERIFICACAO_POR_VIDEO`): sem ela o portal não deixa gravar, e o
    cenário não teria o que mostrar. A recusa é a de `conflitos_de_montagem`, antes de qualquer
    escrita e já na pré-visualização (`exige_verificacao_por_video`).
    """
    from types import SimpleNamespace

    from processo_seletivo.avaliacoes.application.avaliacao import concluir
    from processo_seletivo.publicacoes.application.selectors import effective_version
    from processo_seletivo.verificacao.application import abertura

    m.criar()
    m.elaborar(
        perfis=c.perfil_de_notas(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_notas(),
        etapas_a_mais=[c.etapa_da_verificacao(video=True)],
        eventos_a_mais=[
            c.evento_da_verificacao(m.agora - timedelta(hours=1), m.agora + timedelta(days=7))
        ],
    )
    m.publicar()
    inscricoes = m.inscrever(
        NA_AMPLA_DO_C19,
        reservada=(VAI_GRAVAR_DO_C19, VIDEO_A_ASSISTIR_DO_C19, VIDEO_QUE_NAO_CONFIRMOU_DO_C19),
    )
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao(alocar_em=(c.ETAPA_VERIFICACAO,))
    etapa = m.id(c.ETAPA_VERIFICACAO)
    na_cota = inscricoes[VAI_GRAVAR_DO_C19 - 1 : VIDEO_QUE_NAO_CONFIRMOU_DO_C19]
    m.distribuir(c.ETAPA_VERIFICACAO, na_cota, avaliadores=(AVALIACAO_1, AVALIACAO_2))
    m.dizer("Enviando o vídeo de treinamento do 02 e do 03…")
    for posicao in (VIDEO_A_ASSISTIR_DO_C19, VIDEO_QUE_NAO_CONFIRMOU_DO_C19):
        _enviar_o_video_de_treinamento(m, inscricoes[posicao - 1], etapa)
    versao = effective_version(edital_id=m.edital.id)
    nao_confirmou = inscricoes[VIDEO_QUE_NAO_CONFIRMOU_DO_C19 - 1]
    for avaliador, sentido in ((AVALIACAO_1, "FAVORAVEL"), (AVALIACAO_2, "DESFAVORAVEL")):
        # Abrir é ato, e o parecer pelo vídeo o exige (FR-7134 da 166). A sessão é só onde a
        # abertura guarda o identificador para o reprodutor; aqui ninguém reproduz.
        abertura.abrir_pela_comissao(
            SimpleNamespace(session={}),
            ator=m.ator(avaliador),
            edital=m.edital,
            etapa_id=etapa,
            inscricao_id=nao_confirmou.id,
            correlation_id=m.correlacao,
        )
        concluir(
            ator=m.ator(avaliador),
            edital=m.edital,
            etapa_id=etapa,
            inscricao_id=nao_confirmou.id,
            pontuacao=None,
            sentido=sentido,
            parecer=f"Parecer de treinamento. {c.MARCA}.",
            expected_revision=1,
            versao_reconhecida=versao.id,
            correlation_id=m.correlacao,
        )


# O C20 (167). **Vinte participantes**, o teto de pessoas por rodada (`PESSOAS_POR_RODADA`): é o que
# faz a agenda de um dia não bastar. Com 20 minutos de entrevista e 10 de intervalo, um dia de
# manhã e tarde (08:00–12:00 e 13:00–17:00) dá 16 horários, e o simulador diz "Faltam 4 horários
# para as 20 pessoas" — a falta que o exercício resolve acrescentando um dia.
PARTICIPANTES_DO_C20 = 20
# Dois na cota, para que a lista da agenda mostre as duas modalidades lado a lado sem diferença: a
# Entrevista alcança todos, e a página pública mostra nome e protocolo de cada um (D-009 da 167).
COTISTAS_DO_C20 = (4, 11)
# A Prova de todos acima da mínima (6,0): ninguém é eliminado, e os vinte seguem para a Entrevista.
NOTAS_DA_PROVA_DO_C20 = (
    "9.5",
    "9.0",
    "8.5",
    "8.5",
    "8.0",
    "8.0",
    "7.5",
    "7.5",
    "7.5",
    "7.0",
    "7.0",
    "7.0",
    "6.5",
    "6.5",
    "6.5",
    "6.5",
    "6.0",
    "6.0",
    "6.0",
    "6.0",
)
# O período da Entrevista: três dias úteis, de segunda a quarta, a partir do 27º depois da carga —
# depois da Prova do molde (25º) e antes do "Resultado final" (50º), para que o cronograma se leia
# na ordem do certame.
INICIO_DA_ENTREVISTA_DO_C20 = 27
DIAS_DA_ENTREVISTA_DO_C20 = 3


def periodo_da_entrevista(agora):
    """`(início, fim)` do Evento: de segunda a quarta, das 08:00 do primeiro dia às 18:00 do último.

    **Em datas locais**, e não em horas contadas da carga: a agenda compara dias do calendário de
    Brasília (`leitura.periodo_da_etapa`), e um Evento contado em horas começaria às 14:37 de um
    dia e terminaria às 14:37 de outro.

    **Na primeira segunda-feira a partir do 27º dia**: contado direto, o período caía no sábado
    conforme o dia da carga (visto no banco local, numa carga de domingo), e a equipe montava
    entrevistas num fim de semana. Começa, portanto, entre o 27º e o 33º dia.
    """
    from datetime import datetime, time

    from processo_seletivo.shared.tempo import ZONA

    primeiro = timezone.localtime(agora, ZONA).date() + timedelta(days=INICIO_DA_ENTREVISTA_DO_C20)
    primeiro += timedelta(days=-primeiro.weekday() % 7)
    ultimo = primeiro + timedelta(days=DIAS_DA_ENTREVISTA_DO_C20 - 1)
    return (
        datetime.combine(primeiro, time(8), tzinfo=ZONA),
        datetime.combine(ultimo, time(18), tzinfo=ZONA),
    )


def perfil_da_entrevista():
    """O Perfil de notas, com o marco somando a Prova e a Entrevista, no lugar dos Títulos."""
    (perfil,) = c.perfil_de_notas()
    marco = perfil["classificationMilestones"][0]
    marco["stages"] = [ETAPA_PROVA, c.ETAPA_ENTREVISTA]
    return [perfil]


def montar_c20(m):
    """A Prova consolidada, e a Entrevista com vinte participantes e a agenda vazia (167).

    **A agenda não é tocada**: configurar, montar, conferir e publicar são o exercício inteiro, e um
    cenário que já trouxesse a configuração tiraria da equipe o simulador, que é a primeira tela.
    Por isso também ninguém foi distribuído na Entrevista — a avaliação dela vem depois do dia.

    **A autoridade que assina a agenda é a da carga**, já usada pela publicação do Edital: a
    conferência a oferece entre as vigentes, e escolhê-la não congela cadastro nenhum (FR-1121).
    """
    m.criar()
    m.elaborar(
        perfis=perfil_da_entrevista(),
        inicio=m.agora - timedelta(days=10),
        duracao_dias=40,
        documentos=c.documentos_de_notas(),
        etapas=(ETAPA_PROVA, ETAPA_DOCUMENTAL),
        etapas_a_mais=[c.etapa_da_entrevista()],
        eventos_a_mais=[c.evento_da_entrevista(*periodo_da_entrevista(m.agora))],
        ordem_cronologica=True,
    )
    m.publicar()
    inscricoes = m.inscrever(PARTICIPANTES_DO_C20, reservada=COTISTAS_DO_C20)
    m.encerrar_inscricoes(timezone.now())
    m.constituir_comissao(alocar_em=(ETAPA_PROVA, c.ETAPA_ENTREVISTA, ETAPA_DOCUMENTAL))
    m.dar_email_a_quem_avalia()
    m.avaliar(ETAPA_PROVA, notas_de(inscricoes, NOTAS_DA_PROVA_DO_C20))


_SELECAO = "Professor substituto (Perfil docente de Informática, com cota PPP)"
_CURSO = "Curso técnico EaD (ampla concorrência e cota PPP)"
_EQUIPE_DA_PUBLICACAO = (
    f"Elaborador ({ELABORACAO})",
    f"Homologador ({HOMOLOGACAO})",
    f"Publicador ({PUBLICACAO})",
)

CENARIOS = (
    Cenario(
        codigo="C01",
        nome="Elaboração de edital",
        objetivo="Completar um Edital em elaboração e levá-lo à publicação.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "Edital EM ELABORAÇÃO com Perfil, vagas, modalidades, Cronograma e Etapas; sem "
            "Documentos Exigidos."
        ),
        precondicoes=("Inscrições previstas para começar daqui a 7 dias.",),
        papeis=_EQUIPE_DA_PUBLICACAO,
        proxima_acao=(
            "Elaborador: acrescentar os Documentos Exigidos, revisar e submeter; Homologador: "
            "homologar; Publicador: publicar."
        ),
        resultado_esperado="Edital PUBLICADO, com a versão consolidada e o documento oficial.",
        dependencias=("Uma autoridade vigente na unidade.",),
        montar=montar_c01,
        validade_dias=7,
    ),
    Cenario(
        codigo="C02",
        nome="Inscrições abertas",
        objetivo="Percorrer a jornada do candidato e acompanhar as inscrições na gestão.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial="Edital PUBLICADO, período de inscrições aberto, 3 inscrições enviadas.",
        precondicoes=("Período de inscrições aberto por 30 dias a partir da geração.",),
        papeis=("Candidato (portal, por código no e-mail)", f"Gestor ({GESTAO})"),
        proxima_acao="Inscrever-se pelo portal; consultar as inscrições como Gestor.",
        resultado_esperado="Nova inscrição enviada, com protocolo e comprovante.",
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c02,
        validade_dias=30,
    ),
    Cenario(
        codigo="C03",
        nome="Inscrições encerradas",
        objetivo="Consultar inscritos e preparar a avaliação depois do prazo.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "Edital PUBLICADO, inscrições encerradas por Retificação, 8 inscrições (2 na cota)."
        ),
        precondicoes=("Sem comissão constituída.",),
        papeis=(f"Gestor ({GESTAO})",),
        proxima_acao="Consultar os inscritos; constituir a comissão e alocar as Etapas.",
        resultado_esperado="Comissão constituída, pronta para distribuir as avaliações.",
        dependencias=(),
        montar=montar_c03,
    ),
    Cenario(
        codigo="C04",
        nome="Classificação por notas",
        objetivo="Emitir a ordem classificatória e conferir empates, desempate e listas.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas: soma ponderada, desempate pela maior nota na prova",
        estado_inicial=(
            "10 inscritos (2 na cota), prova e títulos avaliados e consolidados; nenhuma ordem "
            "emitida."
        ),
        precondicoes=(
            "Empate no total resolvido pela prova (candidatos 01 e 02).",
            "Empate que os critérios não desfazem: 03 e 04 dividem a posição.",
            "Eliminado na prova (08).",
            "Quatro vagas: três na ampla e uma na cota.",
        ),
        papeis=(f"Presidência da comissão ({PRESIDENCIA})", f"Publicador ({PUBLICACAO})"),
        proxima_acao="Presidência: conferir a prévia e emitir a ordem; Publicador: divulgar.",
        resultado_esperado="Ordem emitida por recorte; resultado preliminar divulgado.",
        dependencias=(),
        montar=montar_c04,
    ),
    Cenario(
        codigo="C05",
        nome="Avaliação pendente",
        objetivo="Registrar avaliações na Mesa e consolidar a Etapa.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial="8 inscritos; prova distribuída à avaliação 1, 3 concluídas e 5 pendentes.",
        precondicoes=("Comissão constituída e alocada nas três Etapas.",),
        papeis=(f"Avaliação ({AVALIACAO_1})", f"Presidência ({PRESIDENCIA})"),
        proxima_acao="Avaliação 1: concluir as pendentes; Presidência: consolidar a prova.",
        resultado_esperado="Prova consolidada, com a eliminação de quem ficar abaixo de 6,0.",
        dependencias=(),
        montar=montar_c05,
    ),
    Cenario(
        codigo="C06",
        nome="Sorteio antes do congelamento",
        objetivo=(
            "Conferir as inscrições e congelar as relações do sorteio: a da ampla concorrência e "
            "a da cota PPP."
        ),
        tipo_de_selecao=_CURSO,
        metodo="Sorteio (Fonte de demonstração)",
        estado_inicial=(
            "Edital de sorteio PUBLICADO, 10 inscrições (3 declaram a cota PPP), inscrições "
            "encerradas."
        ),
        precondicoes=(
            "Comissão constituída.",
            "Quatro vagas para dez inscritos: três na ampla concorrência e uma na cota PPP.",
            "A cota se declara na inscrição, sem anexo; a autodeclaração é pedida na convocação.",
        ),
        papeis=(f"Presidência da comissão ({PRESIDENCIA})",),
        proxima_acao=(
            "Presidência: conferir e congelar a relação da ampla concorrência e, em seguida, a da "
            "cota PPP."
        ),
        resultado_esperado=(
            "Duas relações congeladas e publicadas: 10 participantes na ampla, 3 na cota."
        ),
        dependencias=("SORTEIO_FONTE_DE_DEMONSTRACAO=true no ambiente.",),
        montar=montar_c06,
        exige_fonte_de_demonstracao=True,
    ),
    Cenario(
        codigo="C07",
        nome="Sorteio pronto para execução",
        objetivo="Executar os dois sorteios, conferir o resultado e as listas.",
        tipo_de_selecao=_CURSO,
        metodo="Sorteio (Fonte de demonstração)",
        estado_inicial=(
            "Relações congeladas — 10 participantes na ampla concorrência e 3 na cota PPP; "
            "ocorrência ainda não observada."
        ),
        precondicoes=(
            "A fonte de demonstração responde na hora: não há extração futura a esperar.",
            "Os cotistas figuram nas duas listas, com número próprio em cada uma.",
        ),
        papeis=(f"Presidência da comissão ({PRESIDENCIA})",),
        proxima_acao=(
            "Presidência: observar a ocorrência e realizar o sorteio de cada lista — a mesma "
            "extração semeia as duas."
        ),
        resultado_esperado=(
            "Dois sorteios constituídos, com ordem, manifesto e verificação públicos; a "
            "comprovação da cota fica para a convocação."
        ),
        dependencias=("SORTEIO_FONTE_DE_DEMONSTRACAO=true no ambiente.",),
        montar=montar_c07,
        exige_fonte_de_demonstracao=True,
        limitacoes=(
            "A semente vem da Fonte de demonstração, e não da Loteria Federal: o resultado é "
            "reprodutível e serve só para treinamento (D-004).",
        ),
    ),
    Cenario(
        codigo="C08",
        nome="Resultado preliminar e recursos",
        objetivo="Interpor e julgar recursos contra o resultado preliminar.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "Resultado PRELIMINAR divulgado; janela recursal de 5 dias aberta; o candidato 03 já "
            "recorreu, e o recurso dele foi admitido."
        ),
        precondicoes=(
            "Candidato 08 eliminado na prova, com motivo para recorrer.",
            f"Recurso do candidato 03 admitido por {JULGAMENTO}, aguardando o mérito.",
        ),
        papeis=(
            "Candidato (portal)",
            "Julgador de recursos (papel do seletor)",
            f"Presidência ({PRESIDENCIA})",
        ),
        proxima_acao=(
            "Julgador: decidir o recurso do 03; candidato 08: recorrer; Julgador: admitir e "
            "decidir; Presidência: cumprir a decisão."
        ),
        resultado_esperado="Recursos julgados e, se deferido algum, a ordem sucessora.",
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c08,
        versao="2",
        validade_dias=5,
    ),
    Cenario(
        codigo="C09",
        nome="Resultado definitivo",
        objetivo="Examinar o resultado definitivo e preparar a convocação.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas, com marco que não admite recurso",
        estado_inicial="Resultado DEFINITIVO divulgado; Etapa documental ainda não avaliada.",
        precondicoes=("O marco declara expressamente que não admite recurso.",),
        papeis=(f"Presidência ({PRESIDENCIA})", f"Gestor ({GESTAO})"),
        proxima_acao="Examinar listas e situações; definir quem avança e habilitar na Etapa "
        "documental quem avançou, para convocar.",
        resultado_esperado="Etapa documental consolidada, com quem avança e as vagas definidos.",
        dependencias=(),
        montar=montar_c09,
    ),
    Cenario(
        codigo="C10",
        nome="Convocação",
        objetivo="Convocar candidatos para as vagas apuradas.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "6 candidatos habilitados; quem avança e as vagas definidos; ninguém convocado."
        ),
        precondicoes=("Documentos da convocação: diploma, residência e autodeclaração da cota.",),
        papeis=(f"Presidência ({PRESIDENCIA})",),
        proxima_acao="Presidência: convocar e comunicar a convocação.",
        resultado_esperado="Convocações praticadas, com a lista de documentos de cada pessoa.",
        dependencias=(),
        montar=montar_c10,
    ),
    Cenario(
        codigo="C11",
        nome="Entrega documental",
        objetivo="Experimentar a entrega dos documentos da convocação, como candidato.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "3 convocados comunicados: 01 sem entrega; 02 com o diploma devolvido como "
            "pendente; 03 com tudo entregue, aguardando conferência."
        ),
        precondicoes=("Prazo da convocação de 30 dias.",),
        papeis=("Candidato (portal)", f"Presidência ({PRESIDENCIA})"),
        proxima_acao="Candidatos 01 e 02: entregar e corrigir; Presidência: conferir.",
        resultado_esperado="Itens entregues e conferidos; convocação pronta para o desfecho.",
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c11,
        validade_dias=30,
    ),
    Cenario(
        codigo="C12",
        nome="Conferência documental",
        objetivo="Conferir documentos, um a um e em lote, e registrar o desfecho.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "3 convocados com diploma e residência entregues e nada conferido; autodeclaração "
            f"'não se aplica' a quem é da ampla; {AVALIACAO_2} alocada à conferência."
        ),
        precondicoes=(
            "Prazo da convocação de 30 dias.",
            f"{AVALIACAO_2} é membro, não preside, e está alocada à conferência de todos os "
            "Perfis: confere, e não desfecha.",
        ),
        papeis=(f"Presidência ({PRESIDENCIA})", f"Conferência ({AVALIACAO_2}, por alocação)"),
        proxima_acao=(
            f"{AVALIACAO_2}: conferir os itens de um convocado; Presidência: conferir os demais, "
            "devolver um como pendente, desfechar."
        ),
        resultado_esperado="Conferências registradas e desfecho de cada convocação.",
        dependencias=(),
        montar=montar_c12,
        versao="2",
        validade_dias=30,
    ),
    Cenario(
        codigo="C13",
        nome="Retificação",
        objetivo="Retificar um Edital publicado e ver o efeito nos inscritos.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial="Edital PUBLICADO, inscrições abertas, 2 inscrições enviadas.",
        precondicoes=("Período de inscrições aberto por 30 dias a partir da geração.",),
        papeis=_EQUIPE_DA_PUBLICACAO,
        proxima_acao="Elaborador: criar a Retificação; Homologador e Publicador: concluir.",
        resultado_esperado="Retificação publicada e versão consolidada nova.",
        dependencias=(),
        montar=montar_c13,
        validade_dias=30,
    ),
    Cenario(
        codigo="C14",
        nome="Encerramento",
        objetivo="Ler as pendências finais e encerrar o Edital e o Processo.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas, com marco que não admite recurso",
        estado_inicial="Resultado DEFINITIVO divulgado; convocação não iniciada.",
        precondicoes=("Gestor tem processo:encerrar e edital:encerrar.",),
        papeis=(f"Gestor ({GESTAO}, ou qualquer identidade com o papel Gestor)",),
        proxima_acao="Gestor: abrir o encerramento, ler as advertências e encerrar.",
        resultado_esperado="Edital e Processo ENCERRADOS, com o histórico na trilha.",
        dependencias=(),
        montar=montar_c14,
    ),
    Cenario(
        codigo="C15",
        nome="Vagas não preenchidas",
        objetivo="Ver a apuração com menos habilitados que vagas, e a cota sem candidato.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "3 inscritos para 4 vagas; 1 inabilitado na análise documental; quem avança e "
            "as vagas definidos."
        ),
        precondicoes=("Nenhum inscrito na cota.",),
        papeis=(f"Presidência ({PRESIDENCIA})",),
        proxima_acao="Presidência: ler a apuração e convocar os dois habilitados.",
        resultado_esperado="Duas convocações; vagas restantes apontadas como não preenchidas.",
        dependencias=(),
        montar=montar_c15,
    ),
    Cenario(
        codigo="C16",
        nome="Exportação à formalização",
        objetivo="Verificar e exportar, como o setor, os documentos das pessoas aptas.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos); documento só na inscrição",
        estado_inicial=(
            "3 convocados com aceite, aptos para formalização; definição dos documentos gravada "
            f"(a identificação); {FORMALIZACAO} com o papel Formalização e designada."
        ),
        precondicoes=(f"Entrar pela página de acesso com {FORMALIZACAO}, marcando Formalização.",),
        papeis=(f"Formalização ({FORMALIZACAO})", f"Presidência ({PRESIDENCIA})"),
        proxima_acao="Formalização: abrir o Edital, verificar e exportar o pacote.",
        resultado_esperado=(
            "Pacote baixado e registrado; o Centro conta as pessoas como disponibilizadas."
        ),
        dependencias=(),
        montar=montar_c16,
        provisiona_formalizacao=True,
        limitacoes=(
            "O pacote leva só a identificação: o aceite com documento da convocação exigiria "
            "conferência conforme, que o gerador não fabrica (D-010).",
        ),
    ),
    Cenario(
        codigo="C17",
        nome="Designação para a formalização",
        objetivo="Designar a pessoa do setor que vai receber os documentos do Edital.",
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos); documento só na inscrição",
        estado_inicial=(
            "3 convocados com aceite, aptos para formalização; definição gravada; "
            f"{FORMALIZACAO} com o papel Formalização e sem designação."
        ),
        precondicoes=(f"{FORMALIZACAO} tem o papel Formalização na unidade.",),
        papeis=(
            f"Presidência ({PRESIDENCIA}), ou quem administra os acessos da unidade",
            f"Formalização ({FORMALIZACAO})",
        ),
        proxima_acao=(
            f"Presidência (ou quem administra os acessos): designar {FORMALIZACAO}; "
            "Formalização: ver o Edital e exportar."
        ),
        resultado_esperado="Designação vigente; o Centro deixa de dizer que ninguém recebe.",
        dependencias=(),
        montar=montar_c17,
        provisiona_formalizacao=True,
    ),
    Cenario(
        codigo="C18",
        nome="Verificação da autodeclaração",
        objetivo=(
            "Conduzir uma Etapa só para quem se inscreveu na reserva: avisar, acompanhar os "
            "pareceres e ver o que o candidato lê."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="Etapa restrita à cota PPP, decisória, com dois pareceres e unanimidade",
        estado_inicial=(
            "4 inscritos na cota no período da Etapa: 1 sem avaliador, 1 sem parecer, 1 com um "
            "parecer de dois, 1 com os dois; 1 inscrito só na ampla; ninguém avisado."
        ),
        precondicoes=("O envio de avisos ligado no ambiente (`AVISOS_AOS_CANDIDATOS`).",),
        papeis=(
            f"Presidência ({PRESIDENCIA})",
            f"Avaliadores ({AVALIACAO_1}, {AVALIACAO_2})",
            "Candidato (01 a 04, na cota; 05, na ampla)",
        ),
        proxima_acao=(
            "Presidência: avisar os inscritos pelo Centro e distribuir o 01; avaliadores: dar os "
            "pareceres; candidato: ler o passo no acompanhamento."
        ),
        resultado_esperado=(
            "Aviso confirmado e despachado; pareceres completos; a Etapa consolidada pela regra."
        ),
        dependencias=("Correio do ambiente para o aviso e para o código de acesso do candidato.",),
        montar=montar_c18,
        validade_dias=7,
        limitacoes=(
            "O período vencido e o resultado visível ao candidato não cabem num período em curso: "
            "ficam na suíte (FR-7333 da 171).",
        ),
    ),
    Cenario(
        codigo="C19",
        nome="Verificação da autodeclaração por vídeo",
        objetivo=(
            "Percorrer o vídeo da verificação: o candidato grava e envia, a comissão assiste e dá "
            "o parecer, e a presidência encaminha à entrevista ao vivo quem o vídeo não confirmou."
        ),
        tipo_de_selecao=_SELECAO,
        metodo=(
            "A Etapa restrita do C18, admitindo o vídeo: cota PPP, dois pareceres, unanimidade; "
            "o vídeo só confirma"
        ),
        estado_inicial=(
            "3 inscritos na cota no período da Etapa, distribuídos aos dois avaliadores: 1 ainda "
            "vai gravar; 1 com vídeo enviado, que ninguém abriu; 1 com vídeo e dois pareceres, um "
            "que não confirma; 1 inscrito só na ampla; ninguém avisado."
        ),
        precondicoes=(
            "A verificação por vídeo ligada no ambiente (`VERIFICACAO_POR_VIDEO`), o que só é "
            "possível fora de produção.",
            "O envio de avisos ligado no ambiente (`AVISOS_AOS_CANDIDATOS`).",
        ),
        papeis=(
            f"Presidência ({PRESIDENCIA})",
            f"Avaliadores ({AVALIACAO_1}, {AVALIACAO_2})",
            "Candidato (01 a 03, na cota; 04, na ampla)",
        ),
        proxima_acao=(
            "Candidato 01: gravar e enviar pelo portal; avaliadores: abrir os vídeos do 01 e do 02 "
            "e dar os pareceres; presidência: consolidar e encaminhar o 03 à entrevista ao vivo."
        ),
        resultado_esperado=(
            "Vídeo do 01 enviado, com comprovante; pareceres pelo vídeo completos; o 03 "
            "encaminhado à entrevista ao vivo, sem Resultado desfavorável pelo vídeo."
        ),
        dependencias=(
            "Correio do ambiente para o código de acesso do candidato.",
            "Para gravar: navegador com câmera, em localhost ou HTTPS; ou a imagem de teste do "
            "portal, que só existe fora de produção.",
        ),
        montar=montar_c19,
        validade_dias=7,
        exige_verificacao_por_video=True,
        limitacoes=(
            "O vídeo do 02 e do 03 é o vídeo de treinamento, com barras de cor e a faixa de "
            "dado fictício: não há rosto a avaliar, e o exercício é o caminho, não o juízo.",
            "O resultado publicado e o período vencido ficam fora, como no C18.",
        ),
    ),
    Cenario(
        codigo="C20",
        nome="Agendamento da Etapa",
        objetivo=(
            "Configurar, montar, conferir e publicar a agenda de uma Entrevista, avisar as pessoas "
            "e remarcar uma delas."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + entrevista)",
        estado_inicial=(
            f"Prova consolidada; {PARTICIPANTES_DO_C20} pessoas participam da Entrevista, com "
            f"Evento de {DIAS_DA_ENTREVISTA_DO_C20} dias no cronograma; agenda sem configurar."
        ),
        precondicoes=(
            "Todos acima da nota mínima na Prova: a lista da Entrevista está fechada.",
            "O Evento da Entrevista vai de segunda a quarta, a partir da primeira segunda-feira "
            f"depois de {INICIO_DA_ENTREVISTA_DO_C20} dias da carga.",
            "Uma autoridade vigente e já usada, para assinar a agenda.",
            "O envio de avisos ligado no ambiente (`AVISOS_AOS_CANDIDATOS`).",
        ),
        papeis=(f"Presidência ({PRESIDENCIA})", "Candidato (portal)"),
        proxima_acao=(
            "Presidência: configurar a agenda e resolver a falta que o simulador acusa, preencher, "
            "ajustar uma pessoa, conferir e publicar; depois, remarcar alguém."
        ),
        resultado_esperado=(
            "Agenda publicada, com documento e avisos; o horário na página pública e na área do "
            "candidato; a remarcação com um aviso só."
        ),
        dependencias=("Correio do ambiente para o aviso e para o código de acesso do candidato.",),
        montar=montar_c20,
        validade_dias=INICIO_DA_ENTREVISTA_DO_C20,
        limitacoes=(
            "A inclusão e o cancelamento depois da publicação pedem alguém que passe a participar "
            "ou deixe de participar, e todos os vinte já participam: ficam na suíte (167, US5).",
        ),
    ),
    Cenario(
        codigo="C21",
        nome="Sorteio impedido pela data da extração",
        objetivo=(
            "Reconhecer uma providência impedida, saber quem a resolve e desfazer o impedimento "
            "por Retificação."
        ),
        tipo_de_selecao=_CURSO,
        metodo="Sorteio (Fonte de demonstração que publica só a data, como a Loteria Federal)",
        estado_inicial=(
            "Edital de sorteio PUBLICADO, 10 inscrições (3 na cota PPP); uma Retificação encerrou "
            "as inscrições hoje e antecipou a extração para hoje às 20h05; nenhuma relação "
            "congelada."
        ),
        precondicoes=(
            "A fonte publica só a data: a extração vale desde 00h00 do dia, e a relação só se "
            "congela depois do fim das inscrições — o caso do Edital 72/2026.",
            "Comissão constituída.",
        ),
        papeis=(
            f"Presidência ({PRESIDENCIA})",
            *_EQUIPE_DA_PUBLICACAO,
        ),
        proxima_acao=(
            "Presidência: ler em Impedidas quem resolve; Elaborador: retificar a extração para um "
            "dia posterior; Homologador e Publicador: concluir; Presidência: congelar as duas "
            "relações."
        ),
        resultado_esperado=(
            'Retificação publicada; a linha sai de Impedidas e "Congelar a relação" passa a '
            "Requerem sua ação; relações congeladas, e a extração em Aguardando prazo."
        ),
        dependencias=("SORTEIO_FONTE_DE_DEMONSTRACAO=true no ambiente.",),
        montar=montar_c21,
        exige_fonte_de_demonstracao=True,
        limitacoes=(
            "Observar a extração retificada e sortear só a partir do dia dela: a fonte que "
            "publica só a data devolve o início do dia, e uma relação congelada no mesmo dia é "
            "recusada, como na Caixa.",
            "A Retificação de saída não aparece em Minhas atividades do Elaborador (decisão de "
            "18/12 da 196): ele a encontra no Centro de Controle do Edital.",
        ),
    ),
    Cenario(
        codigo="C22",
        nome="Resultado da verificação a publicar",
        objetivo=(
            "Encontrar, como Publicador, a publicação própria do resultado de uma Etapa e publicar "
            "o resultado preliminar."
        ),
        tipo_de_selecao=_SELECAO,
        metodo=(
            "A Etapa restrita do C18, com o resultado publicado em ato próprio: convocação, "
            "preliminar, recurso e definitivo no Cronograma"
        ),
        estado_inicial=(
            "4 inscritos na cota convocados pela agenda publicada e com desfecho: 3 confirmados, "
            "1 não confirmado; 1 inscrito só na ampla; nenhum resultado da Etapa publicado."
        ),
        precondicoes=(
            "A preliminar está prevista no Cronograma para o dia seguinte ao da carga.",
            "Uma autoridade vigente e já usada, para assinar o resultado.",
        ),
        papeis=(f"Publicador ({PUBLICACAO})", f"Presidência ({PRESIDENCIA})"),
        proxima_acao=(
            'Publicador: abrir Minhas atividades, seguir "Publicar o resultado preliminar", '
            "conferir a prévia e publicar."
        ),
        resultado_esperado=(
            "Resultado preliminar publicado, com documento e prazo de recurso; a linha do "
            'Publicador passa a "Aguardando prazo", com a data em que o definitivo fica '
            "disponível."
        ),
        dependencias=(),
        montar=montar_c22,
        validade_dias=1,
        limitacoes=(
            "A agenda aparece publicada no dia da carga, com a verificação marcada para a "
            "véspera: o gerador não volta no tempo, e o exercício é a publicação, não a agenda.",
        ),
    ),
    Cenario(
        codigo="C23",
        nome="Resultado da verificação no prazo de recurso",
        objetivo=(
            "Ler, como Publicador, uma publicação que ainda não pode ser feita, e até quando ela "
            "espera."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="O mesmo do C22",
        estado_inicial=(
            "O C22 com o resultado preliminar da Etapa já publicado; o prazo de recurso começa "
            "dois dias depois da carga e termina no quarto dia."
        ),
        precondicoes=("Nenhum recurso interposto.",),
        papeis=(f"Publicador ({PUBLICACAO})", f"Presidência ({PRESIDENCIA})", "Candidato (portal)"),
        proxima_acao=(
            'Publicador: ler em "Aguardando prazo" a data em que o definitivo fica disponível; '
            "candidato: ler o resultado preliminar no portal."
        ),
        resultado_esperado=(
            'Nada a publicar até o fim do prazo; depois dele, "Publicar o resultado definitivo" '
            'passa a "Requerem sua ação" do Publicador.'
        ),
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c23,
        validade_dias=4,
        limitacoes=(
            "A agenda aparece publicada no dia da carga, com a verificação marcada para a "
            "véspera, como no C22.",
        ),
    ),
    Cenario(
        codigo="C24",
        nome="Convocação com entrega pessoal",
        objetivo=(
            "Ler a convocação de quem entrega os documentos no local, e registrar o recebimento "
            "de quem compareceu."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial=(
            "3 convocados comunicados, com diploma e residência a entregar pessoalmente: 01 sem "
            "registro; 02 com tudo recebido; 03 com a residência a levar de novo."
        ),
        precondicoes=(
            "O Edital declara a entrega pessoal e o Evento dela, com o local.",
            "O registro do recebimento é opcional.",
        ),
        papeis=(f"Presidência ({PRESIDENCIA})", "Candidato (portal)"),
        proxima_acao=(
            "Candidatos 01, 02 e 03: ler a página da convocação; Presidência: registrar o "
            "recebimento do 01 e o que o 03 trouxe, e o aceite do 02."
        ),
        resultado_esperado=(
            "A página de cada um diz o que falta ou que está recebido; nenhum campo de envio."
        ),
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c24,
        validade_dias=30,
    ),
    Cenario(
        codigo="C25",
        nome="Convocação sem nada a fazer",
        objetivo=(
            "Ler a convocação de quem não precisa enviar nem levar nada, e registrar o aceite."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos)",
        estado_inicial="3 convocados comunicados; nenhum documento pedido na convocação.",
        precondicoes=(
            "O Edital declara que valem os documentos da inscrição, e que não há nada a fazer.",
        ),
        papeis=(f"Presidência ({PRESIDENCIA})", "Candidato (portal)"),
        proxima_acao=(
            "Candidato 01: ler a página da convocação; Presidência: registrar o aceite dos três."
        ),
        resultado_esperado="Três aceites; a página diz ao candidato que não falta nada dele.",
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c25,
        validade_dias=30,
    ),
    Cenario(
        codigo="C26",
        nome="Requerimento de Matrícula, da convocação ao setor",
        objetivo=(
            "Acompanhar o Requerimento de Matrícula: a pessoa convocada preenche, a presidência "
            "confere e aceita, e o setor da formalização o recebe."
        ),
        tipo_de_selecao=_SELECAO,
        metodo="Notas (prova + títulos); convocação por publicação na página do GPS",
        estado_inicial=(
            "3 convocados pela página da seleção, com orientação da comissão: 01 com o "
            "Requerimento enviado, aceite e no quadro do setor; 02 com o Requerimento enviado e o "
            "comprovante devolvido como pendente; 03 sem nada enviado."
        ),
        precondicoes=(
            "O Edital pede o Requerimento na convocação, e um comprovante só a quem está na "
            "condição publicada.",
            f"{FORMALIZACAO} com o papel Formalização e designada; a definição leva o "
            "Requerimento.",
        ),
        papeis=(
            "Candidato (portal)",
            f"Presidência ({PRESIDENCIA})",
            f"Formalização ({FORMALIZACAO})",
        ),
        proxima_acao=(
            "Candidata 03: preencher e enviar o Requerimento; candidato 02: corrigir o "
            "comprovante; Presidência: conferir e registrar os aceites; Formalização: ver o "
            "quadro e exportar."
        ),
        resultado_esperado=(
            "Três aceites, e as três pessoas no quadro do setor, cada uma com o Requerimento."
        ),
        dependencias=("Correio do ambiente para o código de acesso do candidato.",),
        montar=montar_c26,
        validade_dias=30,
        provisiona_formalizacao=True,
    ),
)

POR_CODIGO = {cenario.codigo: cenario for cenario in CENARIOS}

"""O cenário da 017: um marco classificatório com ato **emitido e vigente**, pronto para publicar.

Fica aqui, e não dentro de um arquivo de teste, porque cinco jornadas partem do mesmo ponto — um
`AtoDeOrdenacao` sobre inscrições consolidadas — e repetir a montagem faria cada uma divergir da
outra com o tempo.

**A montagem percorre o caminho normal**, e não `INSERT` cru: publicar afere publicabilidade
reproduzindo o estado classificatório, e um ato semeado por fora não teria universo com que
comparar. É o mesmo motivo por que `tests/fixtures/publicacao.py` publica pelo canal
administrativo em vez de criar a linha.
"""

from contextlib import nullcontext

from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.emissao import (
    assinatura_da_proposta,
    emitir_ordem,
)
from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.resultados.application.consolidacao import consolidar
from tests.conftest import ator_institucional
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.candidato import NASCIMENTO_PADRAO
from tests.fixtures.comissao import alocar_em, constituir, inscrever, rascunho_com_etapas
from tests.fixtures.edital import (
    NAO_CABE_RECURSO,
    SEM_RESPOSTA,
    corte_que_nao_governa,
    identificador,
    publicando_em_silencio,
)
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.publicacao import publish_original

# Os marcos classificatórios dos cenários, derivados do `seed` como Perfil e Etapa: o
# identificador do marco é publicado e **único no escopo**, e dois Editais do mesmo teste com o
# mesmo marco fazem o rascunho ser recusado por `identifier_belongs_to_another_edital`.
MARCO_BASE = 471
MARCO_INTERMEDIARIO_BASE = 472
# Uma modalidade declarada, para que a coluna da lista tenha rótulo institucional a resolver: sem
# ela a projeção sairia com modalidade vazia, e a correspondência entre página e documento seria
# afirmada sobre um campo que ninguém preencheu (FR-064).
MODALIDADE_BASE = 473
MODALIDADE_NOME = "Ampla concorrência"


def modalidade_de(seed=0):
    return identificador(MODALIDADE_BASE, seed)


def marco_de(seed=0):
    return identificador(MARCO_BASE, seed)


def marco_intermediario_de(seed=0):
    """O segundo marco, para o cenário dos dois blocos na Área do Candidato (SC-022).

    `code` decide a ordem normativa, e é por isso que o intermediário é `A-INTERMEDIARIO` e o
    final é `Z-FINAL`: publicá-los fora de ordem é o que o teste precisa exercer.
    """
    return identificador(MARCO_INTERMEDIARIO_BASE, seed)


PUBLICADORA = "paula.publicadora"


def ator_publicador(subject=PUBLICADORA):
    return ator_institucional(subject, "resultado:publicar")


def rascunho_com_marco(
    seed=0,
    *,
    com_intermediario=False,
    criterios=None,
    regra_da_etapa=None,
    janela_recursal=None,
    regra_de_corte=None,
    etapa_do_desempate=None,
):
    """O rascunho da 015: duas Etapas, a segunda enumerada por um marco classificatório.

    `etapa_do_desempate` entrou com a `114`: o identificador de uma terceira Etapa, a Entrevista,
    classificatória e **não** enumerada pelo marco — a que um critério compara sem que ela entre na
    nota final. Sem ele, o rascunho é o de sempre.

    `janela_recursal` entrou com a `036`, e é declarada **no rascunho** de propósito: a alternativa
    que a `018` usa — reescrever o conteúdo publicado com o gatilho desligado — existe para
    exercitar norma publicada há dez dias, e aqui não é disso que se trata. Declarar antes de
    publicar é o caminho normal, e ele não desliga garantia nenhuma.
    """
    rascunho = rascunho_com_etapas(seed, avaliacoes=1, maxima="100.0000", minima="60.0000")
    primeira, segunda = rascunho["stages"][:2]
    segunda["weight"] = "1.0000"
    primeira["weight"] = "1.0000"
    if etapa_do_desempate is not None:
        # Copiada da segunda **antes** da regra da Etapa do marco: a Entrevista não elimina, para
        # que a nota dela só desempate.
        rascunho["stages"].append(
            {**segunda, "id": etapa_do_desempate, "name": "Entrevista", "order": 3}
        )
    # A regra da Etapa do marco, quando o teste precisa de uma: nota mínima e caráter eliminatório
    # são o que separa "habilitada" de "eliminada", e sem elas o cenário só produz habilitação —
    # o que tornaria vazio qualquer teste sobre a consequência derivada.
    if regra_da_etapa:
        segunda.update(regra_da_etapa)
    marcos = [
        {
            "id": marco_de(seed),
            "code": "Z-FINAL",
            "name": "Classificação final",
            # A forma da ordem, declarada e não inferida (030, FR-413): a publicação a exige de
            # todo marco, e a inferência pela presença do método deixou de ser suficiente.
            "orderProduction": "POR_PONTUACAO",
            "stages": [segunda["id"]],
            "operation": "SOMA_PONDERADA",
            "normalization": "NENHUMA",
            "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
            "tiebreakers": criterios or [],
            # O marco final corta sem governar Etapa (046, `FR-752`): sem ele, o Perfil não
            # convocaria ninguém e não seria publicado. O intermediário continua sem corte — é o
            # Cenário D, o marco que legitimamente não corta num Perfil que corta.
            "cutRule": regra_de_corte or corte_que_nao_governa(),
        }
    ]
    # **Todo marco responde se cabe recurso** (209, FR-11310): o que cala não publica. O padrão é
    # "não cabe", que deixa o definitivo sair sem esperar prazo; o cenário que interpõe pelo
    # comando passa `cabe_recurso()`.
    #
    # `SEM_RESPOSTA` deixa o marco calado, como o acervo de homologação anterior à `209`; quem o
    # publica é `montar_marco`, com a recusa fora do caminho.
    if janela_recursal is SEM_RESPOSTA:
        pass
    elif janela_recursal is not None:
        marcos[0]["appealWindow"] = janela_recursal
    else:
        marcos[0]["appealWindow"] = dict(NAO_CABE_RECURSO)
    if com_intermediario:
        # O marco intermediário enumera a primeira Etapa, e o Edital só publica marco sobre Etapa
        # **classificatória** — enumerar uma que ele não publicou assim é recusa de validação, e
        # com razão: um marco sobre Etapa não classificatória ordenaria por um número que o Edital
        # não declarou servir para ordenar.
        primeira["classificatory"] = True
        marcos.insert(
            0,
            {
                "id": marco_intermediario_de(seed),
                "code": "A-INTERMEDIARIO",
                "name": "Classificação da análise documental",
                "orderProduction": "POR_PONTUACAO",
                "stages": [primeira["id"]],
                "operation": "SOMA_PONDERADA",
                "normalization": "NENHUMA",
                "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                "tiebreakers": [],
                # A mesma resposta do final: o cenário que recorre na primeira Etapa ataca o
                # resultado que **este** marco divulga.
                **(
                    {"appealWindow": dict(marcos[0]["appealWindow"])}
                    if "appealWindow" in marcos[0]
                    else {}
                ),
            },
        )
    rascunho["profiles"][0]["classificationMilestones"] = marcos
    rascunho["profiles"][0]["competitionModalities"] = [
        {"id": modalidade_de(seed), "code": "AC", "name": MODALIDADE_NOME, "vacancies": 1}
    ]
    # **Dizer qual delas é a ampla concorrência** (027, FR-317). Sem isto, a Modalidade chamada
    # "Ampla concorrência" conta como lista reservada — o sistema não a reconhece pelo nome, e a
    # `025` recusou por escrito identificá-la assim —, e o Perfil fica sem a linha geral que a
    # publicação passou a exigir. Declarar é o que faz a derivação escrever a linha sozinha.
    rascunho["profiles"][0]["generalCompetitionModalityId"] = modalidade_de(seed)
    return rascunho


def montar_marco(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    seed=0,
    codigo="0171",
    com_intermediario=False,
    criterios=None,
    fatos=None,
    regra_da_etapa=None,
    janela_recursal=None,
    regra_de_corte=None,
    etapa_do_desempate=None,
    ajustar=None,
):
    """Edital publicado, comissão constituída e banca alocada nas duas Etapas.

    `ajustar` entrou com a `146`: recebe o rascunho antes da publicação, para o cenário que precisa
    de algo que as opções acima não declaram — o barema da Etapa do marco, com os seus documentos.

    `regra_de_corte` entrou com a `094`: a equivalência da prévia corta pelo caminho oficial, e
    `calcular_corte` lê a regra do conteúdo publicado — trocá-la depois exigiria Retificação.
    """
    rascunho = rascunho_com_marco(
        seed,
        com_intermediario=com_intermediario,
        criterios=criterios,
        regra_da_etapa=regra_da_etapa,
        janela_recursal=janela_recursal,
        regra_de_corte=regra_de_corte,
        etapa_do_desempate=etapa_do_desempate,
    )
    if fatos is not None:
        rascunho["profiles"][0]["declaredFacts"] = fatos
    if ajustar is not None:
        ajustar(rascunho)
    with publicando_em_silencio() if janela_recursal is SEM_RESPOSTA else nullcontext():
        edital = publish_original(
            api_client,
            {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"mvp-test-key-{seed:04d}"},
            {
                **process_payload,
                "institutionalCode": f"PS-2026-{codigo}",
                "title": f"Processo {codigo}",
                "firstEdital": {
                    **process_payload["firstEdital"],
                    "number": codigo,
                    "title": f"Edital {codigo}",
                },
            },
            draft=rascunho,
        )
    membros = constituir(
        gestor,
        edital.processo,
        [("maria", Funcao.PRESIDENTE), ("joao", Funcao.MEMBRO)],
        prefixo=f"divulgacao-{seed}",
    )
    primeira = identificador(410, seed)
    segunda = identificador(411, seed)
    for etapa in (primeira, segunda, *([etapa_do_desempate] if etapa_do_desempate else [])):
        alocar_em(
            gestor,
            edital.processo,
            membros["joao"],
            edital,
            etapa,
            chave=f"aloc-017-{seed}-{etapa}",
        )
    return {
        "edital": edital,
        "processo": edital.processo,
        "membros": membros,
        "etapa": segunda,
        "primeira": primeira,
        "segunda": segunda,
        "marco": marco_de(seed),
        "marco_intermediario": marco_intermediario_de(seed),
        "perfil": identificador(401, seed),
        "modalidade": modalidade_de(seed),
    }


def pontuar(
    cenario,
    gestor,
    pontuacoes,
    *,
    primeiro=701,
    etapa=None,
    sufixo="a",
    parecer=None,
    documentos=(),
):
    """Inscrições submetidas, distribuídas, concluídas e consolidadas na Etapa do marco.

    `pontuacoes` é a lista de notas: uma inscrição por nota, na ordem. `None` deixa a inscrição
    **sem Resultado** — é o que produz alguém considerado e sem posição, que é a linha que separa
    a projeção pública da individual (FR-017).

    `parecer` e `documentos` entraram com a `036`, e as duas são passagem e não comportamento novo:
    o parecer vai para `concluir_como`, e os documentos para `inscrever`. Sem elas, um teste que
    precise do **texto** que o avaliador escreveu, ou de um documento apresentado, teria de gravar
    por fora — e documento de inscrição enviada não é criado, de modo que "por fora" significaria
    contornar a guarda da `009` em vez de percorrer o caminho que o produto tem.
    """
    alvo = etapa or cenario["etapa"]
    anterior = cenario["etapa"]
    cenario["etapa"] = alvo
    inscricoes = inscrever(
        cenario["edital"],
        len(pontuacoes),
        primeiro=primeiro,
        perfil=cenario["perfil"],
        documentos=documentos,
        # A modalidade é escolhida na inscrição, e o cenário a declara para todas: é o que dá à
        # projeção um rótulo institucional a resolver em vez de uma coluna vazia.
        modalidades=cenario["modalidade"],
    )
    avaliar(
        cenario,
        gestor,
        [
            (inscricao, nota)
            for inscricao, nota in zip(inscricoes, pontuacoes, strict=True)
            if nota is not None
        ],
        etapa=alvo,
        sufixo=sufixo,
        parecer=parecer,
    )
    cenario["etapa"] = anterior
    return inscricoes


def avaliar(cenario, gestor, notas, *, etapa, sufixo, parecer=None):
    """Distribui, conclui e consolida `notas` — `[(inscricao, nota)]` — na `etapa` (128).

    Saiu de dentro de `pontuar` para servir também às inscrições **que já existem**: a ordem sem
    nenhum Resultado passou a ser recusada (128), e o cenário que emitia a ordem de um marco cuja
    Etapa ninguém avaliou precisa avaliar alguém dela, e não inscrever gente nova — gente nova não
    participaria da Etapa que vem depois de uma habilitação.
    """
    if not notas:
        return
    anterior = cenario["etapa"]
    cenario["etapa"] = etapa
    avaliadas = [inscricao for inscricao, _ in notas]
    distribuir_para(cenario, gestor, ["joao"], avaliadas, chave=f"lote-017-{sufixo}")
    for inscricao, nota in notas:
        concluir_como(
            cenario,
            "joao",
            inscricao,
            pontuacao=nota,
            **({"parecer": parecer} if parecer is not None else {}),
        )
    consolidar(
        actor=gestor,
        processo_id=cenario["edital"].processo_id,
        edital_id=cenario["edital"].id,
        etapa_id=etapa,
        inscricao_ids=[item.id for item in avaliadas],
        idempotency_key=f"consolidar-017-{sufixo}",
        correlation_id="fixture",
    )
    cenario["etapa"] = anterior


def emitir(cenario, gestor, *, marco=None, chave="emitir-017", motivo="", decisoes=()):
    """Emite o ato do marco pelo command, conferindo a assinatura como a tela faz.

    `decisoes` são as providências a jusante que o ato executa (018, FR-089): a citação nasce com o
    ato, na mesma transação, e é ela — depois de publicada — que prova o cumprimento.
    """
    marco_id = marco or cenario["marco"]
    proposta = calcular_ordem(
        edital=cenario["edital"], perfil_id=cenario["perfil"], marco_id=marco_id
    )
    vigente = AtoDeOrdenacao.objects.filter(
        edital=cenario["edital"], marco_id=marco_id, sucessores__isnull=True
    ).first()
    emitir_ordem(
        actor=gestor,
        processo_id=cenario["edital"].processo_id,
        edital_id=cenario["edital"].id,
        perfil_id=cenario["perfil"],
        marco_id=marco_id,
        idempotency_key=chave,
        correlation_id="fixture",
        confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=vigente),
        motivo=motivo or ("Correção da ordem." if vigente is not None else ""),
        decisoes=decisoes,
    )
    return AtoDeOrdenacao.objects.filter(
        edital=cenario["edital"], marco_id=marco_id, sucessores__isnull=True
    ).get()


def montar_ato_publicavel(
    gestor,
    api_client,
    manager_headers,
    process_payload,
    *,
    seed=0,
    codigo="0171",
    pontuacoes=("90.0000", "70.0000"),
    primeiro=701,
    com_intermediario=False,
    criterios=None,
):
    """O ponto de partida de quase todo teste da feature: ato emitido e vigente.

    Devolve o cenário acrescido de `inscricoes` e `ato` — e, com `pontuacoes` contendo `None`,
    também de quem foi considerado e não recebeu posição.
    """
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=seed,
        codigo=codigo,
        com_intermediario=com_intermediario,
        criterios=criterios,
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, list(pontuacoes), primeiro=primeiro, sufixo=str(seed)
    )
    cenario["ato"] = emitir(cenario, gestor, chave=f"emitir-017-{seed}")
    return cenario


def publicar_o_ato(
    cenario,
    ator=None,
    *,
    natureza="PRELIMINAR",
    autoridade=str(AUTORIDADE_DO_RESULTADO),
    chave="publicar-017",
    ato=None,
    declaracao=None,
):
    """Publica pelo command, recalculando a assinatura da prévia como a tela faz.

    **A declaração de encerramento do prazo deixou de existir** (209, FR-11330): a fixture a
    fornecia por padrão na definitiva, e hoje só a transporta quando o teste a passa — para
    conferir que o comando a recusa.
    """
    from processo_seletivo.divulgacao.application.publicar import (
        assinatura_da_previa,
        publicar_resultado,
    )
    from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
    from processo_seletivo.divulgacao.domain.conteudo import compor

    alvo = ato or cenario["ato"]
    projecao = compor(alvo)
    anterior = vigente_do_marco(edital=cenario["edital"], marco_id=alvo.marco_id)
    return publicar_resultado(
        actor=ator or ator_publicador(),
        processo_id=cenario["edital"].processo_id,
        edital_id=cenario["edital"].id,
        marco_id=alvo.marco_id,
        ato_id=alvo.id,
        natureza=natureza,
        autoridade=autoridade,
        confirmacao_da_previa=assinatura_da_previa(
            ato=alvo, publicacao_anterior=anterior, projecao=projecao
        ),
        idempotency_key=chave,
        correlation_id="fixture",
        declaracao_de_encerramento=declaracao or "",
    )


def entrar_como_titular(client, inscricao):
    """Deixa a sessão do portal identificada como a titular **daquela** inscrição.

    As inscrições do cenário nascem com `identity_subject` próprio, e não com o de Maria ou João:
    é o que permite exercitar a Área da pessoa certa e, no teste de isolamento, a de outra.
    """
    from django.utils import timezone

    from processo_seletivo.identidade.models import CandidateIdentity
    from processo_seletivo.portal import identidade as identidade_do_candidato

    registro, _ = CandidateIdentity.objects.get_or_create(
        subject=inscricao.identity_subject,
        defaults={
            "nome_civil": inscricao.nome,
            "cpf_normalizado": inscricao.cpf_normalizado,
            "data_nascimento": inscricao.data_nascimento or NASCIMENTO_PADRAO,
            "created_at": timezone.now(),
        },
    )
    sessao = client.session
    sessao[identidade_do_candidato.CHAVE_SESSAO] = str(registro.pk)
    sessao.save()
    return registro


def envelhecer_a_publicacao(publicacao, dias):
    """Empurra a divulgação para o passado, para que o prazo de recurso feche sem esperar o relógio.

    **Não é contorno da garantia**: a publicação é append-only, e o gatilho é desligado só pelo
    tempo desta escrita. É o único jeito de exercitar hoje o efeito de um resultado divulgado há
    dez dias. Desde a `209` só se recorre com prazo aberto (FR-11321), de modo que o cenário que
    recorre e depois publica o definitivo precisa do prazo vencido entre uma coisa e outra — antes,
    o marco calava e a declaração de encerramento resolvia.
    """
    from datetime import timedelta

    from django.db import connection
    from django.utils import timezone

    tabela, gatilho = "divulgacao_publicacaoresultado", "publicacao_resultado_append_only"
    with connection.cursor() as cursor:
        # Dentro de uma transação — o caso que não é `transaction=True` —, as chaves estrangeiras
        # adiadas ainda estão pendentes, e o `ALTER TABLE` é recusado enquanto estiverem.
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        cursor.execute(f"ALTER TABLE {tabela} DISABLE TRIGGER {gatilho}")
        cursor.execute(
            f"UPDATE {tabela} SET publicado_em = %s WHERE id = %s",
            [timezone.now() - timedelta(days=dias), publicacao.pk],
        )
        cursor.execute(f"ALTER TABLE {tabela} ENABLE TRIGGER {gatilho}")
    publicacao.refresh_from_db()
    return publicacao


def recuar_o_recurso(recurso, dias):
    """Leva a peça para o passado junto com a divulgação que ela ataca.

    Par de `envelhecer_a_publicacao`: a peça grava o instante da interposição e os dois do prazo, e
    um cenário em que só a divulgação recuasse diria que alguém recorreu dez dias depois de o prazo
    fechar. Com as duas escritas, a história é a de um certame de verdade — divulgado, recorrido
    dentro do prazo, e o prazo já vencido quando o teste começa.
    """
    from datetime import timedelta

    from django.db import connection

    recuo = timedelta(days=dias)
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        cursor.execute("ALTER TABLE recursos_recurso DISABLE TRIGGER recurso_append_only")
        cursor.execute(
            "UPDATE recursos_recurso SET interposto_em = interposto_em - %s, "
            "janela_abriu_em = janela_abriu_em - %s, janela_fecha_em = janela_fecha_em - %s "
            "WHERE id = %s",
            [recuo, recuo, recuo, recurso.pk],
        )
        cursor.execute("ALTER TABLE recursos_recurso ENABLE TRIGGER recurso_append_only")
    recurso.refresh_from_db()
    return recurso

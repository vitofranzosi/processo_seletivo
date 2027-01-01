"""Emite a apuração de ocupação como ato imutável, e a sucede quando já há uma (016, `D-008`).

**Tudo o que é autoridade, idempotência e trilha vem de onde já vinha**: o mesmo
`comando_de_comissao` que a emissão da ordem e a do corte percorrem, e a mesma permissão. Uma
capacidade nova aqui inventaria autoridade que nenhum Edital distingue — é a decisão que a `014` já
tomou, e esta feature a herda.

**Esta feature não seleciona ninguém.** Ela lê a faixa que o corte vigente produziu e o Resultado
que a `013` consolidou, e conta. Quem escolhe é a `014`; quem convoca é a `019`.
"""

from types import SimpleNamespace
from uuid import uuid4

from django.utils import timezone

import processo_seletivo.classificacao.application.marco_intermediario as marco_intermediario
from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.classificacao.application.corte import linha_do_quadro
from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.comissoes.application import comando_de_comissao
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.ocupacao.application import efeitos as efeitos_de_ocupacao
from processo_seletivo.ocupacao.application import movimento as movimento_de_vaga
from processo_seletivo.ocupacao.application import pendencias, selectors
from processo_seletivo.ocupacao.domain import acrescimo as conta_do_acrescimo
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain import nomes, reversao
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError

APURAR = "OCUPACAO_APURAR"
# A mesma permissão da ordem e do corte. A autoridade é consumida, não inventada.
ATO = "classificacao:emitir"


def emitir_apuracao(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    marco_id,
    idempotency_key,
    correlation_id,
    lista_id=None,
    motivo="",
):
    """Apura o recorte e grava o ato. Havendo apuração vigente, cria a sucessora sem tocar nela."""
    payload = {
        "edital": str(edital_id),
        "perfil": str(perfil_id),
        "marco": str(marco_id),
        "lista": str(lista_id) if lista_id else "",
        "motivo": (motivo or "").strip(),
    }
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO,
        payload=payload,
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        edital = _edital_do_processo(ctx.processo, edital_id)
        from processo_seletivo.coincidencias.application.divergencias import OCUPACAO
        from processo_seletivo.coincidencias.application.participacao import aferir_e_exigir

        aferir_e_exigir(
            edital=edital,
            instante=ctx.now,
            operacao="apurar a ocupação",
            perfil_ids=[perfil_id],
            ator=actor,
            cadeia=OCUPACAO,
            corrige_cadeia=True,
        )
        apuracao, movimento = _apurar(
            actor=actor,
            edital=edital,
            perfil=identificador(perfil_id),
            marco=identificador(marco_id),
            lista=identificador(lista_id) if lista_id else None,
            motivo=motivo,
            now=ctx.now,
        )
        return _concluir(ctx, apuracao, actor, correlation_id, idempotency_key, movimento=movimento)


def emitir_sucessora_por_efeito(
    *, actor, permissao, edital, perfil_id, marco_id, lista_id, motivo, now, correlation_id
):
    """Emite a apuração sucessora **dentro** da transação de quem chama, sem mover vaga (050).

    **É a mesma apuração que a tela emite**, pela mesma conta, com o mesmo autor de quem praticou o
    ato que a pediu e com o motivo que ele declarou. O que muda é que ela não abre transação nem
    trava o Processo: quem chama já os tem, e a idempotência é a do ato que a pediu.

    **Devolve `None` quando a conta moveria vaga** pela reversão declarada — desde a `155`, só a por
    saldo (FR-6315) —, e nada é gravado. As recusas da emissão (`ordem_nao_vigente`,
    `sem_quadro_publicado`, empate na fronteira) sobem como sobem na tela, e quem chama decide o que
    fazer com elas.

    O nome não cita convocação, e é de propósito: esta feature não conhece esse fato (`UX-034`). Ela
    sabe que um efeito entrou pela porta e que alguém pediu o número seguinte.
    """
    apuracao, _ = _apurar(
        actor=actor,
        edital=edital,
        perfil=perfil_id,
        marco=marco_id,
        lista=lista_id,
        motivo=motivo,
        now=now,
        movimento_admitido=False,
    )
    if apuracao is None:
        return None
    auditar(
        actor=actor,
        permissao=permissao,
        operation=APURAR,
        aggregate=apuracao,
        now=now,
        correlation_id=correlation_id,
        reason=_razao(apuracao),
    )
    return _declarado(apuracao)


def conferir_apuracao(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """A conta que a emissão faria agora, **sem gravar** — ou a recusa que ela daria (265).

    Lida pela conferência do gesto, pela tela da ocupação e pelo andamento: a mesma função do
    comando, para que nenhum ofereça o que ele recusa. `cede` é quantas vagas passariam à ampla.
    """
    from processo_seletivo.coincidencias.application.divergencias import OCUPACAO
    from processo_seletivo.coincidencias.application.participacao import aferir_e_exigir

    aferir_e_exigir(
        edital=edital,
        instante=at or timezone.now(),
        operacao="apurar a ocupação",
        perfil_ids=[perfil_id],
        cadeia=OCUPACAO,
        corrige_cadeia=True,
    )
    return _calcular(
        edital=edital,
        perfil=perfil_id,
        marco=marco_id,
        lista=lista_id,
        motivo=None,
        now=at or timezone.now(),
    )


def _calcular(*, edital, perfil, marco, lista, motivo, now, movimento_admitido=True):
    """A conta da apuração e as recusas dela, sem gravar. `None` quando moveria vaga sem poder.

    **Uma conta só, para os dois caminhos** (050, `D-005`): a emissão pela tela da ocupação e a
    sucessora que o desfecho de convocação produz. Duas contas divergiriam na primeira regra nova —
    e a pergunta "quantas vagas faltam" tem de continuar tendo uma resposta só. `motivo` nulo é a
    conferência, que não o pede.
    """
    # **As identidades num tipo só, na entrada** (revisão de 27/12/2026). O desfecho na ampla pede a
    # apuração das outras listas com o identificador do conteúdo publicado, que é texto; as
    # destinações se somam por lista em `UUID`, e a cota perdia a vaga destinada da janela sem erro
    # nenhum: a última habilitada deixava de ser titular.
    perfil, marco = identificador(perfil), identificador(marco)
    lista = identificador(lista) if lista else None

    # **A ordem tem de ser a vigente** (`FR-243`): apurar sobre ordem sucedida contaria
    # ocupação de uma ordem que o próprio sistema já sabe estar para trás.
    ato = ato_vigente(edital=edital, marco_id=marco, lista_id=lista)
    if ato is None:
        raise DomainError(
            "ordem_nao_vigente",
            "Este recorte não tem ordem vigente: não há ocupação a apurar.",
            409,
        )

    versao = effective_version(edital_id=edital.id, at=now)
    # **O marco intermediário não apura** (133, FR-4532, R1 do usuário). Ele decidiu quem foi à
    # Etapa que outro marco lê, e apurar ali designava "titulares" de uma classificação que não é a
    # das vagas — no estudo de 07/11, a convocação que vinha depois chamava quem já tinha desistido.
    # Aqui, porque esta é a conta única da tela, do gesto da condução e do efeito de desfecho.
    marco_intermediario.recusar(versao.content, perfil, marco)
    linha = linha_do_quadro(versao.content, perfil_id=perfil, lista_id=lista)
    if linha is None:
        # **Ausência de quadro não é zero** (`FR-242`, `UX-032`). Edital publicado antes do
        # degrau 12 não declarou quantidade nenhuma, e apurar ali afirmaria o que ele não disse.
        raise DomainError(
            "sem_quadro_publicado",
            "Este Edital não publicou quadro de vagas para este recorte: não há quantidade "
            "declarada a apurar. A quantidade é declarada por Retificação do Perfil, "
            "acrescentando a linha deste recorte ao quadro de vagas.",
            409,
        )

    vigente = selectors.apuracao_vigente(
        edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista
    )
    if vigente and motivo is not None and not motivo.strip():
        raise DomainError(
            "motivo_da_sucessao_obrigatorio",
            "Declare o motivo da sucessão da apuração vigente.",
            422,
            campo="motivo",
        )

    progrediram, corte, empates = selectors.progrediram_em_ordem(
        edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista
    )
    etapa = corte.etapa_governada_id if corte is not None else None
    habilitadas = selectors.habilitadas_pelo_corte(
        edital=edital, corte=corte, progrediram=progrediram
    )
    # **Os efeitos que a `019` registrou, congelados como os movimentos já são** (`FR-244`).
    # Reproduzir esta apuração é reler **estes** ids, e não os efeitos de hoje: sem o
    # congelamento, uma apuração antiga relida devolveria o número que o mundo virou depois.
    efeitos = efeitos_de_ocupacao.efeitos_do_recorte(
        edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista
    )

    movimentos = selectors._movimentos_que_alcancam(
        edital=edital, perfil=perfil, marco=marco, lista=lista
    )
    # **As vagas acrescidas depois da publicação, congeladas como os movimentos** (097, `T-002`).
    # O recorte é o exato; o saldo vai à conta, e os ids ao universo, para que a apuração antiga
    # relida devolva o número dela (`SC-922`).
    acrescimos = selectors.acrescimos_do_recorte(
        edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista
    )
    # **As vagas declaradas não preenchidas, congeladas como os acréscimos** (155, R-002). Saem do
    # "a ocupar" e não das efetivas; os ids vão ao universo, para que reproduzir seja reler estas
    # (FR-6342).
    nao_preenchidas_lidas = selectors.nao_preenchidas_do_recorte(
        edital=edital, perfil_id=perfil, marco_id=marco, lista_id=lista
    )
    nao_preenchidas = calculo.saldo_das_nao_preenchidas(
        (n.especie, n.quantidade) for n in nao_preenchidas_lidas
    )
    lidos = [
        (m.especie, calculo.mesma_lista(m.destino_lista_id, lista), m.quantidade)
        for m in movimentos
    ]
    # **A concorrência concomitante é exclusão, e não transferência** (`FR-252`). Num recorte
    # reservado, quem já ocupou pela ampla não é computado aqui — item 8.9 do 28/2026, que diz
    # "não constarão na lista de classificados como autodeclarados, abrindo vaga para o próximo
    # suplente autodeclarado". A vaga reservada **continua sendo da reserva**, e o que muda é
    # que ele não a ocupou.
    # **E os acréscimos da ampla que essa conta leu, congelados** (184, T-006): a reservada fica
    # obsoleta quando a ampla recebe vaga depois dela, e a reprodução sabe o que ela considerou.
    # **E os movimentos da ampla, pela mesma razão** (155): a vaga que outra cota mandou para lá
    # muda quem ocupa por ela.
    movimentos_da_ampla = (
        selectors._movimentos_que_alcancam(edital=edital, perfil=perfil, marco=marco, lista=None)
        if lista is not None
        else []
    )
    acrescimos_da_ampla = (
        selectors.acrescimos_da_ampla(edital=edital, perfil_id=perfil, marco_id=marco)
        if lista is not None
        else []
    )
    # **E os efeitos da ampla, congelados pela mesma razão** (achado da revisão da 184): o aceite e
    # a desistência na ampla mudam quem ocupa por ela, e a reservada fica obsoleta pelo efeito que
    # não leu.
    efeitos_da_ampla = (
        efeitos_de_ocupacao.efeitos_do_recorte(
            edital=edital, perfil_id=perfil, marco_id=marco, lista_id=None
        )
        if lista is not None
        else []
    )
    ocupantes_da_ampla = set()
    if lista is not None:
        ocupantes_da_ampla, empate = selectors.quem_ocupa_a_ampla(
            disputam=progrediram,
            edital=edital,
            perfil_id=perfil,
            marco_id=marco,
            versao=versao,
            acrescimos=acrescimos_da_ampla,
            efeitos=efeitos_da_ampla,
        )
        if empate:
            # **O empate é na ampla, e trava a reservada de quem está nele** (265). A exceção subia
            # crua, e a tela respondia `500`.
            raise DomainError(nomes.EMPATE_NA_FRONTEIRA_DO_ALVO, empate, 409)
    # Aqui, e não no topo: `destinacao` importa este módulo, e a seta é dela para cá.
    from processo_seletivo.ocupacao.application import destinacao

    # Todo movimento do marco alcança a ampla: um dos dois é a lista inteira deles.
    do_marco = movimentos_da_ampla if lista is not None else movimentos
    destinacao.recusar_cota_alem_das_vagas(
        edital=edital,
        perfil_id=perfil,
        marco_id=marco,
        lista_id=lista,
        versao=versao,
        movimentos=do_marco,
    )
    cedidas_pelo_ato = destinacao.cedidas_pelo_ato(do_marco).get(lista, 0) if lista else 0
    # Congelado no universo, como os efeitos: a apuração antiga relida sabe quem ela deixou de fora.
    sairam = selectors.sairam_depois_de_entrar(
        edital=edital, corte=corte, efeitos_lidos=efeitos_de_ocupacao.efeitos_lidos_por(efeitos)
    )
    try:
        publicadas, efetivas, titulares, ocupantes = calculo.quem_ocupa(
            publicadas=_quantidade(linha),
            progrediram_em_ordem=progrediram,
            habilitadas=habilitadas,
            movimentos_lidos=lidos,
            ocupantes_da_ampla=ocupantes_da_ampla,
            efeitos_lidos=efeitos_de_ocupacao.efeitos_lidos_por(efeitos),
            empates_residuais=empates,
            acrescidas=conta_do_acrescimo.saldo((a.especie, a.quantidade) for a in acrescimos),
            cedidas_pelo_ato=cedidas_pelo_ato,
            sairam=sairam,
        )
    except calculo.EmpateNaFronteiraDoAlvo as erro:
        # **Recusar é o desfecho, e não escolher** (019, `R-002`). A mensagem nomeia a posição
        # e o tamanho do empate porque o caminho de saída existe e é da `015`: julgar o
        # desempate. Sem os dois números, quem lê não sabe quantos julgar.
        raise DomainError(erro.codigo, calculo.frase_do_empate(erro), 409) from erro

    # **O que passa das vagas é gravado, e não escondido pelo teto** (212, FR-11613). As ocupadas
    # param nas efetivas, que é o que a constraint admite; as pessoas a mais vão ao universo.
    ocupadas = min(len(ocupantes), max(efetivas, 0))
    alem = len(ocupantes) - ocupadas

    # **A cessão é calculada antes de a apuração existir, e o id do movimento nasce aqui.**
    # É o que permite a apuração citar o próprio movimento em `movimentosLidos` e nascer com a
    # `efetivas` líquida — sem isso ela nascia obsoleta pelo movimento que ela mesma causou.
    #
    # **A vaga declarada não preenchida não é cedida** (155, R-002). A declaração só existe na
    # reserva do Edital silente, mas uma Retificação posterior pode declarar a reversão: a vaga que
    # a comissão declarou não preenchida, com fundamento, continua declarada até o ato contrário, e
    # a reversão alcança só o que sobra. Cedê-la seria desfazer a declaração sem ato — o que a
    # `155` exclui (D-001) —, e deixá-la na conta faria a apuração passar das vagas.
    #
    # **Só o saldo ainda cede aqui** (155, FR-6315, R-010). Por esgotamento a apuração informa a
    # ocupação, e a vaga sem quem a ocupe vai à ampla pelo ato próprio da destinação
    # (`application/destinacao.py`), com conferência e fundamento. O ramo do saldo fica como estava
    # até a decisão do usuário sobre a condição dele (D-015).
    # **A reversão transcrita é a segunda fonte, e só quando o Perfil publicado não declara
    # nenhuma** (184, FR-8611, T-009): o texto do Edital a escreve, e a comissão a transcreveu com o
    # item citado junto da sequência. A publicada vence sempre.
    # Lida só na reservada, que é a única que cede: a ampla não paga a consulta.
    especie_da_reversao = _declaracao(versao.content, perfil_id=perfil) or (
        _transcrita(edital, perfil) if lista is not None else None
    )
    cede = (
        movimento_de_vaga.quantidade_que_a_cota_cede(
            especie=especie_da_reversao,
            efetivas=efetivas,
            ocupadas=ocupadas + nao_preenchidas,
            # O saldo não pergunta se há quem ocupar; quem perguntava era o esgotamento.
            ha_quem_ocupar=False,
        )
        if lista is not None and especie_da_reversao == nomes.REVERSAO_POR_SALDO
        else 0
    )
    if cede and not movimento_admitido:
        # **Nada é gravado**: a apuração que moveria vaga não nasce por este caminho. Quem a pediu
        # sem movimento recebe `None`, e a emissão com o movimento continua sendo o ato da tela.
        return None
    if cede:
        # **A cessão não tem volta** (225, FR-12768; 265): com alguém que ainda possa ocupar a
        # vaga, ela não é vaga não preenchida.
        pendencias.recusar_cessao(
            edital=edital,
            conteudo=versao.content,
            perfil_id=perfil,
            marco_id=marco,
            lista_id=lista,
            ato=ato,
            corte=corte,
            progrediram=progrediram,
            ocupantes_da_ampla=ocupantes_da_ampla,
        )
    # **A conta que passaria das vagas é recusada pelo nome** (155, R-002), e não pela constraint:
    # uma inclusão posterior à declaração de não preenchida faria a sucessora estourar
    # `ck_apuracao_ocupadas_no_limite` com `IntegrityError` — que nenhum *savepoint* de quem chama
    # trata como recusa. Nada é rebaixado em silêncio.
    conferir_limite(efetivas=efetivas - cede, ocupadas=ocupadas, nao_preenchidas=nao_preenchidas)
    return SimpleNamespace(
        ato=ato,
        versao=versao,
        linha=linha,
        vigente=vigente,
        corte=corte,
        etapa=etapa,
        efeitos=efeitos,
        movimentos=movimentos,
        acrescimos=acrescimos,
        nao_preenchidas_lidas=nao_preenchidas_lidas,
        nao_preenchidas=nao_preenchidas,
        movimentos_da_ampla=movimentos_da_ampla,
        acrescimos_da_ampla=acrescimos_da_ampla,
        efeitos_da_ampla=efeitos_da_ampla,
        cedidas_pelo_ato=cedidas_pelo_ato,
        sairam=sairam,
        publicadas=publicadas,
        efetivas=efetivas,
        ocupadas=ocupadas,
        alem=alem,
        especie_da_reversao=especie_da_reversao,
        cede=cede,
        # Quem, e não só quantos: a conferência mostra as pessoas e assina o que mostrou (277).
        lista=lista,
        progrediram=progrediram,
        habilitadas=habilitadas,
        ocupantes_da_ampla=ocupantes_da_ampla,
        titulares=titulares,
        ocupantes=ocupantes,
    )


def _apurar(*, actor, edital, perfil, marco, lista, motivo, now, movimento_admitido=True):
    """O cálculo e a gravação da apuração, dentro da transação de quem chama.

    Com `movimento_admitido=False`, a apuração que cederia vaga pela reversão **não é gravada**, e a
    função devolve `(None, None)`. Mover quantidade entre recortes é ato que alguém pratica nesta
    tela, e não efeito colateral de outro ato.
    """
    conta = _calcular(
        edital=edital,
        perfil=perfil,
        marco=marco,
        lista=lista,
        motivo=motivo or "",
        now=now,
        movimento_admitido=movimento_admitido,
    )
    if conta is None:
        return None, None
    perfil, marco = identificador(perfil), identificador(marco)
    lista = identificador(lista) if lista else None
    identidade_do_movimento = uuid4() if conta.cede else None
    apuracao = ApuracaoDeOcupacao(
        edital=edital,
        perfil_id=perfil,
        marco_id=marco,
        lista_id=lista,
        ato=conta.ato,
        corte=conta.corte,
        versao=conta.versao,
        apuracao_anterior=conta.vigente,
        motivo_da_sucessao=(motivo or "").strip(),
        publicadas=conta.publicadas,
        efetivas=conta.efetivas - conta.cede,
        ocupadas=conta.ocupadas,
        nao_preenchidas=conta.nao_preenchidas,
        linha_do_quadro_id=conta.linha.get("id"),
        universo={
            "rowId": str(conta.linha.get("id")) if conta.linha.get("id") else None,
            "immediateVacancies": conta.publicadas,
            "vacancyReversion": conta.especie_da_reversao,
            "governedStage": str(conta.etapa) if conta.etapa else None,
            "orderId": str(conta.ato.id),
            "cutId": str(conta.corte.id) if conta.corte is not None else None,
            # **Os ids, e não "os movimentos de hoje"**: reproduzir é reler estes
            # (`FR-244`). Sem o congelamento, uma apuração antiga relida devolveria o número
            # que o mundo virou depois, e não o que ela apurou.
            "movimentosLidos": [str(m.id) for m in conta.movimentos]
            + ([str(identidade_do_movimento)] if identidade_do_movimento else []),
            "efeitosLidos": [str(e.id) for e in conta.efeitos],
            "acrescimosLidos": [str(a.id) for a in conta.acrescimos],
            **(
                {
                    "cedidasPeloAto": conta.cedidas_pelo_ato,
                    "movimentosDaAmplaLidos": [str(m.id) for m in conta.movimentos_da_ampla],
                    "acrescimosDaAmplaLidos": [str(a.id) for a in conta.acrescimos_da_ampla],
                    "efeitosDaAmplaLidos": [str(e.id) for e in conta.efeitos_da_ampla],
                }
                if lista is not None
                else {}
            ),
            "naoPreenchidasLidas": [str(n.id) for n in conta.nao_preenchidas_lidas],
            **({"alemDasVagas": conta.alem} if conta.alem else {}),
            **({"sairamDepoisDeEntrar": sorted(conta.sairam)} if conta.sairam else {}),
        },
        emitida_por=str(getattr(actor, "subject", actor)),
        emitida_em=now,
    )
    apuracao.save()
    movimento = (
        movimento_de_vaga.gravar_reversao(
            identidade=identidade_do_movimento,
            apuracao=apuracao,
            quantidade=conta.cede,
            origem_lista_id=lista,
            publicadas=conta.publicadas,
            especie=conta.especie_da_reversao,
            registrado_por=str(getattr(actor, "subject", actor)),
            registrado_em=now,
        )
        if conta.cede
        else None
    )
    return apuracao, movimento


def conferir_limite(*, efetivas, ocupadas, nao_preenchidas):
    """Recusa, pelo nome, a conta que o banco recusaria com `IntegrityError` (155, R-002).

    `ck_apuracao_ocupadas_no_limite` exige `ocupadas + nao_preenchidas <= efetivas`. A declaração
    não passa do saldo, mas o mundo muda depois dela: uma inclusão registrada pela condução, ou o
    desfazimento de uma destinação que a ampla recebeu, pode fazer a apuração seguinte contar mais
    ocupadas do que cabem ao lado das não preenchidas. **Nada é ajustado em silêncio** — rebaixar a
    declaração na conta seria desfazê-la sem ato —, e a recusa diz o caminho: desfazer a
    declaração, com motivo, antes de apurar de novo.
    """
    if int(efetivas) < 0:
        # **Aqui o que sobra é vaga cedida, e não declaração**: o quadro foi retificado para menos
        # depois de a apuração ceder a vaga por saldo. A que o ato destinou é recusada antes, por
        # `destinacao.recusar_cota_alem_das_vagas`.
        raise DomainError(
            nomes.CEDIDAS_ALEM_DAS_VAGAS,
            "O quadro em vigor publica menos vagas nesta lista do que as que ela já cedeu à ampla "
            "concorrência, pela reversão da quantidade não preenchida. Corrija o quadro, por "
            "Retificação, antes de apurar de novo.",
            409,
        )
    if int(ocupadas) + int(nao_preenchidas) > int(efetivas):
        raise DomainError(
            nomes.NAO_PREENCHIDAS_ALEM_DAS_VAGAS,
            f"Este recorte tem {efetivas} vaga(s) efetiva(s), {ocupadas} ocupada(s) e "
            f"{nao_preenchidas} declarada(s) não preenchida(s): a conta passa das vagas. Desfaça "
            "a declaração de vaga não preenchida, com motivo, antes de apurar de novo.",
            409,
        )


def _declaracao(conteudo, *, perfil_id):
    from processo_seletivo.classificacao.domain.universo import por_identidade

    perfil = por_identidade((conteudo or {}).get("profiles"), perfil_id) or {}
    return reversao.declarada(perfil)


def _transcrita(edital, perfil):
    # Importada aqui: `sequencia` importa este módulo, e a seta é dela para cá.
    from processo_seletivo.ocupacao.application.sequencia import reversao_transcrita

    return reversao_transcrita(edital=edital, perfil_id=perfil)


def _quantidade(linha):
    """A quantidade publicada da linha, ou recusa.

    **Nunca devolve zero por omissão.** A conferência da `025` garante que a linha publicada tem
    quantidade inteira; se ela chegar aqui malformada, escrever `0` num ato append-only afirmaria
    que o Edital publicou nenhuma vaga — e num ato imutável isso não tem conserto. Recusar é o
    único desfecho reversível.
    """
    quantidade = linha.get("immediateVacancies")
    if isinstance(quantidade, int) and not isinstance(quantidade, bool):
        return quantidade
    raise DomainError(
        "recorte_sem_linha",
        "A linha do quadro deste recorte não publica quantidade inteira de vagas.",
        409,
    )


def _razao(apuracao, movimento=None):
    """**O que a `FR-259` exige entra na razão, e não só no agregado.**

    Ator, ação e instante o registro genérico já guarda; recorte, ordem citada e as quantidades são
    desta feature, e sem eles a auditoria não reconstrói o número sem abrir o banco.
    """
    return (
        f"Ocupação do marco {apuracao.marco_id}, Perfil {apuracao.perfil_id}, "
        f"lista {apuracao.lista_id or 'ampla concorrência'}: {apuracao.publicadas} publicadas, "
        f"{apuracao.efetivas} efetivas, {apuracao.ocupadas} ocupadas, "
        f"{apuracao.faltando} a ocupar, sobre a ordem {apuracao.ato_id}."
        + (
            f" {apuracao.alem_das_vagas} pessoa(s) além das vagas."
            if apuracao.alem_das_vagas
            else ""
        )
        + (
            f" Motivo da sucessão: {apuracao.motivo_da_sucessao}"
            if apuracao.motivo_da_sucessao
            else ""
        )
        + (
            f" Reversão: {movimento.quantidade} vaga(s) para a ampla concorrência."
            if movimento is not None
            else ""
        )
    )


def _declarado(apuracao, movimento=None):
    return {
        "id": str(apuracao.id),
        "publicadas": apuracao.publicadas,
        "efetivas": apuracao.efetivas,
        "ocupadas": apuracao.ocupadas,
        "faltando": apuracao.faltando,
        "alemDasVagas": apuracao.alem_das_vagas,
        "universo": apuracao.universo,
        "reverteu": movimento.quantidade if movimento is not None else 0,
    }


def _concluir(ctx, apuracao, actor, correlation_id, idempotency_key, *, movimento=None):
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=APURAR,
        aggregate=apuracao,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=_razao(apuracao, movimento),
        idempotency_key=idempotency_key,
    )
    declarado = _declarado(apuracao, movimento)
    ctx.concluir_sem_resultado(201, declarado)
    return declarado


def _edital_do_processo(processo, edital_id):
    try:
        return Edital.objects.get(processo=processo, id=identificador(edital_id))
    except Edital.DoesNotExist as erro:
        raise DomainError("edital_nao_encontrado", "Edital não encontrado.", 404) from erro


__all__ = ["conferir_limite", "emitir_apuracao", "emitir_sucessora_por_efeito"]

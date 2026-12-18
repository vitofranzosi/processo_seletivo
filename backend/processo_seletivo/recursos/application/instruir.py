"""O ato de instrução, e o alcance que ele abre — que nasce dele e morre com a decisão.

**Por que é um ato, e não uma permissão.** A `FR-105` da `018` proíbe que as superfícies do recurso
ampliem o acesso a documentos do candidato, e dar ao papel de julgar o que ele precisa ver seria
exatamente isso. O caminho que resta é o inverso: alguém com autoridade decide anexar **aquela**
prova **àquele** recurso, e o ato fica registrado. A regra continua de pé, e a prova chega
(036, FR-527, FR-530).

**A autorização é a base composta que a `033` já sabe exigir** — a permissão de gerir a comissão
**ou** a presidência deste Processo, cada uma suficiente sozinha. Nenhuma capacidade nova entra no
sistema por esta feature, e é a `FR-530` que o exige por escrito.

**O impedimento não é conferido aqui, e a ausência é decisão.** `impedimento` responde *"esta pessoa
pode julgar esta peça?"*, e quem instrui é tipicamente quem está impedido de julgar — a presidência
da comissão que avaliou. Exigir elegibilidade neste ato pediria à autoridade competente uma condição
que o desenho institucional lhe nega, e nenhuma instrução aconteceria. Instruir não é julgar.

**O alcance é derivado, e nunca persistido** (FR-528, FR-530). Não há tabela de "quem pode ver":
quem alcança é quem julga **aquele** recurso, enquanto ele não estiver decidido. Guardar uma lista
de pessoas seria uma permissão com outro nome — e, derivado, o par (recurso, prova) morre com a
decisão sem que ninguém precise lembrar de fechá-lo, porque não há nada aberto a fechar.

**A trilha registra espécie e escopo, nunca conteúdo** (FR-533, FR-534). É a regra que a `018` já
pratica em `test_a_trilha_registra_o_ato_e_nao_o_conteudo`, e acrescentar registros é exatamente
como ela se quebra: copiar o parecer para o motivo criaria uma segunda cópia do dado sensível, num
lugar com outro regime de acesso e outro tempo de retenção.
"""

from dataclasses import dataclass

from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.comissoes.domain.autorizacao import (
    BASES_DA_GESTAO_DA_COMISSAO,
    pode_gerir_comissao,
)
from processo_seletivo.inscricoes.models import DocumentoSubmetido
from processo_seletivo.recursos.application.porta import travar
from processo_seletivo.recursos.models import AtoDeInstrucao
from processo_seletivo.seguranca.application.authorization import require_authorization_base
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.idempotency import finish_batch, reserve

# A permissão que abre documento de candidato. Escrita aqui e não importada de `inscricoes`: é a
# mesma grafia que `interface/views.py` usa, e a fronteira de autorização não deve conhecer o app
# que consome a permissão — o mesmo idioma de `interface/identidade.py`.
CONSULTAR_INSCRICAO = "inscricao:consultar"

OPERACAO = "RECURSO_INSTRUIR"
# A leitura exercida sobre o que foi instruído. Nome no mesmo formato do resto do mapa de operações
# — `APP_ATO`, em maiúsculas —, e com rótulo em `interface/views.py::OPERACOES`: sem o rótulo, a
# trilha exibiria o código cru a quem pergunta quem leu o quê (FR-534).
OPERACAO_DE_ACESSO = "RECURSO_INSTRUCAO_ACESSAR"
# A leitura do recurso **por quem instrui**, na tela própria da instrução (197, FR-9958). Operação
# distinta da de cima, e de propósito: aquela responde "quem viu a prova anexada", e é de quem
# julga; esta responde "quem leu a peça para instruir". Juntá-las faria a trilha responder pior às
# duas.
OPERACAO_DE_LEITURA = "RECURSO_INSTRUCAO_LER"

NADA_A_INSTRUIR = (
    "Escolha o que anexar a este recurso: o parecer atacado, o documento citado, ou os dois."
)
SEM_PARECER_A_INSTRUIR = (
    "Este recurso não ataca Resultado individual, e por isso não há parecer a instruir. Recurso "
    "contra a publicação não contesta a avaliação de ninguém."
)
PARECER_INEXISTENTE = (
    "A avaliação que fundamenta o resultado atacado não registrou parecer, e não se instrui o que "
    "não existe. A obrigatoriedade do parecer depende do caráter da Etapa e da forma da avaliação."
)
NAO_ENCONTRADO = "Recurso não encontrado."
JA_ENCERRADO = (
    "Este recurso já teve desfecho — {}. Instruir agora abriria um alcance que o desfecho já "
    "encerrou, e o que se encerra não se reabre."
)
# Instruir documento exige **alcançá-lo**. A base composta autoriza o ato; ela não concede leitura
# dos documentos do candidato, e deixar a autoridade anexar o que ela própria não abre seria
# conceder a si mesma, por um POST, o acesso que a porta lhe nega — bastaria instruir e depois abrir
# pela rota da peça. É a `FR-105` da `018` contornada pelo ato que existe para respeitá-la.
SEM_ALCANCE_DO_DOCUMENTO_SO = (
    "Instruir um documento do candidato exige a permissão de consultar inscrições: não se anexa a "
    "um recurso o que quem instrui não pode abrir."
)
# A frase inteira só vale quando o parecer de fato continua instruível. A tela de instrução (197) a
# diz sem a segunda oração quando não há parecer a anexar — recurso contra a publicação, ou parecer
# já anexado —, porque ali "continua instruível" desmentiria a linha de cima.
SEM_ALCANCE_DO_DOCUMENTO = f"{SEM_ALCANCE_DO_DOCUMENTO_SO} O parecer atacado continua instruível."
ALCANCE_ENCERRADO = (
    "O alcance da instrução terminou {} deste recurso. O registro de que ela houve "
    "permanece — nada foi apagado; o que se encerrou foi o acesso."
)


# --- O alcance, derivado ------------------------------------------------------------------------


@dataclass(frozen=True)
class Alcance:
    """O que a instrução alcança **nesta peça, agora** — os três estados da `FR-532`.

    São **três**, e não dois, e o terceiro é o que a primeira redação da spec não tinha: sem ele a
    tela diria *"nada foi instruído"* a quem viu a prova ontem, e isso é falso sobre um ato que
    aconteceu. O código que produz o primeiro estado é o mesmo que produziria o terceiro por
    omissão, e é por isso que `houve` e `aberto` são campos distintos em vez de uma ausência que a
    tela interpreta.
    """

    houve: bool
    aberto: bool
    atos: tuple = ()

    @property
    def encerrado(self):
        """Houve instrução e o alcance terminou com a decisão — o terceiro estado."""
        return self.houve and not self.aberto

    @property
    def pareceres(self):
        return tuple(ato for ato in self.atos if ato.especie == AtoDeInstrucao.Especie.PARECER)

    @property
    def documentos(self):
        return tuple(ato for ato in self.atos if ato.especie == AtoDeInstrucao.Especie.DOCUMENTO)


def encerrado(peca):
    """Se a peça **acabou** — e ela acaba de duas maneiras, não de uma (`FR-529`).

    `Recurso` não tem coluna de situação, e é decisão da `018`: o que aconteceu com uma peça é a
    existência dos atos que a alcançaram. Aqui isso é vantagem — o fim do alcance não depende de
    ninguém lembrar de virar uma chave.

    ```text
    decisão de mérito          → acabou
    juízo de admissibilidade NEGATIVO → acabou, e sem mérito
    ```

    **A inadmissão é terminal, e o banco o garante**: a trigger `decisao_recurso_coerente` recusa
    decisão sobre recurso não admitido. Esperar pela decisão, portanto, não deixaria uma janela
    larga demais — deixaria uma janela **sem fechadura**, aberta sobre dado pessoal para sempre. Foi
    o que a primeira redação desta feature fez, e é o defeito que este predicado fecha.
    """
    if any(True for _ in peca.decisoes.all()):
        return True
    return any(juizo.admitido is False for juizo in peca.juizos.all())


def razao_do_encerramento(peca):
    """*"com a decisão"* ou *"com a inadmissão"* — a tela diz qual, e não uma das duas por sorte."""
    if any(True for _ in peca.decisoes.all()):
        return "com a decisão"
    return "com a inadmissão"


def alcance_da_instrucao(peca, *, atos=None):
    """O alcance derivado do par (aquela peça, quem a julga) — **nunca** de uma lista de pessoas.

    `atos` é a lista já lida, quando quem chama a tem: a tela da peça a lê uma vez e a passa
    adiante, para não pagar a mesma consulta duas vezes.

    **Não recebe ator, e a ausência é o ponto.** Quem chega até aqui já atravessou a porta da peça,
    que exige `recurso:julgar` e o escopo institucional. O alcance não pergunta *quem é você* —
    pergunta *qual recurso é este*, e é isso que o separa de uma permissão: instruir uma peça não
    diz nada sobre nenhuma outra, ainda que da mesma Etapa, do mesmo Edital ou do mesmo candidato
    (FR-528).
    """
    lidos = tuple(peca.instrucoes.select_related("documento").all() if atos is None else atos)
    return Alcance(houve=bool(lidos), aberto=bool(lidos) and not encerrado(peca), atos=lidos)


def ato_alcancado(peca, *, documento_id):
    """O ato que autoriza **este** documento **nesta** peça, ou a recusa — `FR-528` e `FR-529`.

    Duas recusas, e elas dizem coisas diferentes de propósito:

    - **documento que esta peça não instruiu é 404**, indistinguível de documento inexistente. É a
      mesma doutrina que protege o escopo institucional: quem não foi alcançado não deve sequer
      saber que aquele anexo existe em outro recurso;
    - **peça decidida é 403 e nomeia a razão.** Aqui o ator sabe que o ato houve — a tela acabou de
      dizer —, e responder "não encontrado" faria a tela mentir sobre por que o caminho não abre. O
      que terminou foi o alcance; o registro permanece.
    """
    ato = (
        peca.instrucoes.filter(especie=AtoDeInstrucao.Especie.DOCUMENTO, documento_id=documento_id)
        .select_related("documento", "documento__inscricao")
        .first()
    )
    if ato is None:
        raise DomainError("not_found", NAO_ENCONTRADO, 404)
    if encerrado(peca):
        raise DomainError(
            "instruction_reach_closed", ALCANCE_ENCERRADO.format(razao_do_encerramento(peca)), 403
        )
    return ato


# --- O ato -------------------------------------------------------------------------------------


def instruir(
    *,
    actor,
    recurso_id,
    parecer=False,
    documento_ids=(),
    razao="",
    idempotency_key,
    correlation_id="",
):
    """Anexa a **este** recurso o parecer atacado e os documentos citados, e registra o ato.

    Devolve a lista de atos gravados — uma linha por item anexado. **Instruir de novo acrescenta**:
    não há unicidade por recurso, e não há nada a sobrescrever.

    Uma chamada é **um** ato da autoridade, e todas as suas linhas compartilham autor e instante. A
    trilha recebe um registro por linha, porque é a linha que nomeia o que foi alcançado — e é
    *"quem viu o quê"* que a `FR-534` precisa poder responder depois.
    """
    pedidos = [str(item) for item in documento_ids if item]
    if not parecer and not pedidos:
        raise DomainError("nothing_to_instruct", NADA_A_INSTRUIR, 422)

    with command_context() as agora:
        peca = travar(actor, recurso_id)
        base = pode_gerir_comissao(actor, peca.inscricao.edital.processo)
        # A base composta, e a recusa que nomeia o que teria bastado — a formulação única da `033`.
        require_authorization_base(base is not None, bases=BASES_DA_GESTAO_DA_COMISSAO)
        if encerrado(peca):
            # **A porta fechada não se reabre pela frente.** Instruir depois do desfecho gravaria um
            # ato cujo alcance nasce encerrado — nem registro útil nem acesso concedido —, e
            # sugeriria a quem praticou que alguma coisa foi aberta (FR-529).
            raise DomainError(
                "appeal_already_closed", JA_ENCERRADO.format(razao_do_encerramento(peca)), 409
            )
        if pedidos and not actor.can(CONSULTAR_INSCRICAO):
            # **Esconder não é recusar.** A tela já não oferece a escolha a quem não alcança o
            # original; a fronteira é aqui, porque um `POST` forjado não passa pela tela.
            raise DomainError("forbidden", SEM_ALCANCE_DO_DOCUMENTO, 403)

        reserva = reserve(
            actor=actor,
            operation=f"{OPERACAO}:{peca.pk}",
            key=idempotency_key,
            payload={"parecer": bool(parecer), "documentos": sorted(pedidos), "razao": razao},
        )
        if reserva.result_payload:
            # **A repetição devolve os atos daquele ato, e não uma lista vazia.** Um ato que grava
            # mais de uma linha não tem "o objeto criado", e por isso a reserva guarda o desfecho —
            # a mesma escolha que a `012` fez para a distribuição em lote.
            return list(peca.instrucoes.filter(pk__in=reserva.result_payload))

        atos = []
        if parecer:
            _exigir_parecer_instruivel(peca)
            atos.append(
                AtoDeInstrucao.objects.create(
                    recurso=peca,
                    especie=AtoDeInstrucao.Especie.PARECER,
                    razao=(razao or "").strip(),
                    instruido_por=actor.subject,
                    instruido_em=agora,
                )
            )
        for documento in _documentos_da_peca(peca, pedidos):
            atos.append(
                AtoDeInstrucao.objects.create(
                    recurso=peca,
                    especie=AtoDeInstrucao.Especie.DOCUMENTO,
                    documento=documento,
                    razao=(razao or "").strip(),
                    instruido_por=actor.subject,
                    instruido_em=agora,
                )
            )
        for ato in atos:
            auditar(
                actor=actor,
                permissao=base.permissao,
                operation=OPERACAO,
                aggregate=ato,
                now=agora,
                correlation_id=correlation_id,
                # **Espécie e escopo, nunca conteúdo** (FR-533). O texto do parecer, o conteúdo do
                # documento e a fundamentação de quem recorreu ficam fora: eles vivem nos agregados
                # deles, sob o regime de acesso deles, e copiá-los para cá criaria uma segunda cópia
                # do dado sensível num lugar com outro tempo de retenção.
                reason=motivo_do_ato(peca, ato),
                idempotency_key=idempotency_key,
            )
        finish_batch(reserva, 201, [str(ato.pk) for ato in atos])
        return atos


def motivo_do_ato(peca, ato):
    """A frase da trilha: qual peça, qual espécie — e **qual requisito**, quando é documento.

    O requisito basta para saber o que foi alcançado, e é a mesma escolha que a `009` fez ao
    registrar consulta a documento: *"registra a leitura, e não o conteúdo — nem o nome do arquivo,
    que é do candidato"*.
    """
    if ato.especie == AtoDeInstrucao.Especie.PARECER:
        return f"Recurso {peca.protocolo} instruído com o parecer atacado."
    return (
        f"Recurso {peca.protocolo} instruído com o documento do requisito "
        f"{ato.documento.requirement_id}."
    )


def motivo_do_acesso_a_peca(peca, alcance):
    """A frase do acesso exercido **sobre a tela** — o escopo, e não os itens um por um (`FR-534`).

    Ela diz *quantos* e *de que espécie*, e é a forma que a `031` fixou ao registrar a prévia da
    exportação: *"população; N linha(s)"*. O conteúdo fica fora, e é a regra que a `018` já
    pratica — a trilha responde *houve ato, por quem e quando*, e não *o que ele dizia*.
    """
    partes = []
    if alcance.pareceres:
        partes.append("o parecer atacado")
    if alcance.documentos:
        partes.append(f"{len(alcance.documentos)} documento(s)")
    return f"Acesso ao que foi instruído no recurso {peca.protocolo}: {'; '.join(partes)}."


def motivo_do_acesso(peca, ato):
    """A frase do acesso a **um** item instruído — a abertura do documento (`FR-534`).

    Aqui a precisão por item é a resposta certa, e não excesso: abrir um arquivo é um acesso a um
    arquivo, e *"quem viu o quê"* precisa dizer qual. O requisito basta para saber o que foi aberto,
    e é a mesma escolha que a `009` fez — *"registra a leitura, e não o conteúdo, nem o nome do
    arquivo, que é do candidato"*.
    """
    if ato.especie == AtoDeInstrucao.Especie.PARECER:
        return f"Acesso ao parecer instruído no recurso {peca.protocolo}."
    return (
        f"Acesso ao documento do requisito {ato.documento.requirement_id}, instruído no recurso "
        f"{peca.protocolo}."
    )


def motivo_da_leitura_para_instruir(peca, *, fundamentacao, documentos):
    """A frase da leitura **por quem instrui** — o escopo do que a tela exibiu (197, FR-9958).

    Diz se a fundamentação foi exibida e quantos documentos foram listados, e nada do que eles
    dizem: é a regra da trilha desde a `018`, e o texto de quem recorreu é exatamente o dado que
    ela não pode copiar.
    """
    if not fundamentacao:
        return f"Leitura do recurso {peca.protocolo} para instruir: sem a fundamentação."
    return (
        f"Leitura do recurso {peca.protocolo} para instruir: com a fundamentação; "
        f"{documentos} documento(s) listado(s)."
    )


def razao_sem_parecer(peca):
    """Por que **não** há parecer a instruir nesta peça, ou `""` quando há (197, R-004).

    Não se instrui o que não existe, e as duas ausências são diferentes (casos de borda da `036`).
    **Recurso contra a publicação não ataca resultado individual nenhum**, e ali não há parecer a
    instruir. **Resultado desfavorável sem parecer também existe** — a obrigatoriedade depende do
    caráter da Etapa e da forma da avaliação. Recusar as duas com a mesma frase mandaria quem
    recebeu a recusa procurar a causa errada.

    Devolve a frase, e não levanta: a tela de instrução diz por que não oferece o parecer com a
    mesma frase que o ato usaria para recusá-lo, e duas cópias divergiriam.
    """
    resultado = peca.resultado_atacado
    if resultado is None:
        return SEM_PARECER_A_INSTRUIR
    if resultado.origem == "DELIBERACAO":
        # O Resultado deliberado tem N pareceres (165): basta um com texto para haver o que
        # instruir.
        from processo_seletivo.recursos.application.selectors import textos_da_deliberacao

        if not any(texto for _avaliacao, texto in textos_da_deliberacao(resultado)):
            return PARECER_INEXISTENTE
        return ""
    avaliacao = resultado.avaliacao
    if avaliacao is None or not (avaliacao.parecer or "").strip():
        return PARECER_INEXISTENTE
    return ""


def _exigir_parecer_instruivel(peca):
    razao = razao_sem_parecer(peca)
    if razao:
        raise DomainError("no_opinion_to_instruct", razao, 422)


def _documentos_da_peca(peca, pedidos):
    """Os documentos pedidos, **conferidos contra a Inscrição da peça** — e na ordem do pedido.

    A conferência é aqui e é também trigger: instruir um recurso com o documento de **outra** pessoa
    seria, num só passo, o vazamento que a `FR-535` proíbe e a ampliação que a `FR-105` da `018`
    proíbe. A resposta é a uniforme de recurso não encontrado, e não uma que confirme que aquele
    documento existe em algum lugar (FR-536).
    """
    encontrados = {
        str(documento.pk): documento
        for documento in DocumentoSubmetido.objects.filter(
            pk__in=pedidos, inscricao_id=peca.inscricao_id
        )
    }
    if len(encontrados) != len(set(pedidos)):
        raise DomainError("not_found", NAO_ENCONTRADO, 404)
    return [encontrados[item] for item in pedidos]

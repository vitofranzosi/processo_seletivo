"""O ato que alcança a pessoa, e o que ela respondeu — os quatro append-only (019, `D-011`).

**Ato, e não projeção**, pela mesma razão da apuração da `016`: convocação é o que alguém vai
contestar, e o número de ontem não é recuperável se os atos-fonte mudarem de leitura. Correção é
**sucessão** (`FR-272`), com motivo — nunca `UPDATE`.

**Vigência não é coluna.** Vigente é a convocação que ninguém sucedeu, como a apuração da `016` e o
corte da `014`. Coluna exigiria `UPDATE`, proibido nestas tabelas — e o provisionamento instala a
proibição em duas camadas independentes.

**Nenhum campo diz recebido, lido ou entregue** (`UX-039`). O sistema registra que **enviou**, e o
prazo corre de `enviado_em` (`D-009`). O campo que não existe não impede a prosa de mentir, e por
isso há varredura sobre as telas — mas ele também não pode existir.

**Vaga individual não é entidade** (`D-011`). Não há `Vaga` aqui, e não deve haver: o Edital publica
quantidade e o sistema conhece conjunto de pessoas. Qual vaga numerada cada pessoa ocupa é pergunta
que nenhum Edital lido responde.
"""

import uuid

from django.db import models
from django.db.models import F, Q

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models import VersaoConsolidada


class AtestadoDeFatoExterno(models.Model):
    """O que aconteceu fora do sistema, e quem atestou que aconteceu (019, `D-004`).

    **O sistema não detém o artefato e não infere o fato.** Ele registra que uma pessoa competente
    concluiu alguma coisa — que o convocado não acessou o ambiente, não apareceu na primeira semana,
    não entregou presencialmente. O documento que prova isso vive onde sempre viveu; o que entra
    aqui é a conclusão e a autoria dela.

    **Sem atestante não há atestado**, e por isso `atestado_por` é obrigatório: o cancelamento por
    inércia decide a vaga de alguém, e "o prazo venceu" não é uma pessoa responsável.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inscricao = models.ForeignKey(Inscricao, on_delete=models.PROTECT, related_name="atestados")
    especie = models.CharField(
        max_length=40,
        choices=[
            (nomes.ATESTADO_NAO_ACESSO_AO_AMBIENTE, "Não acessou o ambiente"),
            (nomes.ATESTADO_AUSENCIA_NA_PRIMEIRA_SEMANA, "Ausente na primeira semana"),
            (nomes.ATESTADO_NAO_ENTREGA_PRESENCIAL, "Não entregou presencialmente"),
        ],
    )
    conclusao = models.TextField()
    # **Copiada do conteúdo publicado**, e não referenciada por identidade: o atestado precisa dizer
    # contra qual prazo a conclusão foi tirada, e uma Retificação posterior não pode reescrever o
    # que a pessoa competente leu quando concluiu.
    referencia_do_prazo = models.TextField()
    atestado_por = models.CharField(max_length=255)
    atestado_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(especie__in=list(nomes.ESPECIES_DE_ATESTADO)),
                name="ck_atestado_especie",
            ),
            models.CheckConstraint(condition=~Q(conclusao=""), name="ck_atestado_com_conclusao"),
            models.CheckConstraint(condition=~Q(atestado_por=""), name="ck_atestado_com_atestante"),
        ]
        indexes = [models.Index(fields=["inscricao"], name="ix_atestado_inscricao")]

    def __str__(self):
        return f"{self.especie} — {self.inscricao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("AtestadoDeFatoExterno é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("AtestadoDeFatoExterno é append-only")


class OrientacaoDeAtendimento(models.Model):
    """Como a pessoa atende à convocação por outro meio, ou que não há nada a fazer (214, D-010).

    **É do ato, e não da pessoa** (FR-11874): uma linha, citada por todas as convocações dele, e o
    texto é público. Mudar é corrigir a convocação. **Sem linha, ninguém disse nada**, e é diferente
    de *Nada a fazer*, que afirma (FR-11881).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(Edital, on_delete=models.PROTECT, related_name="orientacoes")
    perfil_id = models.UUIDField()
    tipo = models.CharField(max_length=16, choices=list(da_orientacao.ROTULO_DO_TIPO.items()))
    o_que_fazer = models.CharField(
        max_length=da_orientacao.LIMITES["o_que_fazer"], blank=True, default=""
    )
    local = models.CharField(max_length=da_orientacao.LIMITES["local"], blank=True, default="")
    inicio = models.DateTimeField(null=True, blank=True)
    horario = models.CharField(max_length=da_orientacao.LIMITES["horario"], blank=True, default="")
    o_que_levar = models.TextField(blank=True, default="")
    outras_instrucoes = models.TextField(blank=True, default="")
    # O Evento do prazo, de onde o local e o início podem ter vindo. Identidade publicada, sem FK.
    evento_id = models.UUIDField(null=True, blank=True)
    versao = models.ForeignKey(
        VersaoConsolidada, on_delete=models.PROTECT, related_name="orientacoes"
    )
    criado_por = models.CharField(max_length=255)
    criado_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(tipo__in=da_orientacao.TIPOS_GRAVADOS), name="ck_orientacao_tipo"
            ),
            models.CheckConstraint(
                condition=~Q(tipo=da_orientacao.OUTRO_CANAL) | ~Q(o_que_fazer=""),
                name="ck_orientacao_outro_canal_diz_o_que",
            ),
            models.CheckConstraint(
                condition=~Q(tipo=da_orientacao.NADA_A_FAZER)
                | Q(
                    o_que_fazer="",
                    local="",
                    inicio__isnull=True,
                    horario="",
                    o_que_levar="",
                    outras_instrucoes="",
                ),
                name="ck_orientacao_nada_sem_campo",
            ),
        ]

    def __str__(self):
        return f"{self.tipo} — Perfil {self.perfil_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("OrientacaoDeAtendimento é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("OrientacaoDeAtendimento é append-only")


class TextoDepoisDaVaga(models.Model):
    """O que acontece depois da vaga confirmada, nas palavras da comissão (241, FR-14309).

    **É do Perfil, e não da pessoa nem do ato**: alcança também quem teve a vaga confirmada antes de
    ele ser escrito. Mudar é gravar outro, e o vigente é o último: o que a página dizia num dia
    precisa ter resposta. **Texto vazio é a retirada.**
    """

    LIMITE = 2000

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        Edital, on_delete=models.PROTECT, related_name="textos_depois_da_vaga"
    )
    perfil_id = models.UUIDField()
    texto = models.TextField(blank=True, default="")
    criado_por = models.CharField(max_length=255)
    criado_em = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(
                fields=["edital", "perfil_id", "-criado_em"], name="ix_depois_da_vaga_vigente"
            )
        ]

    def __str__(self):
        return f"Depois da vaga — Perfil {self.perfil_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("TextoDepoisDaVaga é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("TextoDepoisDaVaga é append-only")


class Convocacao(models.Model):
    """O ato que chama uma pessoa para a vaga que a `016` apurou como faltante (019, `FR-264`).

    **Três espécies, e a terceira não se chama `REGULARIZACAO`.** Convoca-se **para regularizar**, e
    o que a pessoa faz em seguida é a regularização: o mesmo termo para o ato e para o desfecho
    confunde tela e código.

    **A proveniência é obrigatória e é de três atos** (`FR-294`): a apuração que disse que faltava
    vaga, a ordem que disse quem é o próximo, e o corte que disse até onde a faixa alcança. Sem os
    três, o número que motivou a chamada não é reconstruível — e é o número que alguém contesta.

    **A apuração é FK, e a ordem e o corte são UUID.** A diferença não é descuido: a apuração é lida
    desta feature para dentro, e `PROTECT` sobre ela é o que impede apagar o ato que fundamentou a
    chamada; ordem e corte já são citados por identidade pela própria `016`, e repetir a FK aqui
    acrescentaria duas arestas ao grafo sem acrescentar garantia nenhuma.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(Edital, on_delete=models.PROTECT, related_name="convocacoes")
    # Identidades publicadas, e não FKs para a elaboração — a razão que a `015`, a `016` e o `Corte`
    # já registram: Retificação acrescenta e remove itens sem criar ou apagar a linha do rascunho.
    perfil_id = models.UUIDField()
    marco_id = models.UUIDField()
    # `NULL` = ampla concorrência, a grafia do resto do sistema.
    lista_id = models.UUIDField(null=True, blank=True)
    inscricao = models.ForeignKey(Inscricao, on_delete=models.PROTECT, related_name="convocacoes")
    especie = models.CharField(
        max_length=24,
        choices=[
            (nomes.VAGA_INICIAL, "Para vaga inicial"),
            (nomes.SUPLENCIA, "Para vaga que vagou"),
            (nomes.PARA_REGULARIZAR, "Para regularizar o indeferimento"),
        ],
    )
    # **Informado por quem convoca** (`FR-269`), e nulo onde o Edital não publicou prazo. O sistema
    # não calcula dias úteis e não mantém calendário de feriados (`R-004`): sem calendário, calcular
    # "2 dias úteis" seria inventar feriado — e errar por um dia num prazo que decide vaga.
    vencimento = models.DateTimeField(null=True, blank=True)
    fundamento = models.TextField()
    apuracao = models.ForeignKey(
        "ocupacao.ApuracaoDeOcupacao", on_delete=models.PROTECT, related_name="convocacoes"
    )
    ato_de_ordenacao_id = models.UUIDField()
    # Nulo quando o marco não corta: ali não há faixa, e a `016` já apura ocupação sem corte.
    corte_id = models.UUIDField(null=True, blank=True)
    versao = models.ForeignKey(
        VersaoConsolidada, on_delete=models.PROTECT, related_name="convocacoes"
    )
    convocacao_anterior = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessoras"
    )
    motivo_da_sucessao = models.TextField(blank=True, default="")
    # **A quantas chamadas desta pessoa neste recorte esta é.** Cresce a cada chamada **nova**; a
    # sucessora copia a da raiz que corrige, porque corrigir não é chamar de novo.
    #
    # **Existe porque a mesma pessoa é legitimamente chamada mais de uma vez** (`FR-283`): quem foi
    # reclassificado volta ao fim da fila e é chamado outra vez quando a vez dele chega. A primeira
    # versão tinha unicidade de raiz por pessoa e recorte, e ela transformava esse retorno em beco —
    # a segunda chamada só cabia como sucessora, e sucessão é correção: pularia as guardas de ordem.
    #
    # **O número é o que torna a regra exprimível no banco.** "Uma chamada em aberto por pessoa" não
    # é índice parcial possível — depende de haver ou não desfecho, que mora em outra tabela —, e a
    # aplicação a impõe. O que o banco garante é que duas chamadas da mesma pessoa no mesmo recorte
    # são chamadas **distintas**, e não uma duplicata.
    chamada = models.PositiveIntegerField(default=1)
    # Como atender por outro meio, dito no ato (214, FR-11874). Nula em quem não a informou e em
    # tudo o que é anterior à `214`. A sucessora cita a sua: outra linha, mesmo com o texto igual.
    orientacao = models.ForeignKey(
        "OrientacaoDeAtendimento",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="convocacoes",
    )
    criado_por = models.CharField(max_length=255)
    criado_em = models.DateTimeField()

    class Meta:
        constraints = [
            # **Uma raiz por pessoa, recorte e número de chamada**, e as duas metades não são
            # redundantes: no PostgreSQL dois `NULL` não colidem, e uma só deixaria passar duas
            # raízes de ampla concorrência com o mesmo número no mesmo marco. É a cirurgia de
            # `uq_apuracao_primeira_por_marco`, e pela mesma razão.
            #
            # **O número entra na chave porque a mesma pessoa é chamada mais de uma vez.** Sem ele,
            # o reclassificado que volta à fila não teria como ser chamado de novo — e a única saída
            # seria declará-la sucessora, que é correção e pula as guardas de ordem.
            models.UniqueConstraint(
                fields=["edital", "perfil_id", "marco_id", "inscricao", "chamada"],
                condition=Q(convocacao_anterior__isnull=True, lista_id__isnull=True),
                name="uq_convocacao_raiz_por_recorte",
            ),
            models.UniqueConstraint(
                fields=["edital", "perfil_id", "marco_id", "lista_id", "inscricao", "chamada"],
                condition=Q(convocacao_anterior__isnull=True, lista_id__isnull=False),
                name="uq_convocacao_raiz_por_recorte_e_lista",
            ),
            # **A terceira metade: uma sucessora por convocação.** Sem ela, duas convocações
            # sucedem a mesma anterior e a pessoa fica com duas vigentes no recorte — e vigente é
            # derivada justamente de "ninguém me sucedeu".
            models.UniqueConstraint(
                fields=["convocacao_anterior"],
                condition=Q(convocacao_anterior__isnull=False),
                name="uq_convocacao_sucessora_unica",
            ),
            models.CheckConstraint(
                condition=Q(especie__in=list(nomes.ESPECIES_DE_CONVOCACAO)),
                name="ck_convocacao_especie",
            ),
            # Sucessão exige motivo, e a raiz não o tem. A mesma forma que o `AtoDeOrdenacao` e a
            # `ApuracaoDeOcupacao` usam — e a metade que falta na maioria das tentativas é a
            # segunda: raiz **com** motivo seria sucessão que não sucede nada.
            models.CheckConstraint(
                condition=(
                    Q(convocacao_anterior__isnull=True, motivo_da_sucessao="")
                    | Q(convocacao_anterior__isnull=False) & ~Q(motivo_da_sucessao="")
                ),
                name="ck_convocacao_sucessao",
            ),
            # O *"no interesse da Administração"* do 77/2026 entra aqui, e é o que faz a chamada ser
            # ato motivado em vez de linha numa planilha.
            models.CheckConstraint(
                condition=~Q(fundamento=""), name="ck_convocacao_com_fundamento"
            ),
        ]
        indexes = [
            models.Index(
                fields=["edital", "perfil_id", "marco_id", "lista_id"],
                name="ix_convocacao_recorte",
            ),
            models.Index(fields=["inscricao"], name="ix_convocacao_inscricao"),
        ]

    def __str__(self):
        return f"{self.especie} — {self.inscricao_id} em {self.marco_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("Convocacao é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("Convocacao é append-only")


class DesfechosComARevisao(models.Manager):
    """Todo desfecho sai do banco com a última revisão dele (212).

    **No *manager*, e não em cada consulta**: a vigência é lida em mais de dez lugares, sempre por
    `prefetch`, e o que esquecesse a revisão daria por encerrada uma chamada reaberta. Depois da
    revisão que torna sem efeito não há outra, e por isso a mais recente basta.
    """

    def get_queryset(self):
        ultima = RevisaoDoNaoAtendimento.objects.filter(desfecho=models.OuterRef("pk")).order_by(
            "-registrada_em", "-id"
        )
        return (
            super()
            .get_queryset()
            .annotate(ultima_revisao=models.Subquery(ultima.values("decisao")[:1]))
        )


class DesfechoDaConvocacao(models.Model):
    """O que a pessoa respondeu, ou o que a Administração concluiu (019, `FR-273`).

    **Um vigente por convocação**, e por constraint. Dois desfechos **paralelos** para a mesma
    chamada seriam duas respostas contraditórias sobre a mesma vaga, e o sistema não teria como
    dizer qual vale. Já o desfecho que **sucede** outro é um fato posterior, e a cadeia diz em que
    ordem os fatos aconteceram — é o que torna o cancelamento por inércia registrável sobre quem
    havia aceitado.

    **Sete espécies, e os dois últimos de exclusão são distintos de propósito** (`D-011`). *Não
    atendimento à convocação* e *cancelamento de matrícula por inércia* têm atores, prazos e
    fundamentos diferentes: o segundo depende de atestado de fato externo, o primeiro do vencimento
    informado. Colapsá-los num só apagaria norma.

    **Duas constraints dizem por forma o que o código também diz.** Inércia sem atestado e
    regularização sem Resultado sucessor não entram — nem por um caminho que não passe pela
    aplicação. É a mesma disciplina que faz `ck_resultado_origem` exigir fonte jurídica em todo
    sucessor.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    convocacao = models.ForeignKey(Convocacao, on_delete=models.PROTECT, related_name="desfechos")
    especie = models.CharField(
        max_length=24,
        choices=[
            (nomes.ACEITE, "Aceite"),
            (nomes.REGULARIZACAO, "Regularização"),
            (nomes.INDEFERIMENTO, "Indeferimento"),
            (nomes.DESISTENCIA_EXPRESSA, "Desistência expressa"),
            (nomes.NAO_ATENDIMENTO, "Não atendimento à convocação"),
            (nomes.INERCIA, "Cancelamento de matrícula por inércia"),
            (nomes.RECLASSIFICACAO, "Reclassificação"),
        ],
    )
    fundamento = models.TextField()
    atestado = models.ForeignKey(
        AtestadoDeFatoExterno,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="desfechos",
    )
    resultado_sucessor = models.ForeignKey(
        "resultados.ResultadoEtapa",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="desfechos_de_convocacao",
    )
    # O que foi escrito na porta da `016`. **Obrigatório**, e não anulável: as sete espécies têm
    # efeito — duas incluem e cinco excluem —, e um desfecho sem efeito deixaria a contagem
    # divergente sem nada que a explicasse. Numa tabela append-only essa linha não teria conserto:
    # `UPDATE` é proibido, e sucedê-la não desfaz a divergência que ela já produziu.
    efeito = models.ForeignKey(
        "ocupacao.EfeitoDeOcupacao", on_delete=models.PROTECT, related_name="desfechos"
    )
    # **A sucessão do desfecho, e a razão dela é a `US5`.** O cancelamento de matrícula por inércia
    # *"alcança quem já ocupava e desapareceu"* (§6 da spec) — e quem já ocupava costuma ter
    # aceitado a chamada. Sem sucessão, o aceite fecharia a convocação e a inércia posterior não
    # teria onde ser gravada: a `US5` ficaria estruturalmente impossível no caso que ela nomeia.
    #
    # **Não é correção, e é por isso que o campo se chama sucessão.** O aceite era verdadeiro quando
    # registrado; o que mudou foi o mundo depois dele. É a mesma forma que o `ResultadoEtapa` usa
    # para a superação por recurso — um fato jurídico novo sobre o mesmo objeto, com a linha
    # anterior intacta e legível.
    #
    # **A `FR-273` continua valendo**: há no máximo um desfecho **vigente** por convocação, como há
    # uma apuração vigente por recorte e uma ordem vigente por marco.
    desfecho_anterior = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessores"
    )
    motivo_da_sucessao = models.TextField(blank=True, default="")
    # A renúncia da própria pessoa que este desfecho registra (208, FR-11251). Uma renúncia pode ter
    # vários desfechos, um por convocação encerrada; o desfecho por carta ou por prazo não tem.
    renuncia = models.ForeignKey(
        "RenunciaAVaga",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="desfechos",
    )
    registrado_por = models.CharField(max_length=255)
    registrado_em = models.DateTimeField()

    #: O que não foi lido do banco ainda não tem revisão nenhuma.
    ultima_revisao = None

    objects = DesfechosComARevisao()

    class Meta:
        # A FK para o desfecho também o lê com a revisão.
        base_manager_name = "objects"
        constraints = [
            # Só a desistência expressa registra renúncia (208): qualquer outra espécie a citando
            # diria que a pessoa abriu mão da vaga e que a Administração concluiu outra coisa.
            models.CheckConstraint(
                condition=Q(renuncia__isnull=True) | Q(especie=nomes.DESISTENCIA_EXPRESSA),
                name="ck_desfecho_renuncia_e_desistencia",
            ),
            # **Um desfecho raiz por convocação** (`FR-273`), e os sucessores fora do índice: o que
            # a regra proíbe é duas respostas paralelas para a mesma chamada, e não o fato novo que
            # sucede o que foi respondido.
            models.UniqueConstraint(
                fields=["convocacao"],
                condition=Q(desfecho_anterior__isnull=True),
                name="uq_desfecho_por_convocacao",
            ),
            # Um sucessor por desfecho — a mesma cirurgia de `uq_apuracao_sucessora_unica`, e pela
            # mesma razão: sem ela, dois sucessores do mesmo desfecho dariam dois vigentes.
            models.UniqueConstraint(
                fields=["desfecho_anterior"],
                condition=Q(desfecho_anterior__isnull=False),
                name="uq_desfecho_sucessor_unico",
            ),
            models.CheckConstraint(
                condition=(
                    Q(desfecho_anterior__isnull=True, motivo_da_sucessao="")
                    | Q(desfecho_anterior__isnull=False) & ~Q(motivo_da_sucessao="")
                ),
                name="ck_desfecho_sucessao",
            ),
            models.CheckConstraint(
                condition=Q(especie__in=list(nomes.ESPECIES_DE_DESFECHO)),
                name="ck_desfecho_especie",
            ),
            # A `FR-277` dita por forma, e não só por código: fato externo sem atestante não entra.
            models.CheckConstraint(
                condition=~Q(especie=nomes.INERCIA) | Q(atestado__isnull=False),
                name="ck_desfecho_inercia_exige_atestado",
            ),
            # A `D-008` dita por forma: a regularização sucede o Resultado pelo mecanismo da `018`,
            # e sem o sucessor ela seria uma inclusão na contagem sem habilitação que a sustente.
            models.CheckConstraint(
                condition=~Q(especie=nomes.REGULARIZACAO) | Q(resultado_sucessor__isnull=False),
                name="ck_desfecho_regularizacao_exige_sucessor",
            ),
            models.CheckConstraint(condition=~Q(fundamento=""), name="ck_desfecho_com_fundamento"),
        ]

    def __str__(self):
        return f"{self.especie} — convocação {self.convocacao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("DesfechoDaConvocacao é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("DesfechoDaConvocacao é append-only")

    @property
    def sem_efeito(self):
        """Tornado sem efeito pela comissão (212): continua legível, e não vale mais."""
        return self.ultima_revisao == RevisaoDoNaoAtendimento.Decisao.SEM_EFEITO


class RevisaoDoNaoAtendimento(models.Model):
    """O que a comissão concluiu ao reler um não atendimento registrado (212, FR-11600, FR-11621).

    **O molde é `RenunciaSemEfeito`**: a linha nega o registro, e não o apaga. **Uma tabela para as
    duas decisões**, porque as duas respondem à mesma pergunta sobre o mesmo registro: ou ele não
    vale, ou está certo e sai da lista dos que faltava rever. Confirmado, ele ainda pode ser tornado
    sem efeito; o contrário não.
    """

    class Decisao(models.TextChoices):
        SEM_EFEITO = "SEM_EFEITO", "Tornado sem efeito"
        CONFIRMADO = "CONFIRMADO", "Confirmado"

    class Hipotese(models.TextChoices):
        RESPONDEU = "RESPONDEU", "A pessoa tinha respondido"
        ERRO = "ERRO", "Erro de registro"
        DECISAO = "DECISAO", "Decisão administrativa ou de recurso"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    desfecho = models.ForeignKey(
        DesfechoDaConvocacao, on_delete=models.PROTECT, related_name="revisoes"
    )
    decisao = models.CharField(max_length=12, choices=Decisao.choices)
    hipotese = models.CharField(max_length=12, choices=Hipotese.choices, blank=True, default="")
    motivo = models.TextField()
    # A negação do efeito do registro na vaga, na porta da `016`. Só quando ele deixa de valer.
    efeito = models.OneToOneField(
        "ocupacao.EfeitoDeOcupacao",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="revisao",
    )
    registrada_por = models.CharField(max_length=255)
    registrada_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["desfecho", "decisao"], name="uq_revisao_por_decisao"),
            models.CheckConstraint(
                condition=Q(decisao__in=["SEM_EFEITO", "CONFIRMADO"]), name="ck_revisao_decisao"
            ),
            models.CheckConstraint(condition=~Q(motivo=""), name="ck_revisao_com_motivo"),
            models.CheckConstraint(
                condition=Q(
                    decisao="SEM_EFEITO",
                    hipotese__in=["RESPONDEU", "ERRO", "DECISAO"],
                    efeito__isnull=False,
                )
                | Q(decisao="CONFIRMADO", hipotese="", efeito__isnull=True),
                name="ck_revisao_sem_efeito_nega_o_efeito",
            ),
        ]

    def __str__(self):
        return f"{self.decisao} — desfecho {self.desfecho_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("RevisaoDoNaoAtendimento é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("RevisaoDoNaoAtendimento é append-only")


class ComunicacaoEmitida(models.Model):
    """Que o sistema **enviou** — não que chegou (019, `D-009`, `FR-288a`).

    **`enviado_em` é nulo enquanto o envio não teve sucesso**, e é essa nulidade que sustenta o
    estado *"convocado, prazo não iniciado"* (`R-009`). Sem ele, falha de infraestrutura fica
    indistinguível de silêncio da pessoa — e o desfecho que decorre disso é perda de vaga.

    **Nenhum campo diz recebido, lido ou entregue.** Não é omissão: é a `UX-039`, e o campo que não
    existe é a metade da garantia. A outra metade é a varredura sobre as telas, porque prosa mente
    sem precisar de coluna.

    **A falha não apaga o ato.** A convocação continua praticada; o que se registra aqui é que a
    emissão não completou, com o detalhe técnico — e sem dado pessoal, que viajaria para o log.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    convocacao = models.ForeignKey(
        Convocacao, on_delete=models.PROTECT, related_name="comunicacoes"
    )
    # Lida do conteúdo publicado, e nunca escolhida aqui: as duas grafias moram em
    # `publicacoes/domain/vocabulario_da_regra.py`, onde o publicado as define.
    forma = models.CharField(max_length=32)
    # Vazio quando a forma é publicação: ali não há destinatário individual, e inventar um faria a
    # trilha afirmar um endereçamento que não houve.
    destinatario = models.CharField(max_length=255, blank=True, default="")
    # **Onde a convocação foi publicada**, quando a forma é publicação. Vazio na mensagem
    # individual, onde quem recebe é uma pessoa e não o público.
    #
    # **Existe porque o sistema não publica no site do certame** (`R-007` não lhe deu essa
    # capacidade), e sem a referência a emissão por publicação seria um registro de que algo
    # aconteceu em lugar nenhum: o prazo do 69/2026 começaria a correr sem que a convocação tivesse
    # aparecido. É a mesma forma do `referencia_do_prazo` do atestado — quem pratica o ato declara
    # onde ele aconteceu, e o registro guarda a declaração.
    referencia_da_publicacao = models.TextField(blank=True, default="")
    enviado_em = models.DateTimeField(null=True, blank=True)
    resultado = models.CharField(
        max_length=16, choices=[("ENVIADA", "Enviada"), ("FALHA", "Falha")]
    )
    detalhe_tecnico = models.TextField(blank=True, default="")
    # **A versão exata do modelo que escreveu a mensagem** (121, D-009, FR-3889): `inicial:sha256:…`
    # ou `correcao:sha256:…`, o resumo das duas fontes — HTML e texto — que renderizaram o envio,
    # gravado na mesma linha do resultado, também na `FALHA`. O histórico de implantação não
    # identificava a versão: a linha da ativação vem depois do *readiness*, e fica fora do banco e
    # da suíte (R-001). O resumo confere-se contra o Git em qualquer commit, pela regra da R-009.
    #
    # Vazio na publicação, que não tem modelo, e nas linhas anteriores à `121`: nenhuma recebe
    # versão
    # atribuída depois. Sem `CheckConstraint` de formato — ela recusaria o vazio das publicações, e
    # a forma é garantida pela função que calcula o valor e pelo teste.
    # O que houve com o aviso por e-mail desta publicação (214, FR-11848). Vazio na mensagem
    # individual, na chamada antiga da `184` e em tudo o que é anterior à `214`.
    aviso_ao_candidato = models.CharField(
        max_length=12, choices=[(s, s) for s in nomes.SITUACOES_DO_AVISO], blank=True, default=""
    )
    modelo_da_mensagem = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(resultado__in=["ENVIADA", "FALHA"]), name="ck_comunicacao_resultado"
            ),
            # **Enviada exige instante, e falha não o tem.** É a forma que impede o estado que a
            # `R-009` existe para distinguir de virar mentira: uma comunicação marcada `ENVIADA`
            # sem instante faria o prazo correr a partir de nada.
            models.CheckConstraint(
                condition=(
                    Q(resultado="ENVIADA", enviado_em__isnull=False)
                    | Q(resultado="FALHA", enviado_em__isnull=True)
                ),
                name="ck_comunicacao_enviada_tem_instante",
            ),
            # **Publicação sem referência não publica nada**, e o prazo do 69/2026 corre do envio:
            # gravar `ENVIADA` ali iniciaria o prazo de uma convocação que ninguém viu. A `FALHA`
            # fica de fora porque ela registra justamente que a emissão não completou.
            models.CheckConstraint(
                condition=(
                    ~Q(forma="PUBLICATION") | Q(resultado="FALHA") | ~Q(referencia_da_publicacao="")
                ),
                name="ck_comunicacao_publicacao_com_referencia",
            ),
        ]
        indexes = [models.Index(fields=["convocacao"], name="ix_comunicacao_convocacao")]

    def __str__(self):
        return f"{self.forma} {self.resultado} — convocação {self.convocacao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("ComunicacaoEmitida é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("ComunicacaoEmitida é append-only")


class RegistroDeChamadaExterna(models.Model):
    """A chamada feita fora do sistema antes da `184`, levada a ele depois (184, FR-8624).

    **Três instantes, e não um.** A convocação guarda o registro (`criado_em`); a comunicação guarda
    de onde o prazo corre (`enviado_em`, aqui igual à data do ato original); este registro guarda a
    data do ato ou da publicação original e o documento que a prova. Gravar tudo com o instante do
    registro faria o prazo de uma chamada de dois meses atrás correr a partir de hoje — e o desfecho
    de não atendimento seria recusado como prematuro.

    **O documento é referência, e não arquivo** — onde se publicou, o número, o endereço. O
    documento vive onde sempre viveu, como o do atestado de fato externo.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    convocacao = models.OneToOneField(
        Convocacao, on_delete=models.PROTECT, related_name="registro_externo"
    )
    ato_em = models.DateTimeField()
    documento = models.TextField()
    registrado_por = models.CharField(max_length=255)
    registrado_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(documento=""), name="ck_externa_com_documento"),
            models.CheckConstraint(
                condition=Q(ato_em__lte=F("registrado_em")), name="ck_externa_ato_antes_do_registro"
            ),
        ]

    def __str__(self):
        return f"chamada externa de {self.ato_em:%d/%m/%Y} — convocação {self.convocacao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("RegistroDeChamadaExterna é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("RegistroDeChamadaExterna é append-only")


# -------------------------------------------------------------------------------------------------
# A renúncia à vaga (208)
# -------------------------------------------------------------------------------------------------


def protocolo_da_renuncia():
    """`REN-` e oito hexadecimais: curto o bastante para ditar ao telefone, e único por constraint.

    O prefixo separa este número do protocolo da inscrição, que a pessoa também tem em mãos.
    """
    return f"REN-{uuid.uuid4().hex[:8].upper()}"


class RenunciaAVaga(models.Model):
    """O ato da pessoa convocada que abre mão da vaga, definitivamente (208, FR-11230).

    **Não muda a ocupação sozinha** (FR-11232): a vaga só se libera quando a comissão registra o
    desfecho que cita esta linha. O que ela faz desde já é parar o que correria contra a decisão da
    pessoa — envio, convocação nova, exportação.

    **A situação não é coluna**, e a unicidade da renúncia válida por inscrição não é constraint: as
    duas dependem de haver ou não `RenunciaSemEfeito`, que é outra tabela. Quem garante é o comando,
    sob a trava da Inscrição (D-013).

    Sem motivo, e-mail, CPF ou nome: a pessoa não deve explicação, e o resto já está na inscrição.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    protocolo = models.CharField(max_length=12, unique=True, default=protocolo_da_renuncia)
    inscricao = models.ForeignKey(Inscricao, on_delete=models.PROTECT, related_name="renuncias")
    # A **raiz** da chamada mostrada na página: a correção sucede a convocação, e a chamada é a
    # mesma (115, D-009).
    chamada = models.ForeignKey(Convocacao, on_delete=models.PROTECT, related_name="renuncias")
    # As convocações como a página as mostrou: `[{convocacao, lista, estado}]`.
    alcancadas = models.JSONField()
    identity_subject = models.CharField(max_length=255)
    confirmada_em = models.DateTimeField()
    versao_vigente = models.ForeignKey(
        VersaoConsolidada, on_delete=models.PROTECT, related_name="+"
    )
    # Palavra por palavra (D-012): o texto da tela pode mudar, e o que a pessoa declarou não.
    declaracao = models.TextField()
    # Referência simples: o desafio é descartável por rotina (FR-033 da `010`).
    desafio_id = models.UUIDField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(declaracao=""), name="ck_renuncia_com_declaracao"),
            models.CheckConstraint(condition=~Q(protocolo=""), name="ck_renuncia_com_protocolo"),
        ]
        indexes = [
            models.Index(fields=["inscricao", "confirmada_em"], name="ix_renuncia_inscricao")
        ]

    def __str__(self):
        return f"renúncia {self.protocolo} — inscrição {self.inscricao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("RenunciaAVaga é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("RenunciaAVaga é append-only")


class RenunciaSemEfeito(models.Model):
    """A decisão da comissão de que uma renúncia ainda não registrada não vale (208, FR-11255).

    **A renúncia continua existindo**: esta linha a nega, e não a apaga. As convocações voltam como
    estavam, com o prazo de antes (FR-11256).
    """

    class Hipotese(models.TextChoices):
        NAO_RECONHECIDA = "NAO_RECONHECIDA", "A pessoa não reconhece a renúncia"
        ERRO = "ERRO", "Erro do sistema ou da comissão"
        DECISAO_ADMINISTRATIVA = "DECISAO_ADMINISTRATIVA", "Decisão administrativa"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    renuncia = models.OneToOneField(
        RenunciaAVaga, on_delete=models.PROTECT, related_name="sem_efeito"
    )
    hipotese = models.CharField(max_length=24, choices=Hipotese.choices)
    motivo = models.TextField()
    decidida_por = models.CharField(max_length=255)
    decidida_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(motivo=""), name="ck_sem_efeito_com_motivo"),
            models.CheckConstraint(
                condition=Q(hipotese__in=["NAO_RECONHECIDA", "ERRO", "DECISAO_ADMINISTRATIVA"]),
                name="ck_sem_efeito_hipotese",
            ),
        ]

    def __str__(self):
        return f"{self.hipotese} — renúncia {self.renuncia_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("RenunciaSemEfeito é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("RenunciaSemEfeito é append-only")


# -------------------------------------------------------------------------------------------------
# Documentos e conferência na convocação (115)
# -------------------------------------------------------------------------------------------------


def caminho_da_apresentacao(instancia, nome_enviado):
    """O nome físico do arquivo apresentado na convocação, que **não** é o nome enviado.

    O mesmo desenho do documento da inscrição (`inscricoes/storage.py`): o nome do candidato não
    toca o disco, e o componente aleatório impede adivinhar o caminho. A pasta é a da **chamada**,
    porque é a ela que a lista pertence (D-009).
    """
    return f"convocacoes/{instancia.item.chamada_id}/{uuid.uuid4().hex}.pdf"


class _AppendOnly(models.Model):
    """`save` só de linha nova e `delete` recusado — a primeira das três camadas (D-006)."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError(f"{type(self).__name__} é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError(f"{type(self).__name__} é append-only")


class ItemDaListaDaConvocacao(_AppendOnly):
    """O que a chamada pediu a esta inscrição, documento a documento (115, FR-3572).

    **Pertence à chamada, e não à convocação corrigida** (D-009): a sucessora que corrige vencimento
    ou fundamento usa estes itens, e não grava outros. O molde é o `ItemDaListaExigida` da `044`:
    não guarda nome nem instrução, que se leem da versão que o fundamentou.
    """

    class Situacao(models.TextChoices):
        OBRIGATORIO = "OBRIGATORIO"
        FACULTATIVO = "FACULTATIVO"
        NAO_SE_APLICA = "NAO_SE_APLICA"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chamada = models.ForeignKey(Convocacao, on_delete=models.PROTECT, related_name="itens_da_lista")
    inscricao = models.ForeignKey(
        Inscricao, on_delete=models.PROTECT, related_name="itens_da_lista_da_convocacao"
    )
    versao = models.ForeignKey(VersaoConsolidada, on_delete=models.PROTECT, related_name="+")
    requisito_id = models.UUIDField()
    chave = models.CharField(max_length=100)
    situacao = models.CharField(max_length=16, choices=Situacao.choices)
    forma_do_recorte = models.CharField(max_length=40)
    perfil_id = models.UUIDField(null=True, blank=True)
    modalidade_id = models.UUIDField(null=True, blank=True)
    modalidade_codigo = models.CharField(max_length=100, blank=True, default="")
    # O documento da inscrição que o Edital declarou aproveitado, como estava publicado (FR-3576).
    aproveita_requisito_id = models.UUIDField(null=True, blank=True)
    gravada_em = models.DateTimeField()

    class Meta:
        ordering = ["gravada_em", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["chamada", "requisito_id"], name="uq_item_da_convocacao_por_requisito"
            ),
            models.CheckConstraint(
                condition=Q(situacao__in=["OBRIGATORIO", "FACULTATIVO", "NAO_SE_APLICA"]),
                name="ck_item_da_convocacao_situacao",
            ),
        ]

    def __str__(self):
        return f"{self.chave} — {self.situacao} na chamada {self.chamada_id}"


class ApresentacaoDeDocumento(_AppendOnly):
    """Uma versão do que se apresentou para um item: arquivo **ou** referência (FR-3579, FR-3576).

    **A referência nunca aponta outra referência** (FR-3619): ou o documento da inscrição, ou a
    apresentação de chamada anterior que guarda o arquivo. Assim a rastreabilidade não vira
    corrente, e quem um dia entregar o documento encontra o arquivo num passo.

    **`PROTECT`, e não `CASCADE`** (MAT-16): o documento da inscrição que esta linha cita não sai
    com a inscrição.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    item = models.ForeignKey(
        ItemDaListaDaConvocacao, on_delete=models.PROTECT, related_name="apresentacoes"
    )
    numero = models.PositiveIntegerField()
    arquivo = models.FileField(
        storage=ArmazenamentoPrivado(),
        upload_to=caminho_da_apresentacao,
        max_length=255,
        blank=True,
    )
    nome_original = models.CharField(max_length=255, blank=True)
    tamanho = models.PositiveBigIntegerField(default=0)
    content_hash = models.CharField(max_length=64)
    documento_da_inscricao = models.ForeignKey(
        "inscricoes.DocumentoSubmetido",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="apresentacoes_que_o_aproveitam",
    )
    apresentacao_de_origem = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="aproveitamentos",
    )
    apresentado_por = models.CharField(max_length=255)
    unidade_de_atuacao = models.CharField(max_length=100)
    apresentado_em = models.DateTimeField()

    class Meta:
        ordering = ["item", "numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["item", "numero"], name="uq_apresentacao_por_item_e_numero"
            ),
            models.CheckConstraint(
                condition=(
                    (
                        ~Q(arquivo="")
                        & Q(documento_da_inscricao__isnull=True)
                        & Q(apresentacao_de_origem__isnull=True)
                    )
                    | (
                        Q(arquivo="")
                        & Q(documento_da_inscricao__isnull=False)
                        & Q(apresentacao_de_origem__isnull=True)
                    )
                    | (
                        Q(arquivo="")
                        & Q(documento_da_inscricao__isnull=True)
                        & Q(apresentacao_de_origem__isnull=False)
                    )
                ),
                name="ck_apresentacao_arquivo_ou_referencia",
            ),
            models.CheckConstraint(condition=~Q(content_hash=""), name="ck_apresentacao_com_hash"),
        ]

    def __str__(self):
        return f"apresentação {self.numero} do item {self.item_id}"

    @property
    def e_referencia(self):
        return not self.arquivo


class ConferenciaDeDocumento(_AppendOnly):
    """O juízo de quem confere sobre um item (115, FR-3585). A mais recente do item prevalece.

    **O hash conferido é cópia**, e é deliberada: o registro da conferência continua provando o que
    foi julgado mesmo depois de o arquivo sair do GPS (§6 do complemento da auditoria).
    """

    class Resultado(models.TextChoices):
        CONFORME = "CONFORME", "Conforme"
        PENDENTE = "PENDENTE", "Pendente"
        NAO_SE_APLICA = "NAO_SE_APLICA", "Não se aplica"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    item = models.ForeignKey(
        ItemDaListaDaConvocacao, on_delete=models.PROTECT, related_name="conferencias"
    )
    apresentacao = models.ForeignKey(
        ApresentacaoDeDocumento,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="conferencias",
    )
    hash_conferido = models.CharField(max_length=64, blank=True)
    # **Recebido no local, sem arquivo** (217, FR-12062): quem recebeu olhou o documento. A marca
    # separa este "conforme" do que julgou um arquivo, e as duas restrições abaixo a sustentam.
    recebido_pessoalmente = models.BooleanField(default=False)
    resultado = models.CharField(max_length=16, choices=Resultado.choices)
    motivo = models.TextField(blank=True)
    conferencia_anterior = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    motivo_da_substituicao = models.TextField(blank=True)
    conferido_por = models.CharField(max_length=255)
    unidade_de_atuacao = models.CharField(max_length=100)
    conferido_em = models.DateTimeField()

    class Meta:
        ordering = ["conferido_em", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(resultado__in=["CONFORME", "PENDENTE", "NAO_SE_APLICA"]),
                name="ck_conferencia_resultado",
            ),
            models.CheckConstraint(
                condition=Q(resultado="CONFORME") | ~Q(motivo=""),
                name="ck_conferencia_motivo",
            ),
            models.CheckConstraint(
                condition=~Q(resultado="CONFORME")
                | Q(apresentacao__isnull=False)
                | Q(recebido_pessoalmente=True),
                name="ck_conferencia_conforme_com_apresentacao",
            ),
            models.CheckConstraint(
                condition=Q(recebido_pessoalmente=False) | Q(apresentacao__isnull=True),
                name="ck_conferencia_pessoal_sem_arquivo",
            ),
            models.CheckConstraint(
                condition=Q(apresentacao__isnull=True) | ~Q(hash_conferido=""),
                name="ck_conferencia_hash",
            ),
        ]

    def __str__(self):
        return f"{self.resultado} — item {self.item_id}"


# -------------------------------------------------------------------------------------------------
# A publicação de convocados no GPS (149)
# -------------------------------------------------------------------------------------------------


class PublicacaoDeConvocados(_AppendOnly):
    """O ato que torna pública a relação das convocações de um Edital (149, FR-5701).

    **O molde é a divulgação do resultado da `017`** (D-001): bytes canônicos congelados, o resumo
    deles, a autoridade e a unidade como estavam no dia, e um documento gerado uma vez. A página e o
    documento leem `conteudo_publico`, e nunca as convocações de hoje (D-005): um nome corrigido na
    inscrição, ou o rótulo da lista mudado por Retificação, não reescreve o que foi publicado.

    **Não tem sucessão.** Quem se corrige é a convocação (`120`), e a correção sai na publicação
    seguinte, marcada; a anterior continua como foi (D-006).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        Edital, on_delete=models.PROTECT, related_name="publicacoes_de_convocados"
    )
    # Sequencial por Edital, atribuído sob a trava do Processo; a constraint é a segunda guarda.
    numero = models.PositiveIntegerField()
    conteudo_publico = models.BinaryField()
    conteudo_publico_hash = models.CharField(max_length=64)
    publicado_por = models.CharField(max_length=255)
    # **O instante de onde o prazo de cada convocado corre**, no efeito *convoca*: é o mesmo
    # `enviado_em` de cada comunicação gravada pelo ato (D-003), e o gatilho de coerência o confere.
    publicado_em = models.DateTimeField()
    # Onde o Edital admite a página pública do GPS como veículo da convocação, nas palavras de quem
    # publica (1ª decisão do usuário, D-012). Vazia quando a publicação não convoca ninguém.
    declaracao_do_veiculo = models.TextField(blank=True, default="")
    signatario_id = models.UUIDField()
    signatario_nome = models.CharField(max_length=255)
    signatario_cargo = models.CharField(max_length=255)
    signatario_ato_de_nomeacao = models.CharField(max_length=255, blank=True, default="")
    unidade_codigo = models.CharField(max_length=100, blank=True, default="")
    unidade_sigla = models.CharField(max_length=30, blank=True, default="")
    unidade_nome = models.CharField(max_length=255, blank=True, default="")
    unidade_cabecalho = models.JSONField(default=list)
    unidade_local = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        ordering = ["edital", "numero"]
        constraints = [
            models.UniqueConstraint(
                fields=["edital", "numero"], name="uq_publicacao_de_convocados_numero"
            ),
            models.CheckConstraint(
                condition=Q(numero__gte=1), name="ck_publicacao_de_convocados_numero_positivo"
            ),
        ]

    def __str__(self):
        return f"{self.numero}ª publicação de convocados — {self.edital_id}"


class ConvocacaoPublicada(_AppendOnly):
    """Uma convocação na publicação que a divulgou, e o efeito dela ali (149, FR-5702, FR-5705).

    **Não é lida para exibir** (D-005): o que a página mostra está nos bytes do ato. Esta linha
    existe para o banco garantir que cada convocação está em no máximo uma publicação (FR-5707), e
    para a leitura chegar da comunicação à publicação — o portal do candidato, a correção seguinte.

    **A comunicação é sempre a que convocou**: no *convoca*, a que o próprio ato gravou; no
    *divulga*, a anterior a ele — a mensagem enviada, ou a publicação registrada fora do GPS.
    """

    class Efeito(models.TextChoices):
        CONVOCA = "CONVOCA", "Convoca"
        DIVULGA = "DIVULGA", "Divulga"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    publicacao = models.ForeignKey(
        PublicacaoDeConvocados, on_delete=models.PROTECT, related_name="convocacoes_publicadas"
    )
    convocacao = models.ForeignKey(
        Convocacao, on_delete=models.PROTECT, related_name="publicacoes_de_convocados"
    )
    comunicacao = models.ForeignKey(
        ComunicacaoEmitida, on_delete=models.PROTECT, related_name="publicacoes_de_convocados"
    )
    efeito = models.CharField(max_length=8, choices=Efeito.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["convocacao"], name="uq_convocacao_publicada_uma_vez"),
            models.UniqueConstraint(
                fields=["comunicacao"], name="uq_convocacao_publicada_por_comunicacao"
            ),
            models.CheckConstraint(
                condition=Q(efeito__in=["CONVOCA", "DIVULGA"]),
                name="ck_convocacao_publicada_efeito",
            ),
        ]
        indexes = [models.Index(fields=["publicacao"], name="ix_convocacao_publicada_ato")]

    def __str__(self):
        return f"{self.efeito} — convocação {self.convocacao_id} na {self.publicacao_id}"


class DocumentoDaPublicacaoDeConvocados(_AppendOnly):
    """Os bytes do documento oficial, gerados uma vez dos bytes do ato (149, FR-5710).

    O molde de `DocumentoDoResultado`: tabela própria, para a ausência de documento ser a ausência
    de linha, e o resumo como integridade — dois documentos idênticos são legítimos.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    publicacao = models.OneToOneField(
        PublicacaoDeConvocados, on_delete=models.PROTECT, related_name="documento"
    )
    bytes = models.BinaryField()
    content_type = models.CharField(max_length=100, default="application/pdf")
    documento_hash = models.CharField(max_length=64)

    def __str__(self):
        return f"Documento de {self.publicacao_id}"

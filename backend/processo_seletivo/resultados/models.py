"""O Resultado da Etapa: a consequência administrativa de uma Avaliação concluída.

Nasce e não muda mais. É a fronteira em que a `012` parou de propósito — ela executa avaliações e
não diz o que fazer com elas — e é o agregado sobre o qual a classificação, a publicação e o
recurso serão construídos depois.

**Ele nasce de duas origens, e essa é a invariante I-1 do briefing dita em coluna.** `AVALIACAO`
é o que existia: a Etapa foi avaliada, e o Resultado copia a conclusão. `OCORRENCIA` é o desfecho
de quem **não foi avaliado** — faltou à entrevista, descumpriu pré-requisito, não compareceu ao
procedimento de verificação —, constatado pela presidência. Não é conclusão decisória: avaliar não
é decidir, e ninguém julgou quem não compareceu (D-1).

**O que ele não guarda.** Nem nota mínima, nem pontuação máxima, nem caráter da Etapa. A versão
normativa, sim: sem Avaliação não há `avaliacao__versao` a percorrer, e o Resultado por Ocorrência
ficaria sem a norma que o fundamentou — contra I-2, que exige o resultado reproduzível a partir das
regras que o produziram. Guardá-la só no ramo sem Avaliação criaria duas formas de responder à
mesma pergunta, então ela é campo do Resultado, exigido sempre, e a trigger confere que ela
coincide com a da Avaliação quando há Avaliação (D-1).

**O que ele guarda de redundante, e por quê.** `inscricao` e `etapa_id` sustentam a unicidade que é
a invariante central da feature, e unicidade precisa ser constraint. `edital` acompanha `etapa_id`
pelo padrão que `AlocacaoEtapa` já usa. `pontuacao` descreve o **Resultado**, e não a fonte: a V1 a
copia porque consolida leitura única, e a regra de combinação que vier depois não necessariamente
copiará. Nenhum dos quatro é confiado a promessa de código — a trigger `resultado_etapa_coerente`
os confere contra a Avaliação fonte no `INSERT`.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.avaliacoes.domain.formas import Forma, Sentido
from processo_seletivo.avaliacoes.models import Avaliacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.resultados.managers import VigentesManager


class ResultadoEtapa(models.Model):
    class Consequencia(models.TextChoices):
        HABILITADA = "HABILITADA"
        ELIMINADA = "ELIMINADA"
        # **A terceira, e ela não é nem uma nem outra** (164, D-003). O desfecho desfavorável numa
        # Etapa restrita que declara "retira da reserva": a inscrição deixa a lista reservada da
        # sua Modalidade e continua na ampla. Guardá-la como `ELIMINADA` e ler o efeito no Edital
        # deixaria o Resultado mentindo por si, e todo leitor que compara com `ELIMINADA`
        # continuaria eliminando em silêncio — o guardião `test_leitores_da_consequencia.py`
        # cobra que cada leitor diga o que faz com ela (FR-7018).
        RETIRADA_DA_RESERVA = "RETIRADA_DA_RESERVA", "Retirada da reserva"

    class Origem(models.TextChoices):
        """De onde veio a evidência do desfecho — e **não** o que ele decidiu.

        Discriminador, e não entidade própria de Ocorrência. Uma entidade seria mais expressiva e
        criaria estrutura antes da regra que a consome: há um consumidor só, e ele cabe aqui.
        Quando houver ocorrência que precise de ciclo de vida próprio — contestada, revista,
        anulada —, a entidade nasce com o caso que a justifica (D-1).
        """

        AVALIACAO = "AVALIACAO"
        OCORRENCIA = "OCORRENCIA"
        # **`REGULARIZACAO` é a quinta linha, e ela chegou com a `019`.** O indeferido convocado
        # para corrigir a documentação e que corrige tem o Resultado **sucedido** pelo mecanismo
        # que a `018` deixou — e não por um caminho próprio de habilitação, que seria invisível
        # para a contagem da `016` (019, D-008, R-005).
        #
        # A fonte jurídica dela **não é uma `DecisaoRecurso`**: ninguém interpôs recurso. Reusar
        # aquela FK com um recurso sintético registraria um recurso que não existiu — o mesmo tipo
        # de mentira que a `018` recusou ao proibir Resultado por recurso citando Avaliação
        # inexistente.
        REGULARIZACAO = "REGULARIZACAO"
        # **`RECURSO` é a terceira, e ela não cita Avaliação nenhuma.** A decisão recursal pode
        # fixar a consequência e, quando aplicável, a pontuação corrigida — e nesse caminho a
        # fonte jurídica é a decisão, não uma avaliação. Sintetizar uma `Avaliacao` para
        # satisfazer o esquema mentiria sobre a origem, pela mesma razão que a D-1 recusou
        # registrar a ausência como conclusão decisória (018, decisão C §1.2).
        RECURSO = "RECURSO"
        # **`DELIBERACAO` é a sexta, e ela cita vários pareceres** (165, T-005, D-006). O Resultado
        # de uma Etapa colegiada não tem uma Avaliação fonte: tem N, combinadas pela regra que o
        # Edital publicou. Apontar `avaliacao` para uma delas seria escolher qual valeu; os
        # pareceres moram em `ParecerDaDeliberacao`, e a origem diz, por si, a quem lê o Resultado
        # que a fonte é outra.
        DELIBERACAO = "DELIBERACAO"

    # `objects` continua vendo **tudo**, superados inclusive: a reprodução histórica depende
    # disso. `vigentes` é o caminho de toda leitura de efeito — progressão, participação,
    # prontidão, consolidação, classificação e divulgação (018, T-004).
    objects = models.Manager()
    vigentes = VigentesManager()

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inscricao = models.ForeignKey(Inscricao, on_delete=models.PROTECT, related_name="resultados")
    edital = models.ForeignKey(Edital, on_delete=models.PROTECT, related_name="resultados")
    # Identidade da Etapa no **conteúdo publicado**, e não chave estrangeira para a linha de
    # elaboração: existe Etapa real no Edital vigente sem linha correspondente, porque a
    # Retificação sabe acrescentar item a coleção e não escreve de volta em `editais`. É a mesma
    # decisão que a 011 e a 012 tomaram, pelo mesmo motivo.
    etapa_id = models.UUIDField()
    origem = models.CharField(max_length=20, choices=Origem.choices)
    # `OneToOne` porque uma Avaliação fundamenta no máximo um Resultado — a recíproca da unicidade
    # do par. `PROTECT` porque apagar a fonte deixaria o Resultado sem origem identificável.
    # `resultado_da_etapa`, e não `resultado`: o nome do agregado é `ResultadoEtapa`, e a 012
    # guarda um teste que recusa qualquer campo chamado `resultado` na Avaliação. Aquele guard
    # existe para impedir que a **012** volte a calcular consequência, e uma relação reversa
    # apontando para outro app não é isso — o nome preciso o satisfaz sem enfraquecê-lo.
    #
    # **Anulável desde D-1**, e a nulabilidade é amarrada a `origem` por constraint e por trigger:
    # nula quando a origem é Ocorrência, presente quando é Avaliação. `null=True` sozinho abriria
    # o Resultado sem fonte e sem constatação, que não é nenhuma das duas coisas.
    avaliacao = models.OneToOneField(
        Avaliacao,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="resultado_da_etapa",
    )
    # A norma que fundamentou o desfecho — a da Avaliação fonte, quando há uma; a vigente no
    # instante do ato, quando a presidência constata a ocorrência. Campo do Resultado, e não
    # caminho até a fonte, porque no ramo sem Avaliação não há caminho (D-1, I-2).
    versao = models.ForeignKey(
        VersaoConsolidada, on_delete=models.PROTECT, related_name="resultados"
    )
    # A forma sob a qual a fonte foi concluída, copiada com ela. O Resultado guarda a conclusão
    # **conforme a forma**, e não uma nota sempre: a Etapa decisória não produz número nenhum, e
    # inventar um seria afirmar uma grandeza que o Edital não publicou (012, D-008; 013, D-008).
    #
    # **Vazia na Ocorrência**, e a ausência é a afirmação certa: ela não pontua, não registra
    # sentido e não tem forma — não houve conclusão sob forma nenhuma. Carimbar `DECISORIA` diria
    # que alguém avaliou quem não compareceu (D-1).
    forma = models.CharField(max_length=20, choices=Forma.choices, blank=True, default="")
    pontuacao = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
    sentido = models.CharField(max_length=20, choices=Sentido.choices, blank=True, default="")
    consequencia = models.CharField(max_length=20, choices=Consequencia.choices)
    # A causa da consequência, em texto exibível. Consequência sem causa é rótulo: quem consulta
    # precisa ler "pontuação inferior à nota mínima da Etapa (55,0000 < 60,0000)", e não apenas
    # "eliminada".
    motivo = models.TextField()
    consolidado_em = models.DateTimeField()
    # Identificador estável, e não referência ao vínculo: a autoria é histórica e sobrevive à saída
    # da pessoa da comissão, como a `Avaliacao.concluida_por` da 012.
    consolidado_por = models.CharField(max_length=255)
    # **A sucessão que faltava a este elo.** `AtoDeOrdenacao` e `PublicacaoResultado` já usam esta
    # forma; o `ResultadoEtapa` era o único da cadeia sem ela, e é a lacuna que a 018 fecha. O
    # Resultado superado **não** é alterado, anulado nem apagado: nasce outra linha, que o cita.
    # Vigente é quem ninguém sucedeu — e não há coluna de vigência a alternar, pela mesma razão
    # que não há nas outras duas (018, decisão C §1.1).
    resultado_anterior = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="sucessor",
    )
    motivo_da_superacao = models.TextField(blank=True, default="")
    # A fonte jurídica do sucessor, obrigatória em **todo** sucessor, qualquer que seja a origem.
    # Declarada como *string* porque `recursos` importa este módulo: é a referência tardia que
    # quebra o ciclo em Python, enquanto o grafo de migrations o quebra por granularidade
    # (018, T-001).
    decisao = models.ForeignKey(
        "recursos.DecisaoRecurso",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="resultados",
    )
    # A fonte jurídica do sucessor **por regularização**: o desfecho da convocação que a registrou
    # (019, R-005). Presente nessa origem e nula em todas as outras.
    #
    # **Identidade opaca, e não FK — e a diferença é a feature inteira.** Uma FK daqui para
    # `convocacao` inverteria a dependência no grafo de migrations, e `resultados` passaria a não
    # migrar sem a `019`. É o mesmo recurso que `ocupacao.EfeitoDeOcupacao` usa para o ato de
    # origem, e pela mesma razão.
    #
    # **A integridade referencial existe, e vem do outro lado**: `DesfechoDaConvocacao` tem FK
    # `resultado_sucessor` para esta tabela, e o desfecho e o Resultado nascem na mesma transação.
    # O par é mutuamente referente, com a chave estrangeira no lado que **pode** depender.
    desfecho_de_convocacao_id = models.UUIDField(null=True, blank=True)
    # **A regra e a contagem da deliberação** (165, FR-7065), presentes só nessa origem. A regra na
    # grafia publicada, como a versão que a contém; a contagem para o motivo, a conferência e a
    # reprodução, e para o gatilho que a confere contra os pareceres ligados (T-006).
    # `db_default` além de `default`: quem grava por SQL cru — os testes de imutabilidade, e quem
    # chegue por fora — não conhece a coluna, e o vazio é o que ela significa fora da deliberação.
    regra_de_deliberacao = models.CharField(max_length=40, blank=True, default="", db_default="")
    favoraveis = models.PositiveSmallIntegerField(null=True, blank=True)
    desfavoraveis = models.PositiveSmallIntegerField(null=True, blank=True)
    # **O grupo de prioridade que a documentação comprova** (204, FR-10824), só no Resultado da
    # Etapa que o Edital indicou para isso. Nulo quer dizer "comprovou o declarado" — e é o que todo
    # Resultado anterior à feature diz. Consequência do Resultado, e não ato próprio: herda dele a
    # autoria, o motivo, o recurso e a sucessão (research T-006).
    grupo_comprovado_id = models.UUIDField(null=True, blank=True)
    # Por que a documentação não comprova o declarado, nas palavras de quem consolidou. **Coluna
    # própria, e não uma frase a mais em `motivo`**: aquele diz a consequência e sai da regra
    # publicada; este é juízo de pessoa, e quem publica lista nunca pode levá-lo junto (LGPD).
    motivo_do_grupo = models.TextField(blank=True, default="", db_default="")

    class Meta:
        constraints = [
            # **O par que a 015 e a 017 já escreveram duas vezes**, aplicado ao terceiro elo.
            # A unicidade incondicional daria lugar a nada: ela impedia qualquer segundo
            # Resultado, superador ou não. Agora ela é da **raiz**, e o sucessor tem a sua.
            models.UniqueConstraint(
                fields=["inscricao", "etapa_id"],
                condition=Q(resultado_anterior__isnull=True),
                name="uq_resultado_raiz_por_par",
            ),
            # A corrida "dois deferimentos sobre o mesmo Resultado" é resolvida **aqui**, e não
            # por leitura prévia — como `uq_ato_sucessor_unico` já resolve a emissão simultânea
            # de dois sucessores do mesmo ato. Ler o vigente antes de gravar é conforto de
            # mensagem de erro, e não garantia.
            models.UniqueConstraint(
                fields=["resultado_anterior"],
                condition=Q(resultado_anterior__isnull=False),
                name="uq_resultado_sucessor_unico",
            ),
            models.CheckConstraint(
                condition=Q(resultado_anterior__isnull=True) | ~Q(motivo_da_superacao=""),
                name="ck_superacao_com_motivo",
            ),
            # **Bidirecional de propósito**: sucessor sem decisão seria superação sem fundamento,
            # e raiz com decisão seria consolidação disfarçada de julgamento. É a única constraint
            # que amarra a decisão ao sucessor — e é por isso que `ck_resultado_origem` **não
            # menciona `decisao`**: mencioná-la nos dois lugares foi o que tornou o sucessor por
            # reavaliação impossível de existir.
            models.CheckConstraint(
                condition=(
                    Q(
                        resultado_anterior__isnull=True,
                        decisao__isnull=True,
                        desfecho_de_convocacao_id__isnull=True,
                    )
                    | Q(
                        resultado_anterior__isnull=False,
                        decisao__isnull=False,
                        desfecho_de_convocacao_id__isnull=True,
                    )
                    | Q(
                        resultado_anterior__isnull=False,
                        decisao__isnull=True,
                        desfecho_de_convocacao_id__isnull=False,
                    )
                ),
                name="ck_sucessor_cita_decisao",
            ),
            # `TextChoices` valida no formulário e no `full_clean`, e **não** cria constraint:
            # `bulk_create`, SQL direto ou código futuro gravariam qualquer texto. Num registro
            # append-only isso é pior que em qualquer outro — a consequência inválida entraria uma
            # vez e ficaria, porque nada a corrige depois.
            models.CheckConstraint(
                condition=Q(consequencia__in=("HABILITADA", "ELIMINADA", "RETIRADA_DA_RESERVA")),
                name="ck_resultado_consequencia",
            ),
            models.CheckConstraint(condition=~Q(motivo=""), name="ck_resultado_motivo_presente"),
            # A origem amarrada ao que ela implica. Sem isto, `null=True` em `avaliacao` seria uma
            # permissão solta: uma linha `AVALIACAO` sem fonte, ou uma `OCORRENCIA` com fonte,
            # atravessaria — e a trigger, que confere a fonte, não tem o que conferir num nulo que
            # a coluna passou a admitir. `forma` entra aqui porque ela é o que distingue "não
            # houve conclusão" de "houve, e sob esta forma" (D-1).
            models.CheckConstraint(
                # Literais, como `ck_resultado_consequencia` ao lado: `Origem` é classe aninhada
                # e não está em escopo dentro de `Meta`.
                # **Cinco linhas legítimas, e só cinco** (018, data-model §6.1; 019, R-005):
                #
                #   raiz por avaliação      AVALIACAO  · avaliação sim · anterior não
                #   sucessor por reavaliação AVALIACAO · avaliação sim · anterior sim
                #   raiz por ocorrência     OCORRENCIA · avaliação não · anterior não
                #   sucessor por recurso    RECURSO   · avaliação não · anterior sim · decisão
                #   sucessor por regularização        · avaliação não · anterior sim · desfecho
                #
                # O ramo de `AVALIACAO` **não fala de `decisao` nem de `resultado_anterior`**: ele
                # serve às duas linhas de avaliação, e amarrar a decisão aqui tornaria o sucessor
                # por reavaliação insatisfazível. As condições sobre `resultado_anterior` nos
                # outros dois ramos são o que barra as duas linhas que não existem — raiz por
                # recurso e sucessor por ocorrência.
                condition=Q(origem="AVALIACAO", avaliacao__isnull=False) & ~Q(forma="")
                | Q(
                    origem="OCORRENCIA",
                    avaliacao__isnull=True,
                    forma="",
                    resultado_anterior__isnull=True,
                )
                | Q(
                    origem="RECURSO",
                    avaliacao__isnull=True,
                    resultado_anterior__isnull=False,
                )
                # **A quinta linha, e ela foi acrescentada — não afrouxada** (019, R-005). O
                # sucessor por regularização não cita Avaliação e não cita decisão recursal: a
                # fonte dele é o desfecho da convocação, e `ck_sucessor_cita_decisao` exige que
                # **alguma** fonte esteja lá. Admitir sucessor sem fonte nenhuma destruiria a
                # garantia que aquela constraint existe para dar.
                | Q(
                    origem="REGULARIZACAO",
                    avaliacao__isnull=True,
                    resultado_anterior__isnull=False,
                )
                # **A sexta linha, a raiz por deliberação** (165, T-005). Não cita Avaliação —
                # cita N pareceres, em `ParecerDaDeliberacao` — e não é sucessora: a reavaliação
                # colegiada não existe nesta entrega (D-007).
                | Q(
                    origem="DELIBERACAO",
                    avaliacao__isnull=True,
                    resultado_anterior__isnull=True,
                    forma=Forma.DECISORIA,
                ),
                name="ck_resultado_origem",
            ),
            # **O que a deliberação carrega, e só ela** (165, data-model). Regra e contagem fora
            # da deliberação seriam um Resultado afirmando uma votação que não houve; dentro dela,
            # a ausência seria uma deliberação que não se reproduz.
            models.CheckConstraint(
                condition=Q(
                    origem="DELIBERACAO",
                    favoraveis__isnull=False,
                    desfavoraveis__isnull=False,
                )
                & ~Q(regra_de_deliberacao="")
                | ~Q(origem="DELIBERACAO")
                & Q(regra_de_deliberacao="", favoraveis__isnull=True, desfavoraveis__isnull=True),
                name="ck_resultado_deliberacao",
            ),
            # O que a coluna `NOT NULL` garantia sozinha, dito agora por forma. A trigger confere o
            # Resultado contra a fonte; esta confere que ele é internamente coerente, e as duas
            # precisam existir — a trigger sozinha aprovaria uma linha sem forma se a fonte também
            # não a tivesse, e num registro append-only o inválido entra uma vez e fica.
            #
            # **O terceiro ramo é o das três ausências**, e ele serve a dois casos. A Ocorrência
            # não pontua e não registra sentido — o Edital não publicou grandeza nenhuma para quem
            # não compareceu, e a linha não pode afirmar uma (D-1). E o Resultado por recurso pode
            # ser um **desfecho sem grandeza**: o recurso contra Ocorrência que a decisão acolhe
            # sem que ninguém tenha avaliado nada (018, FR-059).
            #
            # **Esta constraint não mudou com a 018, e é o desenho certo.** Ela diz se a linha é
            # internamente coerente *dada a sua forma*; quem diz **qual forma cada origem admite**
            # é `ck_resultado_origem`. Duplicar a origem aqui repetiria a regra em dois lugares —
            # que é exatamente o erro que a matriz acima corrigiu.
            models.CheckConstraint(
                condition=Q(forma=Forma.PONTUADA, pontuacao__isnull=False, sentido="")
                | Q(forma=Forma.DECISORIA, pontuacao__isnull=True, sentido__in=Sentido.values)
                | Q(forma="", pontuacao__isnull=True, sentido=""),
                name="ck_resultado_completo_por_forma",
            ),
            models.CheckConstraint(
                condition=~Q(consolidado_por=""), name="ck_resultado_autor_presente"
            ),
            # Rebaixar sem dizer por quê não é decisão que se possa recorrer (204, FR-10825).
            models.CheckConstraint(
                condition=Q(grupo_comprovado_id__isnull=True, motivo_do_grupo="")
                | Q(grupo_comprovado_id__isnull=False) & ~Q(motivo_do_grupo=""),
                name="ck_resultado_grupo_com_motivo",
            ),
        ]
        indexes = [models.Index(fields=["edital", "etapa_id"])]

    def __str__(self):
        return f"{self.inscricao_id} — {self.consequencia}"

    def save(self, *args, **kwargs):
        """Cria, e nunca atualiza.

        Primeira das três camadas do regime append-only; as outras duas são a trigger e o
        privilégio negado ao papel de runtime. Três porque cada uma cobre um caminho: esta cobre o
        ORM, a trigger cobre quem chega por fora, e o privilégio cobre quem chega com o cliente do
        banco na mão.
        """
        if not self._state.adding:
            raise ValueError("Resultado da Etapa é imutável: consolidar acontece uma vez.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError(
            "Resultado da Etapa não é excluído: ele é a consequência registrada de um ato."
        )


class ParecerDaDeliberacao(models.Model):
    """Um parecer que formou a deliberação de um Resultado (165, FR-7065, T-005).

    **Append-only**, nas três camadas de sempre: `save` só cria, o gatilho recusa `UPDATE` e
    `DELETE`, e o papel de runtime não tem o privilégio. A Avaliação é **única** na tabela, e o
    gatilho a recusa também quando ela já é a `avaliacao` de algum Resultado: um parecer fundamenta
    no máximo um Resultado, nos dois ramos, como uma Avaliação sempre fundamentou.

    A coerência que a chave estrangeira não diz — a Avaliação concluída, da mesma inscrição, do
    mesmo Edital e da mesma Etapa — é do gatilho `parecer_da_deliberacao_coerente`; a contagem
    contra o Resultado, do gatilho adiável `resultado_deliberado_completo` (T-006).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resultado = models.ForeignKey(
        ResultadoEtapa, on_delete=models.PROTECT, related_name="pareceres_da_deliberacao"
    )
    avaliacao = models.OneToOneField(
        Avaliacao, on_delete=models.PROTECT, related_name="deliberacao"
    )

    class Meta:
        db_table = "resultados_parecer_da_deliberacao"

    def __str__(self):
        return f"{self.resultado_id} — {self.avaliacao_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValueError("O parecer da deliberação é imutável.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("O parecer da deliberação não é excluído: ele fundamenta um Resultado.")

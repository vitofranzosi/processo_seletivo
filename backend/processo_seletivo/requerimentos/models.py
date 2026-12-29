"""O Requerimento de Matrícula e a base de referência de CEP.

**Uma entidade, e não três.** O endereço não tem ciclo de vida próprio, não é lista e não é
compartilhado com ninguém: uma entidade `Endereco` acrescentaria identidade e junção a um objeto
que nunca é endereçado sozinho. É a recusa que a `019` escreveu sobre a vaga individual e a `013`
sobre a ocorrência — a entidade nasce quando nasce a regra que a consome.

**Nenhum JSON e nenhum campo livre de configuração.** O conjunto é institucional e estável: o 46, o
58, o 69, o 77 e o 78 pedem os mesmos dados. Diferença pequena entre Editais não justifica
construtor de formulário — é a mesma recusa que o `DocumentoExigido` já registra ao admitir só
Perfil e modalidade como restrição.

**O que não existe aqui é requisito, e não esquecimento** (`FR-382`, `FR-391`): não há foto, tipo
sanguíneo, número de filhos, profissão, condição de trabalhador, composição do domicílio, telefone
residencial, latitude nem longitude. Oito informações do formulário em papel não são coletadas por
não terem finalidade demonstrada, e as coordenadas são recalculáveis a partir do CEP guardado.

**Esta tabela NÃO entra em `TABELAS_APPEND_ONLY`.** Ela muda legitimamente enquanto é rascunho,
exatamente como `Inscricao` e `Retificacao`, que a política de privilégios exclui de propósito: a
imutabilidade aqui é **condicional ao estado**, e privilégio de tabela não sabe ler estado. É por
isso que a garantia depois do envio é **gatilho** (migration `0002`), e não privilégio.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.requerimentos.domain import menoridade, nomes


def _escolhas(valores):
    return [(valor, valor) for valor in valores]


class RequerimentoDeMatricula(models.Model):
    """O que a pessoa declara para que a candidatura vire dado apto à matrícula.

    **Uma raiz por Inscrição, e a correção é sucessão.** Enviado, o requerimento é peça de ato
    administrativo — a análise documental o lê, e o indeferimento se funda nele. Alterá-lo
    reescreveria o que fundamentou uma decisão já tomada. Mas proibir a correção sem mais nada abre
    um beco que o 77/2026 (8.2) percorre: quem é convocado **para regularizar** o indeferimento
    precisa poder corrigir. Por isso o sucessor existe, e por isso ele só nasce sob chamada em
    aberto (`FR-408`) — sem essa porta, sucessão seria edição com outro nome.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # `PROTECT`: a Inscrição não desaparece sob o requerimento que a cita.
    inscricao = models.ForeignKey(Inscricao, on_delete=models.PROTECT, related_name="requerimentos")
    status = models.CharField(
        max_length=20, choices=_escolhas(nomes.ESTADOS), default=nomes.RASCUNHO
    )
    disponibilizado_em = models.DateTimeField()
    enviado_em = models.DateTimeField(null=True, blank=True)
    revision = models.PositiveBigIntegerField(default=1)
    created_at = models.DateTimeField()

    # --- Sucessão ---------------------------------------------------------------------------
    requerimento_anterior = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessores"
    )
    # **Qual chamada autorizou.** Preenchida também na raiz aberta por convocação, e não só no
    # sucessor: é o que torna reconstituível qual convocação abriu aquele requerimento (`FR-408`).
    convocacao_autorizadora = models.ForeignKey(
        Convocacao, null=True, blank=True, on_delete=models.PROTECT, related_name="requerimentos"
    )

    # --- Pessoa -----------------------------------------------------------------------------
    # **Anulável, e o rascunho é a razão.** Obrigatório aqui significa *obrigatório para enviar*,
    # e não *obrigatório para existir*: a pessoa preenche um formulário de vinte campos em mais de
    # uma sessão, e um rascunho que não pode nascer vazio não é rascunho. A completude do envio é
    # dita na `ck_requerimento_enviado_completo` e na validação do comando — é a mesma repartição
    # que `Inscricao` faz entre `blank=True` nos campos e o `CHECK` que só morde em `SUBMETIDA`.
    data_de_nascimento = models.DateField(null=True, blank=True)
    municipio_natal = models.CharField(max_length=120, blank=True, default="")
    uf_natal = models.CharField(max_length=2, blank=True, default="")
    # **Lista fechada desde a `031`** (`D-008`), e a razão de ela ter sido texto livre expirou: o
    # comentário anterior dizia que "o código institucional de nacionalidade é da exportação, e o
    # domínio não o conhece" — a exportação deixou de ser hipótese, e com ela some o motivo de
    # manter aberto o único campo de lista desta feature que não era lista. Fechá-la elimina
    # *"Brasilera"* e *"BRASIL"* como valores possíveis.
    #
    # **Dois valores, e não uma tabela de países** (`031`, §8): cadastrar nacionalidade está fora
    # de escopo, e `BR` é o único código que a amostra do Registro Acadêmico prova. Quem declara
    # outro país sai com a coluna vazia e **nomeado no relatório de lacunas** (`FR-453`) — nunca
    # com um código de país inventado.
    #
    # **O que já foi declarado em texto livre continua como está.** A migration `0005` reconhece as
    # grafias de Brasil e preserva o resto: requerimento enviado é imutável, e converter à força
    # apagaria a declaração de quem já enviou.
    nacionalidade = models.CharField(
        max_length=60, choices=_escolhas(nomes.NACIONALIDADES_GRAVADAS), blank=True, default=""
    )
    # O país do estrangeiro, no código da ISO 3166-1, e `""` para os demais (242, FR-14422).
    pais_da_nacionalidade = models.CharField(max_length=8, blank=True, default="")
    sexo = models.CharField(max_length=1, choices=_escolhas(nomes.SEXOS))
    cor_raca = models.CharField(
        max_length=20, choices=_escolhas(nomes.CORES), blank=True, default=""
    )
    estado_civil = models.CharField(
        max_length=20, choices=_escolhas(nomes.ESTADOS_CIVIS), blank=True, default=""
    )
    # `""` é ausência **declarada**, e ela não impede o envio (`FR-384`): pai não declarado é
    # situação comum e legítima, e travar o envio por isso inventaria exigência que Edital nenhum
    # faz.
    nome_da_mae = models.CharField(max_length=255, blank=True, default="")
    nome_do_pai = models.CharField(max_length=255, blank=True, default="")

    # --- Responsável legal (242) --------------------------------------------------------------
    # **Vazios no maior, sempre**: o comando os limpa no envio (FR-14451). É dado de terceiro, e só
    # existe enquanto o ato precisa dele.
    responsavel_nome = models.CharField(max_length=255, blank=True, default="")
    # Só algarismos, como o título: uma forma na coluna, a pontuação na leitura.
    responsavel_cpf = models.CharField(max_length=11, blank=True, default="")
    responsavel_vinculo = models.CharField(
        max_length=10, choices=_escolhas(menoridade.VINCULOS), blank=True, default=""
    )
    responsavel_telefone = models.CharField(max_length=30, blank=True, default="")
    # **Declaração, e não fato** (FR-14471): troca o que se pede, e não dispensa ninguém.
    emancipado = models.BooleanField(default=False)
    # A idade do dia do envio, gravada nele (FR-14450). Nulo no rascunho e no que se enviou antes da
    # `242`, que não perguntava.
    menor_no_envio = models.BooleanField(null=True, blank=True)

    # --- Documento de identidade ------------------------------------------------------------
    rg = models.CharField(max_length=30, blank=True, default="")
    rg_orgao_emissor = models.CharField(max_length=30, blank=True, default="")
    rg_expedido_em = models.DateField(null=True, blank=True)
    # **Os três eleitorais entram porque passaram a ter destino demonstrado** (`031`, `D-007`), e é
    # o teste da minimização sendo satisfeito, não contornado: a `FR-382` recusa oito informações
    # *"nenhuma com destino na saída ou cláusula de Edital que a consuma"*, e estes não estão
    # naquela lista — eles só não tinham consumidor. O formato de importação do Registro Acadêmico
    # é a finalidade institucional que faltava.
    #
    # **Guardados sem pontuação, como o CEP** (`FR-387`): uma forma só na coluna, pontuada na
    # saída. O título tem 12 dígitos; a zona e a seção são guardadas já completadas com zeros à
    # esquerda, de modo que a coluna nunca admita `34` e `034` como duas grafias do mesmo número.
    #
    # **Não entram em `OBRIGATORIOS_PARA_ENVIAR`**: o contrato de saída prevê as três colunas
    # vazias na ausência, e exigi-las travaria o envio de quem não tem o documento em mãos por uma
    # exigência que Edital nenhum faz.
    titulo_eleitoral = models.CharField(max_length=12, blank=True, default="")
    zona_eleitoral = models.CharField(max_length=3, blank=True, default="")
    secao_eleitoral = models.CharField(max_length=4, blank=True, default="")

    # --- Contato ----------------------------------------------------------------------------
    # Pré-preenchido do telefone da Inscrição, que **congelou na submissão** e pode ter meses: ele
    # entra como ponto de partida a confirmar, nunca como verdade (`FR-379`).
    telefone_celular = models.CharField(max_length=30, blank=True, default="")

    # --- Acolhimento ------------------------------------------------------------------------
    # **Distinto da modalidade PcD** (`FR-385`): aquela é cota, com comprovação e análise; esta é
    # informação de acolhimento. Confundi-las faria a ausência de necessidade contradizer a cota
    # deferida.
    necessidade_especifica = models.TextField(blank=True, default="")

    # --- Renda ------------------------------------------------------------------------------
    # **Mede a soma da família**, e o destino significa per capita. A divergência é conhecida,
    # decidida e registrada no contrato de saída (`R-7`); não há conversão a fazer.
    #
    # **Não se pergunta mais desde a `242`** (D-001, D-002). Fica para o que já foi enviado dizer o
    # que a pessoa declarou; a resposta de agora é a de baixo.
    renda_familiar_faixa = models.CharField(
        max_length=24, choices=_escolhas(nomes.FAIXAS_DE_RENDA), blank=True, default=""
    )
    renda_por_pessoa_faixa = models.CharField(
        max_length=24, choices=_escolhas(nomes.FAIXAS_DE_RENDA), blank=True, default=""
    )

    # --- Endereço ---------------------------------------------------------------------------
    cep = models.CharField(max_length=8, blank=True, default="")
    logradouro = models.CharField(max_length=255, blank=True, default="")
    # `""` admitido: "s/n" existe, e um número obrigatório obrigaria a inventá-lo.
    numero = models.CharField(max_length=20, blank=True, default="")
    complemento = models.CharField(max_length=120, blank=True, default="")
    bairro = models.CharField(max_length=120, blank=True, default="")
    municipio = models.CharField(max_length=120, blank=True, default="")
    uf = models.CharField(max_length=2, blank=True, default="")
    # **Nunca digitado pelo candidato** (`FR-388`), e `""` quando o CEP não foi reconhecido
    # (`FR-390`). Indisponibilidade da referência não impede preenchimento, envio, inscrição nem
    # matrícula: serviço externo é auxiliar, e não porta de entrada.
    codigo_ibge = models.CharField(max_length=7, blank=True, default="")
    endereco_conferido_por_referencia = models.BooleanField(default=False)

    # --- Aceite -----------------------------------------------------------------------------
    versao_aceita = models.ForeignKey(
        VersaoConsolidada,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="requerimentos_aceitos",
    )
    # O resumo do texto **exibido**, e não do texto de hoje: retificar a declaração depois não pode
    # reescrever o que a pessoa leu (`FR-393`).
    declaracao_hash = models.CharField(max_length=64, blank=True, default="")
    declaracao_aceita_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            # **Parciais, e as duas metades não são redundantes.** No PostgreSQL dois `NULL` não
            # colidem: uma restrição total sobre `inscricao` impediria o sucessor de existir, e uma
            # sobre `requerimento_anterior` colidiria entre todas as raízes. É a cirurgia que a
            # `019` documentou em `uq_convocacao_raiz_por_recorte`.
            models.UniqueConstraint(
                fields=["inscricao"],
                condition=Q(requerimento_anterior__isnull=True),
                name="uq_requerimento_raiz_por_inscricao",
            ),
            models.UniqueConstraint(
                fields=["requerimento_anterior"],
                condition=Q(requerimento_anterior__isnull=False),
                name="uq_requerimento_sucessor_unico",
            ),
            # Sucessor sem convocação autorizadora seria edição com outro nome (`FR-408`).
            models.CheckConstraint(
                condition=Q(requerimento_anterior__isnull=True)
                | Q(convocacao_autorizadora__isnull=False),
                name="ck_requerimento_sucessor_autorizado",
            ),
            # O que "enviado" significa, dito no banco — o molde de
            # `ck_inscricao_submetida_completa`. Sem instante, versão, resumo e aceite, o estado não
            # é alcançável (`FR-394`), e a garantia não depende de a aplicação lembrar.
            models.CheckConstraint(
                condition=Q(status=nomes.RASCUNHO)
                | Q(
                    status=nomes.ENVIADO,
                    enviado_em__isnull=False,
                    versao_aceita__isnull=False,
                    declaracao_aceita_em__isnull=False,
                    # A data de expedição do RG saiu daqui com a `242` (FR-14440): o CPF já
                    # identifica, e os três dados do RG passaram a facultativos.
                    data_de_nascimento__isnull=False,
                )
                & ~Q(declaracao_hash=""),
                name="ck_requerimento_enviado_completo",
            ),
            models.CheckConstraint(
                condition=Q(status__in=list(nomes.ESTADOS)), name="ck_requerimento_status"
            ),
            # O menor enviado tem responsável, ou se declarou emancipado; o maior não tem nem um nem
            # outro (242, FR-14451). No banco, porque é o que sustenta a validade do ato.
            models.CheckConstraint(
                condition=Q(status=nomes.RASCUNHO)
                | Q(menor_no_envio__isnull=True)
                | (
                    Q(menor_no_envio=False, emancipado=False, responsavel_nome="")
                    & Q(responsavel_cpf="", responsavel_vinculo="", responsavel_telefone="")
                )
                | Q(menor_no_envio=True, emancipado=True, responsavel_nome="")
                | (
                    Q(menor_no_envio=True, emancipado=False)
                    & ~Q(responsavel_nome="")
                    & ~Q(responsavel_cpf="")
                    & ~Q(responsavel_vinculo="")
                ),
                name="ck_requerimento_responsavel_do_menor",
            ),
        ]
        indexes = [models.Index(fields=["inscricao", "status"])]

    def __str__(self):
        return f"Requerimento {self.id} — {self.inscricao_id}"

    def save(self, *args, **kwargs):
        """Enviado, não muda mais (`FR-396`).

        **Primeira camada, nunca a única.** A guarda da `Inscricao` declara, no próprio comentário,
        não ser garantia de banco — e foi esse o achado que trouxe o gatilho condicional da
        migration `0002`. Esta guarda recusa cedo, com mensagem legível; o gatilho recusa mesmo
        quem não passa por aqui.
        """
        self._recusar_se_enviado("alterado")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        self._recusar_se_enviado("excluído")
        return super().delete(*args, **kwargs)

    def _recusar_se_enviado(self, verbo):
        if self._state.adding:
            return
        anterior = (
            RequerimentoDeMatricula.objects.filter(pk=self.pk)
            .values_list("status", flat=True)
            .first()
        )
        if anterior == nomes.ENVIADO:
            raise TypeError(f"Requerimento de Matrícula enviado não é {verbo}.")


class CargaDeCep(models.Model):
    """Uma **geração** da base de referência de CEP, e qual delas vale agora.

    **Por que geração, e não substituição linha a linha.** A carga anterior fazia `upsert` em lotes
    sobre a mesma tabela. Duas consequências que só aparecem na operação recorrente: uma carga
    interrompida no meio deixava a base numa **mistura** — parte da versão nova, parte da velha, e
    nada dizendo qual linha era qual; e o CEP que a fonte **removeu** ficava para sempre, porque
    `upsert` nunca apaga o que não veio.

    A geração resolve as duas. A carga escreve num número novo, e só no fim — **numa transação** —
    a vigência muda de dono. Interrupção não ativa nada: a geração anterior continua inteira e
    respondendo. E a nova só tem o que a fonte mandou, de modo que o CEP removido some junto.

    **Uma vigente por vez, e isso é do banco.** Índice parcial único sobre `vigente`, e não promessa
    de código: duas gerações vigentes fariam a consulta devolver duas linhas para o mesmo CEP, e o
    que a tela mostraria dependeria da ordem do plano de execução.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Cresce a cada carga. Não é o identificador — é a **ordem**, que é o que quem opera lê.
    geracao = models.PositiveIntegerField(unique=True)
    # De onde veio, e o resumo do arquivo. É o que permite responder *"esta base é a de qual
    # instantâneo?"* sem abrir o banco, e o que o provisionamento confere para não recarregar o que
    # já está lá.
    origem = models.CharField(max_length=255)
    checksum = models.CharField(max_length=64)
    iniciada_em = models.DateTimeField()
    # Nulo enquanto a carga corre. **É o que distingue interrompida de concluída**, e é o que o
    # alerta de operação lê.
    concluida_em = models.DateTimeField(null=True, blank=True)
    linhas = models.PositiveIntegerField(default=0)
    vigente = models.BooleanField(default=False)
    # O que deu errado, quando deu. Vazio é o caso normal.
    falha = models.TextField(blank=True, default="")

    class Meta:
        verbose_name = "carga de CEP"
        verbose_name_plural = "cargas de CEP"
        constraints = [
            models.UniqueConstraint(
                fields=["vigente"],
                condition=Q(vigente=True),
                name="uq_carga_de_cep_vigente_unica",
            )
        ]
        indexes = [models.Index(fields=["-geracao"])]

    def __str__(self):
        return f"Geração {self.geracao} de CEPs ({self.linhas} linhas)"


class ReferenciaDeCep(models.Model):
    """O CEP e o que ele resolve — tabela de referência, e não dado de pessoa.

    **Não é dado pessoal**: nenhuma linha aqui se liga a candidato algum. É base pública carregada
    por comando, substituível por inteiro, e **ausente sem consequência** — a `FR-390` faz o sistema
    funcionar com a tabela vazia, e é isso que impede um serviço de referência de virar porta de
    entrada do processo.

    **Sem latitude e longitude** (`D-008`). A base de origem as oferece e adverte, ela própria, que
    a confiabilidade delas é variável — são montadas em três camadas, com raspagem como último
    recurso. Elas são recalculáveis a qualquer momento a partir do CEP guardado, e não têm
    consumidor nesta feature: guardar estrutura antes de existir a regra que a consome é o que
    este repositório já recusou ao modelar os campos descritivos do Perfil.
    """

    # **O CEP deixou de ser a chave primária** quando a carga passou a ser por geração: duas
    # gerações convivem durante a troca, e o mesmo CEP existe nas duas. A unicidade que interessa é
    # a do par, e ela está na `Meta`.
    carga = models.ForeignKey(CargaDeCep, on_delete=models.CASCADE, related_name="referencias")
    cep = models.CharField(max_length=8)
    # `""` para CEP de localidade, que não nomeia logradouro.
    logradouro = models.CharField(max_length=255, blank=True, default="")
    bairro = models.CharField(max_length=120, blank=True, default="")
    municipio = models.CharField(max_length=120)
    uf = models.CharField(max_length=2)
    # O que a `FR-388` consome. Vem do IBGE por meio da base de origem — e é o campo que justifica
    # carregar a base em vez de consultar serviço de terceiro a cada preenchimento.
    codigo_ibge = models.CharField(max_length=7, blank=True, default="")

    class Meta:
        verbose_name = "referência de CEP"
        verbose_name_plural = "referências de CEP"
        constraints = [
            models.UniqueConstraint(fields=["carga", "cep"], name="uq_referencia_de_cep_por_carga")
        ]
        # A consulta é sempre *"este CEP, na geração vigente"* — e nessa ordem, porque a carga
        # discrimina mais do que o CEP durante a convivência das duas gerações.
        indexes = [models.Index(fields=["carga", "cep"])]

    def __str__(self):
        return f"{self.cep} — {self.municipio}/{self.uf}"

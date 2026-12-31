import uuid

from django.db import models


class ProcessoSeletivo(models.Model):
    class Status(models.TextChoices):
        EM_ELABORACAO = "EM_ELABORACAO"
        ATIVO = "ATIVO"
        ENCERRADO = "ENCERRADO"
        CANCELADO = "CANCELADO"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    institution_scope = models.CharField(max_length=100)
    institutional_code = models.CharField(max_length=100)
    title = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.EM_ELABORACAO)
    revision = models.PositiveBigIntegerField(default=1)
    created_at = models.DateTimeField()
    created_by = models.CharField(max_length=255)
    last_changed_at = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["institution_scope", "institutional_code"],
                name="uq_processo_scope_institutional_code",
            )
        ]

    def __str__(self):
        return f"{self.institutional_code} — {self.title}"


class Edital(models.Model):
    class Status(models.TextChoices):
        EM_ELABORACAO = "EM_ELABORACAO"
        EM_REVISAO = "EM_REVISAO"
        HOMOLOGADO = "HOMOLOGADO"
        PUBLICADO = "PUBLICADO"
        ENCERRADO = "ENCERRADO"
        CANCELADO = "CANCELADO"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    processo = models.ForeignKey(ProcessoSeletivo, on_delete=models.PROTECT, related_name="editais")
    institution_scope = models.CharField(max_length=100)
    number = models.CharField(max_length=50)
    year = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.EM_ELABORACAO)
    revision = models.PositiveBigIntegerField(default=1)
    next_publication_order = models.PositiveBigIntegerField(default=1)
    # Quantas Inscrições um candidato pode ter **neste Edital**. Anulável, e a ausência significa
    # sem limite, que é o comportamento de hoje (D-3).
    #
    # **Do Edital, e não do Perfil.** A restrição existente é
    # `uq_inscricao_identidade_edital_perfil` — uma inscrição por Perfil, várias por Edital. Um teto
    # por Perfil com valor 1 repetiria essa constraint, e com valor maior descreveria o que ela
    # proíbe. O que os Editais 14 (7.8) e 57 exigem é uma por **Edital**, que é limite sobre o
    # total; e total é do certame, não de um dos Perfis dele. A constraint permanece: ela impede a
    # duplicata por Perfil, e este campo limita o total (015, FR-063).
    max_inscricoes_por_candidato = models.PositiveIntegerField(null=True, blank=True)
    # **Se este certame exige Requerimento de Matrícula, e quando** (029, `FR-368`, `FR-369`).
    #
    # **Vazio significa que este Edital não declarou** — nunca "faz do jeito comum". É a grafia que
    # `especie_de_reversao` e `forma_de_convocacao` já usam, e pela mesma razão: escolher um padrão
    # por omissão inventaria norma. No conteúdo publicado a ausência tem outra grafia — a chave
    # presente com `null` —, e as duas não se misturam: `""` é coluna, `null` é snapshot.
    #
    # **Do Edital, e não do Perfil.** O requerimento é o mesmo conjunto institucional para todo
    # Perfil do certame; repartir por Perfil criaria configuração sem caso.
    #
    # **É esta declaração que confina a feature a processos de alunos.** O sistema não tem taxonomia
    # de natureza do Processo, e criá-la seria inventar um eixo que nenhuma outra feature consome:
    # um Edital de tutores, bolsistas ou servidores simplesmente não declara, e nele a capacidade
    # não existe — não fica escondida, não fica desabilitada, não existe (029, `D-002`).
    requerimento_momento = models.CharField(
        max_length=32,
        blank=True,
        default="",
        choices=[
            ("AT_ENROLLMENT", "Na inscrição"),
            ("AT_CALL", "Na convocação"),
        ],
    )
    # O texto da declaração de veracidade que o candidato aceita (029, `D-011`, `FR-407`).
    #
    # **É norma do Edital, e não literal de código**: ela varia entre certames, é o que a pessoa
    # assina, e é o que fundamenta o cancelamento por informação falsa. Por isso entra no conteúdo
    # publicado e se corrige por Retificação como todo texto normativo — e por isso o aceite guarda
    # o **resumo do texto exibido**, de modo que retificar depois não reescreva o que alguém leu.
    #
    # Edital que declara momento e não tem texto **não publica**: aceite sem texto é aceite de nada.
    requerimento_declaracao = models.TextField(blank=True, default="")
    # **Se este Edital pergunta em que município o candidato mora** (205, FR-10900). Duas respostas
    # e um padrão, "não": quem não pensou no assunto não passa a pedir dado pessoal sem querer. Onde
    # se pergunta — na inscrição ou no Requerimento — não se grava aqui: decorre do momento do
    # requerimento, e quem responde é `editais/domain/residencia.py`.
    solicita_municipio = models.BooleanField(default=False)
    # **Onde a convocação é publicada** (217, FR-12006). Do Edital, e não do Perfil: ele tem uma
    # página só. Vazio é "não declarado", na grafia do requerimento acima; o endereço só vale com a
    # segunda resposta.
    lugar_da_convocacao = models.CharField(
        max_length=16,
        blank=True,
        default="",
        choices=[
            ("GPS", "Na página desta seleção, no GPS"),
            ("OTHER", "Em outro endereço oficial"),
        ],
    )
    endereco_da_convocacao = models.CharField(max_length=500, blank=True, default="")
    # **O contato do Edital** (238, FR-14000). E-mail vazio é "não declarado": só o acervo o
    # tem, e o Edital que nasce hoje não. A regra está em `editais/domain/contato.py`.
    contato_email = models.CharField(max_length=254, blank=True, default="")
    contato_telefone = models.CharField(max_length=20, blank=True, default="")
    contato_whatsapp = models.BooleanField(default=False)
    contato_horario = models.CharField(max_length=150, blank=True, default="")
    # O método do sorteio comum a este Edital (030, FR-429). **`{}` significa não declarado**, como
    # no marco — Edital sem sorteio nunca o preenche, e Edital publicado antes desta feature não o
    # tem: cada marco dele continua carregando o método literal, e a resolução só alcança marco
    # **sem** método próprio, estado que nenhum Edital publicado tem (FR-431, SC-142).
    #
    # **Mora aqui, e não numa tabela de sorteio**, pela mesma razão escrita em
    # `MarcoClassificatorio.metodo_de_sorteio`: alterá-lo é Retificação, com a autoridade daquele
    # ato. Uma tabela própria seria registro operacional que se diz normativo — sem versão
    # consolidada, sem autoridade signatária, fora do snapshot e fora da gramática de
    # endereçamento. No Edital ele tem as quatro propriedades que o modelo cobrava: mesmo snapshot,
    # mesma assinatura, `/drawMethod/…` já resolve, e a Versão Consolidada o carrega.
    #
    # **E é do Edital, e não do Perfil.** Sete Perfis de sorteio declaravam a mesma regra sete
    # vezes — mesmo algoritmo, mesma fonte, mesma ocorrência —, porque o sorteio é **um evento**:
    # a mesma extração semeia todas as listas do certame. O marco que precisar divergir declara o
    # próprio, e a divergência fica explícita porque a chave existe nele (FR-430).
    metodo_de_sorteio_comum = models.JSONField(default=dict, blank=True)
    # **A regra de validade do processo seletivo** (187, FR-8900, T-001). `None` é "não
    # estruturada" — o Edital trata da validade só no texto, ou não trata —, e **nunca** "ilimitada"
    # (FR-8904). A forma está em `editais/domain/validade.py`.
    #
    # **Do Edital, e não do Processo nem do Perfil** (D-001): a cláusula diz "este edital terá
    # validade", Editais do mesmo Processo têm cronogramas independentes, e nenhum Edital da amostra
    # reparte a validade por Perfil. **Coluna, e não modelo próprio**: a regra não aponta para
    # Evento nenhum — a de CPF coincidente precisou de tabela só por isso. Os fatos da execução (o
    # início, as prorrogações) não moram aqui: são registros append-only da divulgação, e nunca
    # viajam no reaproveitamento.
    validade = models.JSONField(null=True, blank=True, default=None)
    created_at = models.DateTimeField()
    created_by = models.CharField(max_length=255)
    last_edited_by = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["institution_scope", "number", "year"],
                name="uq_edital_scope_number_year",
            )
        ]
        indexes = [models.Index(fields=["processo", "status"])]

    def __str__(self):
        return f"Edital {self.number}/{self.year}"


class AtoAdministrativo(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    aggregate_type = models.CharField(max_length=50)
    aggregate_id = models.UUIDField()
    operation = models.CharField(max_length=50)
    actor_subject = models.CharField(max_length=255)
    reason = models.TextField()
    occurred_at = models.DateTimeField()

    def __str__(self):
        return f"{self.operation}:{self.aggregate_type}:{self.aggregate_id}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("AtoAdministrativo é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("AtoAdministrativo é append-only")

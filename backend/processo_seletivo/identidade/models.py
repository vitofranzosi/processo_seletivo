"""A identidade do candidato, suas credenciais e o desafio que prova o controle de um endereço.

Quatro tabelas, e nenhuma delas concede permissão: o candidato não é ator institucional, e é a
Inscrição que ele possui, não um escopo (P-006). A ligação com `Inscricao` é **por valor**, através
do `subject` — não é chave estrangeira, e não passa a ser: a `010` tem proibição expressa de tocar
naquele campo (FR-042). É essa ausência que obriga o bloqueio compartilhado da reconciliação.
"""

import uuid
from datetime import timedelta

from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado
from processo_seletivo.shared.nome_social import ComNomeSocial

PREFIXO = "cand"
# Dez minutos, e o mesmo prazo para as duas coisas que expiram: o código e a decisão de
# reconciliar que ele abre. Duas durações diferentes seriam duas explicações a dar.
VALIDADE_EM_MINUTOS = 10
TETO_DE_TENTATIVAS = 5


def novo_subject() -> str:
    """Opaco, estável, e devendo nada a segredo de configuração nem a dado pessoal (FR-002).

    O provedor de demonstração derivava o identificador do CPF por meio da `SECRET_KEY`, e por
    isso a propriedade de cada inscrição era refém da rotação de um segredo — trocá-lo tornaria o
    que a pessoa submeteu inalcançável por ela, em silêncio. Aqui não há nada a rotacionar.

    O prefixo mantém os dois conjuntos distinguíveis para sempre, inclusive depois que a
    identificação por declaração desaparecer: um `subject` diz de onde veio.
    """
    return f"{PREFIXO}:{uuid.uuid4().hex}"


class CandidateIdentity(ComNomeSocial):
    """Quem é a pessoa para o sistema, de forma persistente.

    `nome_civil` e `cpf_normalizado` existem porque a Inscrição os exige — o nome vai no
    comprovante, e é por ele que a conferência documental acontece (FR-004). Ambos nascem vazios: a
    identidade que a reconciliação materializa já os traz, e a que o primeiro acesso cria só os
    ganha na primeira inscrição. Identidade sem credencial e sem nome é estado válido, e não
    defeito.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.CharField(max_length=255, unique=True)
    # Declarado pelo titular, nunca provado — a validação dos dígitos diz apenas que o número é um
    # CPF possível (FR-006, FR-007). Ele não decide propriedade nem acesso em nenhum caminho, e
    # **não** é único: duas identidades podem declarar o mesmo, e a coincidência é assinalada onde
    # importa em vez de bloqueada onde machuca (FR-064).
    cpf_normalizado = models.CharField(max_length=11, blank=True)
    # Declarada como o CPF, e pelo mesmo motivo: ao lado dele, é o que a Receita pede para confirmar
    # um CPF, e é para isso que existe — conferência manual, em caso de dúvida (180, FR-8300).
    # Ela **não** prova quem a pessoa é, e nenhum caminho de acesso a lê (FR-8310). Nula nos
    # cadastros de antes da `180`: eles a informam na próxima vaga que abrirem (FR-8302).
    data_nascimento = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField()
    # Quando um e-mail sai da conta, a sessão aberta por ele tem de cair junto (237, FR-13911): ela
    # dura duas semanas, e quem ficou com a caixa continuaria dentro. A sessão guarda só o
    # identificador da conta, e procurá-la obrigaria a abrir uma por uma; por isso o corte fica
    # aqui, e quem o lê é `portal/identidade.py`. Nulo é "nenhum e-mail saiu": toda sessão vale.
    sessoes_desde = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Identidade {self.subject}"


class NomeSocialRegistrado(models.Model):
    """O nome social que a pessoa informou, mudou ou retirou, e desde quando vale (243, FR-14505).

    O que já saiu com um nome continua com ele: é daqui que se sabe qual valia em cada data. A linha
    com `nome_social` vazio é a retirada.

    **Pelo `subject`, e não por chave estrangeira**: a conta vazia se descarta na retomada
    (`010`, FR-054), e uma linha append-only a prenderia.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subject = models.CharField(max_length=255)
    nome_social = models.CharField(max_length=255, blank=True, default="")
    # De quem tem menos de 18 anos: com quem o pedido foi feito, declarado por ela (FR-14509).
    responsavel = models.CharField(max_length=255, blank=True, default="")
    registrado_em = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["subject", "registrado_em"])]

    def __str__(self):
        return f"Nome social de {self.subject}, de {self.registrado_em}"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("NomeSocialRegistrado é append-only.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("NomeSocialRegistrado é append-only.")


class CandidateEmail(models.Model):
    """Um endereço cujo controle foi provado.

    Não existe linha "não verificada": esta tabela guarda credencial. O endereço que a `009`
    gravou numa Inscrição é indício histórico, e indício não autentica ninguém (FR-015).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    identidade = models.ForeignKey(
        CandidateIdentity, on_delete=models.CASCADE, related_name="credenciais"
    )
    email_canonico = models.CharField(max_length=254)
    # O endereço como a pessoa informou, preservado para exibição e nada além: ele nunca decide
    # identidade — a mesma regra que a 009 aplica ao nome de arquivo enviado.
    email_como_informado = models.CharField(max_length=254)
    principal = models.BooleanField(default=False)
    verified_at = models.DateTimeField()
    created_at = models.DateTimeField()

    class Meta:
        constraints = [
            # Exclusividade **por restrição**, e não por consulta prévia (FR-011). Verificar antes
            # de gravar perde a corrida entre duas confirmações simultâneas, e o que se perde
            # nessa corrida é a exclusividade de uma credencial.
            models.UniqueConstraint(Lower("email_canonico"), name="uq_credencial_email_canonico"),
            # Uma identidade **que tenha credencial** tem exatamente uma principal. A restrição é
            # parcial porque a outra metade — não ficar sem principal — não é invariante de linha:
            # a reconciliação cria identidade sem credencial alguma, e isso é estado válido.
            models.UniqueConstraint(
                fields=["identidade"],
                condition=Q(principal=True),
                name="uq_credencial_principal_por_identidade",
            ),
        ]

    def __str__(self):
        return self.email_canonico


class DesafioDeAcesso(models.Model):
    """A tentativa de provar o controle de um endereço — e, quando é o caso, o que ela abre.

    **Consumir o código não é o fim da linha.** Havendo participação anterior associada àquele
    endereço, esta mesma linha passa a portar a reconciliação pendente, e é ela que conta as
    tentativas de CPF (D-016). A sessão não serviria de portadora — uma aba nova zeraria a
    contagem, que é justamente o caminho de quem está adivinhando. E a identidade alvo serviria de
    alvo: um terceiro esgotaria as tentativas e impediria o titular legítimo de reconciliar, que é
    a mesma classe de bloqueio que esta feature passou três revisões eliminando (FR-052c).

    Não é dado permanente de domínio (FR-033): linha terminal é descartável por rotina.
    """

    class Finalidade(models.TextChoices):
        ENTRAR = "ENTRAR"
        ADICIONAR_CREDENCIAL = "ADICIONAR_CREDENCIAL"
        # A retomada é finalidade própria, e não um `ENTRAR` com outro nome: ela move credenciais e
        # descarta uma identidade. Um código pedido para entrar não pode autorizar isso (FR-028).
        RETOMAR = "RETOMAR"
        # Cancelar uma inscrição enviada (190, FR-9212). Finalidade própria pela mesma razão da
        # retomada: o código de entrar não pode autorizar um ato irreversível, e a sessão aberta,
        # sozinha, não basta (D-002). Vale só para a inscrição de `alvo_id`.
        CANCELAR_INSCRICAO = "CANCELAR_INSCRICAO"
        # Renunciar à vaga (208, FR-11222), pela mesma razão e com o mesmo alvo: a inscrição.
        RENUNCIAR_A_VAGA = "RENUNCIAR_A_VAGA"
        # Acompanhar as inscrições de um Edital (233, FR-13504): quem pede não é candidato, e o
        # código não abre conta nenhuma. Sem alvo: ele prova o e-mail, que pode ter vários convites.
        ACOMPANHAR = "ACOMPANHAR"

    class Envio(models.TextChoices):
        # O desfecho do envio do código (222, FR-12429). Antes, a falha do correio só existia numa
        # linha de log: a pessoa lê a mesma mensagem neutra nos dois casos, de propósito, e nada no
        # banco dizia se o código tinha saído. Com isto o diagnóstico do ambiente conta, na última
        # hora, quantos pedidos o servidor de correio aceitou e quantos não saíram.
        #
        # Não é dado pessoal, não muda o que o candidato vê, e é apagado junto com o pedido.
        DESCONHECIDO = ""
        ACEITO = "aceito"
        NAO_ENVIADO = "nao-enviado"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email_canonico = models.CharField(max_length=254)
    finalidade = models.CharField(max_length=30, choices=Finalidade.choices)
    envio = models.CharField(
        max_length=12, choices=Envio.choices, blank=True, default=Envio.DESCONHECIDO
    )
    codigo_hash = models.CharField(max_length=255)
    # Resumo da origem, e nunca o endereço de rede em claro: a contagem por origem não precisa
    # saber de onde veio, só distinguir uma origem da outra (D-005, Princípio III).
    origem_hash = models.CharField(max_length=64, blank=True)
    expira_em = models.DateTimeField()
    tentativas_codigo = models.PositiveSmallIntegerField(default=0)
    tentativas_cpf = models.PositiveSmallIntegerField(default=0)
    consumido_em = models.DateTimeField(null=True, blank=True)
    # Enquanto presente e futuro, esta linha porta a reconciliação pendente (FR-052b).
    reconciliacao_ate = models.DateTimeField(null=True, blank=True)
    # A identidade que a reconciliação criaria vínculo — anotada no consumo, para que a
    # confirmação do CPF não precise refazer a busca e não possa ser desviada para outra.
    # `SET_NULL`, e não `CASCADE`: este campo **anota** qual identidade o convite anunciou, e não
    # compõe nada com ela. Com `CASCADE`, apagar uma identidade levaria junto os desafios que a
    # apontam — inclusive os que contam tentativas de CPF, que é registro de segurança. Hoje não
    # dispararia, porque alvo vem sempre de identidade com inscrição e `retomar()` só descarta as
    # vazias; mas isso é proteção do fluxo, não do modelo. Perdido o alvo, a anotação deixa de
    # valer e o desafio permanece.
    reconciliacao_alvo = models.ForeignKey(
        CandidateIdentity,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    # O objeto do ato que o código autoriza, quando a finalidade tem um (190, D-013): a inscrição
    # que o código de cancelamento cancela, e só ela. Referência simples, e não chave estrangeira:
    # o desafio é descartável por rotina (FR-033), e não pode prender a Inscrição nem sumir com ela.
    alvo_id = models.UUIDField(null=True, blank=True)
    criado_em = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["email_canonico", "criado_em"]),
            models.Index(fields=["origem_hash", "criado_em"]),
        ]

    def __str__(self):
        return f"Desafio {self.finalidade} para {self.email_canonico}"


#: Por quanto tempo a aprovação espera a titular entrar (237, FR-13927). Cobre um fim de semana.
VALIDADE_DA_APROVACAO = timedelta(days=5)


def caminho_do_requerimento(instancia, nome_enviado):
    """O nome físico, sem nada do nome enviado, que costuma trazer o da pessoa (240, FR-14202)."""
    return f"recuperacoes/{instancia.pk}/{uuid.uuid4().hex}.pdf"


class RecuperacaoDeAcesso(models.Model):
    """O pedido de quem enviou inscrição e perdeu todos os e-mails da conta (237).

    **Uma pessoa da equipe pede, outra aprova, e só a titular efetiva**, provando o e-mail novo por
    código e confirmando o CPF. Que as duas sejam distintas é restrição do banco, e não só do
    comando: é o que impede uma pessoa sozinha de abrir a conta de um candidato.

    **Mora aqui, e não em `apoio`**: é esta linha que decide quem entra, e nenhuma regra pode ler os
    registros do apoio, que têm prazo (`tests/test_apoio_nao_decide.py`).

    A situação é derivada dos instantes. A linha muda; a prova dos atos é a trilha.
    """

    class Prova(models.TextChoices):
        PRESENCIAL = "PRESENCIAL", "Documento oficial original com foto, mostrado pessoalmente"
        REQUERIMENTO_ASSINADO = (
            "REQUERIMENTO_ASSINADO",
            "Requerimento com assinatura eletrônica verificada",
        )

    class Situacao(models.TextChoices):
        A_ESPERA = "A_ESPERA", "À espera de aprovação"
        APROVADA = "APROVADA", "Aprovada, à espera de a pessoa entrar"
        VENCIDA = "VENCIDA", "Aprovação vencida"
        EFETIVADA = "EFETIVADA", "Concluída"
        ENCERRADA = "ENCERRADA", "Encerrada"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conta = models.ForeignKey(
        CandidateIdentity, on_delete=models.PROTECT, related_name="recuperacoes"
    )
    institution_scope = models.CharField(max_length=255)
    email_canonico = models.CharField(max_length=254)
    email_como_informado = models.CharField(max_length=254)
    prova = models.CharField(max_length=32, choices=Prova.choices)
    # Quando a pessoa pediu, dito por quem registra: é o único instante que o GPS não sabe, e a
    # decisão sobre o prazo, que não é daqui, depende dele (FR-13928).
    recebido_em = models.DateTimeField()
    motivo = models.TextField()
    # O requerimento assinado, como chegou: impresso ou regravado, a assinatura eletrônica se perde
    # (240). Vazio na prova presencial, e no pedido de antes da `240`. **Nunca cópia de documento.**
    arquivo = models.FileField(
        storage=ArmazenamentoPrivado(),
        upload_to=caminho_do_requerimento,
        max_length=255,
        blank=True,
        default="",
    )
    tamanho = models.PositiveBigIntegerField(null=True, blank=True)
    content_hash = models.CharField(max_length=64, blank=True, default="")
    pedido_por = models.CharField(max_length=255)
    pedido_em = models.DateTimeField()
    aprovado_por = models.CharField(max_length=255, blank=True, default="")
    aprovado_em = models.DateTimeField(null=True, blank=True)
    encerrado_por = models.CharField(max_length=255, blank=True, default="")
    encerrado_em = models.DateTimeField(null=True, blank=True)
    motivo_do_encerramento = models.TextField(blank=True, default="")
    efetivado_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["conta"],
                condition=Q(encerrado_em__isnull=True, efetivado_em__isnull=True),
                name="uq_recuperacao_aberta_por_conta",
            ),
            models.UniqueConstraint(
                fields=["email_canonico"],
                condition=Q(encerrado_em__isnull=True, efetivado_em__isnull=True),
                name="uq_recuperacao_aberta_por_email",
            ),
            models.CheckConstraint(
                condition=~Q(aprovado_por=models.F("pedido_por")),
                name="ck_recuperacao_por_duas_pessoas",
            ),
            models.CheckConstraint(
                condition=Q(aprovado_em__isnull=True, aprovado_por="")
                | (Q(aprovado_em__isnull=False) & ~Q(aprovado_por="")),
                name="ck_recuperacao_aprovada_por_alguem",
            ),
            models.CheckConstraint(
                condition=Q(efetivado_em__isnull=True)
                | Q(aprovado_em__isnull=False, encerrado_em__isnull=True),
                name="ck_recuperacao_efetivada_so_aprovada",
            ),
            models.CheckConstraint(
                condition=Q(encerrado_em__isnull=True)
                | (~Q(encerrado_por="") & ~Q(motivo_do_encerramento="")),
                name="ck_recuperacao_encerrada_com_motivo",
            ),
            models.CheckConstraint(
                condition=~Q(motivo="") & ~Q(pedido_por=""),
                name="ck_recuperacao_com_motivo",
            ),
            models.CheckConstraint(
                condition=Q(arquivo="") | Q(prova="REQUERIMENTO_ASSINADO"),
                name="ck_recuperacao_presencial_sem_arquivo",
            ),
            models.CheckConstraint(
                condition=Q(arquivo="", content_hash="", tamanho__isnull=True)
                | (~Q(arquivo="") & ~Q(content_hash="") & Q(tamanho__isnull=False)),
                name="ck_recuperacao_arquivo_com_resumo",
            ),
        ]

    def __str__(self):
        return f"recuperação de acesso {self.pk}"

    @property
    def nome_original(self):
        """O nome de quem baixa o requerimento: o enviado não se guarda (240, FR-14202)."""
        return "requerimento.pdf"

    @property
    def falta_o_requerimento(self) -> bool:
        """O pedido de antes da `240`, que não recebia o arquivo da própria prova."""
        return self.prova == self.Prova.REQUERIMENTO_ASSINADO and not self.arquivo

    @property
    def vence_em(self):
        return self.aprovado_em + VALIDADE_DA_APROVACAO if self.aprovado_em else None

    def situacao(self, agora):
        if self.efetivado_em:
            return self.Situacao.EFETIVADA
        if self.encerrado_em:
            return self.Situacao.ENCERRADA
        if not self.aprovado_em:
            return self.Situacao.A_ESPERA
        return self.Situacao.APROVADA if agora < self.vence_em else self.Situacao.VENCIDA

    def em_aberto(self, agora) -> bool:
        """À espera, ou aprovada e no prazo: a que ainda pede um passo de alguém."""
        return self.situacao(agora) in (self.Situacao.A_ESPERA, self.Situacao.APROVADA)

    @classmethod
    def aprovadas(cls, agora):
        """As que ainda abrem uma conta: aprovadas, não usadas, não encerradas e no prazo."""
        return cls.objects.filter(
            aprovado_em__gt=agora - VALIDADE_DA_APROVACAO,
            encerrado_em__isnull=True,
            efetivado_em__isnull=True,
        )

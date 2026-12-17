"""O caso institucional aberto por CPF coincidente e os atos que o instruem (182).

CPF coincidente é sinal, não identidade. O agregado preserva inscrições e identidades de acesso e
registra, em atos sucessivos, o que a comissão concluiu e quais efeitos derivou.
"""

import uuid

from django.db import models
from django.db.models import Q

from processo_seletivo.coincidencias.storage import (
    caminho_da_consulta,
    caminho_da_evidencia,
)
from processo_seletivo.inscricoes.storage import ArmazenamentoPrivado


class _AppendOnly(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError(f"{type(self).__name__} é append-only")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError(f"{type(self).__name__} é append-only")


class RegraDeCpfCoincidente(models.Model):
    """A regra declarada no rascunho até a `182`; **sem leitor desde a `193`** (FR-9500).

    Todo Edital segue o tratamento sem regra declarada, e nada lê esta tabela. Ela fica pelo
    "nada é excluído" do AGENTS.md (revisão do #625): as linhas são o que cada Edital declarou. As
    duas chaves para `EventoCronograma` passaram a `SET_NULL`, para o Evento que um rascunho
    apontou como prazo poder sair do Cronograma; o publicado está no snapshot, que não muda.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.OneToOneField(
        "processos.Edital", on_delete=models.PROTECT, related_name="regra_de_cpf_coincidente"
    )
    evento_de_evidencia = models.ForeignKey(
        "editais.EventoCronograma",
        on_delete=models.SET_NULL,
        null=True,
        related_name="regras_de_cpf_para_evidencia",
    )
    evento_de_revisao = models.ForeignKey(
        "editais.EventoCronograma",
        on_delete=models.SET_NULL,
        null=True,
        related_name="regras_de_cpf_para_revisao",
    )
    email_institucional = models.EmailField()
    instrucoes = models.TextField()
    prazo_de_guarda_dias = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=~Q(instrucoes=""), name="ck_regra_cpf_com_instrucoes"),
            models.CheckConstraint(
                condition=Q(prazo_de_guarda_dias__gt=0),
                name="ck_regra_cpf_guarda_positiva",
            ),
            models.CheckConstraint(
                condition=~Q(evento_de_evidencia=models.F("evento_de_revisao")),
                name="ck_regra_cpf_eventos_distintos",
            ),
        ]

    def __str__(self):
        return f"Regra de CPF coincidente do Edital {self.edital_id}"


class CasoDeCpfCoincidente(models.Model):
    """Agregado operacional. O estado é derivado dos atos, nunca uma flag gravada."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edital = models.ForeignKey(
        "processos.Edital", on_delete=models.PROTECT, related_name="casos_de_cpf_coincidente"
    )
    cpf_normalizado = models.CharField(max_length=11)
    revisao = models.PositiveBigIntegerField(default=1)
    detectado_em = models.DateTimeField()
    alterado_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["edital", "cpf_normalizado"], name="uq_caso_cpf_por_edital"
            ),
            models.CheckConstraint(
                condition=Q(cpf_normalizado__regex=r"^[0-9]{11}$"),
                name="ck_caso_cpf_com_onze_digitos",
            ),
        ]
        indexes = [models.Index(fields=["edital", "alterado_em"], name="ix_caso_cpf_fila")]

    def __str__(self):
        return f"Caso de CPF coincidente {self.id}"


class SolicitacaoDeEvidencia(_AppendOnly):
    class Motivo(models.TextChoices):
        INICIAL = "INICIAL", "Inicial"
        COMPLEMENTACAO = "COMPLEMENTACAO", "Complementação"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    caso = models.ForeignKey(
        CasoDeCpfCoincidente, on_delete=models.PROTECT, related_name="solicitacoes"
    )
    identity_subject = models.CharField(max_length=255)
    evento_id_publicado = models.UUIDField()
    versao_consolidada = models.ForeignKey(
        "publicacoes.VersaoConsolidada",
        on_delete=models.PROTECT,
        related_name="solicitacoes_de_cpf",
    )
    motivo = models.CharField(max_length=20, choices=Motivo.choices)
    antecessora = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessora"
    )
    solicitada_por = models.CharField(max_length=255)
    solicitada_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["caso", "identity_subject"],
                condition=Q(antecessora__isnull=True),
                name="uq_solicitacao_cpf_raiz_por_identidade",
            ),
            models.CheckConstraint(
                condition=(Q(motivo="INICIAL", antecessora__isnull=True))
                | (Q(motivo="COMPLEMENTACAO", antecessora__isnull=False)),
                name="ck_solicitacao_cpf_motivo",
            ),
        ]

    def __str__(self):
        return f"Solicitação de evidência {self.id}"


class EvidenciaDeIdentificacao(_AppendOnly):
    class Tipo(models.TextChoices):
        DOCUMENTO_COM_FOTO = "DOCUMENTO_COM_FOTO", "Documento oficial com foto"
        COMPROVANTE_DE_CPF = "COMPROVANTE_DE_CPF", "Comprovante de CPF"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    solicitacao = models.ForeignKey(
        SolicitacaoDeEvidencia, on_delete=models.PROTECT, related_name="evidencias"
    )
    tipo = models.CharField(max_length=24, choices=Tipo.choices)
    arquivo = models.FileField(
        storage=ArmazenamentoPrivado(), upload_to=caminho_da_evidencia, max_length=255
    )
    nome_original = models.CharField(max_length=255)
    tamanho = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    antecessora = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessora"
    )
    enviada_em = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(
                fields=["solicitacao", "tipo", "enviada_em"],
                name="ix_evidencia_cpf_solicitacao",
            )
        ]

    def __str__(self):
        return f"Evidência de identificação {self.id}"


class ConsultaCadastral(_AppendOnly):
    class Resultado(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        IRREGULAR = "IRREGULAR", "Irregular"
        DIVERGENTE = "DIVERGENTE", "Dados divergentes"
        NAO_CONCLUSIVO = "NAO_CONCLUSIVO", "Não conclusivo"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    caso = models.ForeignKey(
        CasoDeCpfCoincidente, on_delete=models.PROTECT, related_name="consultas"
    )
    resultado = models.CharField(max_length=20, choices=Resultado.choices)
    referencia_de_autenticidade = models.CharField(max_length=255, blank=True, default="")
    comprovante = models.FileField(
        storage=ArmazenamentoPrivado(),
        upload_to=caminho_da_consulta,
        max_length=255,
        null=True,
        blank=True,
    )
    nome_original = models.CharField(max_length=255, blank=True, default="")
    tamanho = models.PositiveBigIntegerField(null=True, blank=True)
    sha256 = models.CharField(max_length=64, blank=True, default="")
    consultada_por = models.CharField(max_length=255)
    consultada_em = models.DateTimeField()

    class Meta:
        indexes = [models.Index(fields=["caso", "consultada_em"], name="ix_consulta_cpf_caso_data")]

    def __str__(self):
        return f"Consulta cadastral {self.id}"


class ManifestacaoDoCaso(_AppendOnly):
    class Natureza(models.TextChoices):
        INSTRUCAO = "INSTRUCAO", "Instrução"
        REVISAO = "REVISAO", "Revisão"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    caso = models.ForeignKey(
        CasoDeCpfCoincidente, on_delete=models.PROTECT, related_name="manifestacoes"
    )
    identity_subject = models.CharField(max_length=255)
    natureza = models.CharField(max_length=12, choices=Natureza.choices)
    resumo = models.TextField()
    recebida_em = models.DateTimeField()
    registrada_por = models.CharField(max_length=255)
    registrada_em = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(
                fields=["caso", "natureza", "recebida_em"], name="ix_manifestacao_cpf_caso"
            )
        ]

    def __str__(self):
        return f"Manifestação do caso {self.id}"


class DecisaoDeCpfCoincidente(_AppendOnly):
    class Natureza(models.TextChoices):
        ORIGINARIA = "ORIGINARIA", "Originária"
        REVISAO = "REVISAO", "Revisão"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    caso = models.ForeignKey(
        CasoDeCpfCoincidente, on_delete=models.PROTECT, related_name="decisoes"
    )
    antecessora = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sucessora"
    )
    natureza = models.CharField(max_length=12, choices=Natureza.choices)
    revisao_do_caso = models.PositiveBigIntegerField()
    assinatura_do_universo = models.CharField(max_length=64)
    versao_consolidada = models.ForeignKey(
        "publicacoes.VersaoConsolidada", on_delete=models.PROTECT, related_name="decisoes_de_cpf"
    )
    fundamentacao = models.TextField()
    decidida_por = models.CharField(max_length=255)
    decidida_em = models.DateTimeField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(natureza="ORIGINARIA", antecessora__isnull=True))
                | (Q(natureza="REVISAO", antecessora__isnull=False)),
                name="ck_decisao_cpf_natureza",
            ),
            models.CheckConstraint(
                condition=~Q(fundamentacao=""), name="ck_decisao_cpf_fundamentada"
            ),
        ]
        indexes = [models.Index(fields=["caso", "decidida_em"], name="ix_decisao_cpf_caso_data")]

    def __str__(self):
        return f"Decisão de CPF coincidente {self.id}"


class ConclusaoDaIdentidade(_AppendOnly):
    class SituacaoDoCpf(models.TextChoices):
        CONFIRMADO = "CONFIRMADO", "Confirmado"
        INFORMADO_INCORRETAMENTE = "INFORMADO_INCORRETAMENTE", "Informado incorretamente"
        CONTESTADO = "CONTESTADO", "Contestado"
        POSSIVEL_USO_INDEVIDO = "POSSIVEL_USO_INDEVIDO", "Possível uso indevido"
        INCONCLUSIVO = "INCONCLUSIVO", "Inconclusivo"

    class CompatibilidadeDaIdentificacao(models.TextChoices):
        COMPATIVEL = "COMPATIVEL", "Compatível com o CPF"
        INCOMPATIVEL = "INCOMPATIVEL", "Incompatível com o CPF"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    decisao = models.ForeignKey(
        DecisaoDeCpfCoincidente, on_delete=models.PROTECT, related_name="conclusoes"
    )
    identity_subject = models.CharField(max_length=255)
    grupo_de_pessoa = models.PositiveIntegerField()
    situacao_do_cpf = models.CharField(max_length=28, choices=SituacaoDoCpf.choices)
    compatibilidade_da_identificacao = models.CharField(
        max_length=13,
        choices=CompatibilidadeDaIdentificacao.choices,
    )
    observacao = models.TextField(blank=True, default="")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["decisao", "identity_subject"], name="uq_conclusao_cpf_por_identidade"
            ),
        ]

    def __str__(self):
        return f"Conclusão da identidade {self.id}"


class EfeitoDaInscricao(_AppendOnly):
    class Efeito(models.TextChoices):
        EFETIVA = "EFETIVA", "Efetiva"
        SUBSTITUIDA_POR_ENVIO_POSTERIOR = (
            "SUBSTITUIDA_POR_ENVIO_POSTERIOR",
            "Substituída por envio posterior",
        )
        SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL = (
            "SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL",
            "Sem efeito por incompatibilidade de identificação",
        )

    class Razao(models.TextChoices):
        UNICA_NO_PERFIL = "UNICA_NO_PERFIL", "Única no Perfil"
        MAIS_RECENTE_NO_PERFIL = "MAIS_RECENTE_NO_PERFIL", "Mais recente no Perfil"
        LIMITE_DO_EDITAL = "LIMITE_DO_EDITAL", "Limite do Edital"
        IDENTIFICACAO_INCOMPATIVEL = (
            "IDENTIFICACAO_INCOMPATIVEL",
            "Identificação incompatível",
        )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    decisao = models.ForeignKey(
        DecisaoDeCpfCoincidente, on_delete=models.PROTECT, related_name="efeitos"
    )
    inscricao = models.ForeignKey(
        "inscricoes.Inscricao", on_delete=models.PROTECT, related_name="efeitos_de_cpf"
    )
    efeito = models.CharField(max_length=40, choices=Efeito.choices)
    razao = models.CharField(max_length=28, choices=Razao.choices)
    ordem = models.PositiveIntegerField()
    substituida_por = models.ForeignKey(
        "inscricoes.Inscricao",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="inscricoes_substituidas_por_esta",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["decisao", "inscricao"], name="uq_efeito_cpf_por_inscricao"
            ),
            models.CheckConstraint(
                condition=(Q(efeito="EFETIVA", substituida_por__isnull=True))
                | (Q(efeito="SUBSTITUIDA_POR_ENVIO_POSTERIOR") & Q(substituida_por__isnull=False))
                | (
                    Q(efeito="SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL")
                    & Q(substituida_por__isnull=True)
                ),
                name="ck_efeito_cpf_substituicao",
            ),
        ]

    def __str__(self):
        return f"Efeito da inscrição {self.id}"


class EvidenciaConsideradaNaDecisao(_AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    decisao = models.ForeignKey(
        DecisaoDeCpfCoincidente, on_delete=models.PROTECT, related_name="evidencias_consideradas"
    )
    evidencia = models.ForeignKey(
        EvidenciaDeIdentificacao,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="consideracoes",
    )
    documento_submetido = models.ForeignKey(
        "inscricoes.DocumentoSubmetido",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="consideracoes_em_casos_de_cpf",
    )
    consulta = models.ForeignKey(
        ConsultaCadastral,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="consideracoes",
    )
    manifestacao = models.ForeignKey(
        ManifestacaoDoCaso,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="consideracoes",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        evidencia__isnull=False,
                        documento_submetido__isnull=True,
                        consulta__isnull=True,
                        manifestacao__isnull=True,
                    )
                    | Q(
                        evidencia__isnull=True,
                        documento_submetido__isnull=False,
                        consulta__isnull=True,
                        manifestacao__isnull=True,
                    )
                    | Q(
                        evidencia__isnull=True,
                        documento_submetido__isnull=True,
                        consulta__isnull=False,
                        manifestacao__isnull=True,
                    )
                    | Q(
                        evidencia__isnull=True,
                        documento_submetido__isnull=True,
                        consulta__isnull=True,
                        manifestacao__isnull=False,
                    )
                ),
                name="ck_evidencia_considerada_uma_origem",
            ),
            models.UniqueConstraint(
                fields=["decisao", "evidencia"], name="uq_decisao_evidencia_considerada"
            ),
            models.UniqueConstraint(
                fields=["decisao", "documento_submetido"],
                name="uq_decisao_documento_considerado",
            ),
            models.UniqueConstraint(
                fields=["decisao", "consulta"], name="uq_decisao_consulta_considerada"
            ),
            models.UniqueConstraint(
                fields=["decisao", "manifestacao"], name="uq_decisao_manifestacao_considerada"
            ),
        ]

    def __str__(self):
        return f"Evidência considerada na decisão {self.id}"


class EliminacaoDeEvidencia(_AppendOnly):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidencia = models.OneToOneField(
        EvidenciaDeIdentificacao,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="eliminacao",
    )
    encerramento_do_processo_em = models.DateTimeField()
    prazo_de_guarda_dias = models.PositiveIntegerField()
    eliminada_em = models.DateTimeField()
    executada_por = models.CharField(max_length=255)
    consulta = models.OneToOneField(
        ConsultaCadastral,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="eliminacao",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(Q(evidencia__isnull=False, consulta__isnull=True))
                | (Q(evidencia__isnull=True, consulta__isnull=False)),
                name="ck_eliminacao_cpf_uma_origem",
            )
        ]

    def __str__(self):
        return f"Eliminação de evidência {self.id}"

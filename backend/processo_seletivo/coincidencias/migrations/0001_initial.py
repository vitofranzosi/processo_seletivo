"""O caso de CPF coincidente e seus atos append-only (182)."""

import uuid

import django.db.models.deletion
from django.db import migrations, models

import processo_seletivo.coincidencias.storage
import processo_seletivo.inscricoes.storage

TABELAS_APPEND_ONLY = (
    "solicitacaodeevidencia",
    "evidenciadeidentificacao",
    "consultacadastral",
    "manifestacaodocaso",
    "decisaodecpfcoincidente",
    "conclusaodaidentidade",
    "efeitodainscricao",
    "evidenciaconsideradanadecisao",
    "eliminacaodeevidencia",
)


def proteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    schema_editor.execute(
        """
        CREATE OR REPLACE FUNCTION reject_cpf_case_act_mutation() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'cpf case acts are append-only';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    for tabela in TABELAS_APPEND_ONLY:
        schema_editor.execute(
            f"""
            CREATE TRIGGER {tabela}_append_only
            BEFORE UPDATE OR DELETE ON coincidencias_{tabela}
            FOR EACH ROW EXECUTE FUNCTION reject_cpf_case_act_mutation();
            """
        )


def desproteger(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    for tabela in TABELAS_APPEND_ONLY:
        schema_editor.execute(
            f"DROP TRIGGER IF EXISTS {tabela}_append_only ON coincidencias_{tabela};"
        )
    schema_editor.execute("DROP FUNCTION IF EXISTS reject_cpf_case_act_mutation();")


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("editais", "0033_finalidade_de_identificacao"),
        # A data já pertence à Inscrição desde a spec 180; esta feature apenas a lê.
        ("inscricoes", "0009_data_nascimento"),
        ("processos", "0005_escopo_imutavel"),
        ("publicacoes", "0012_imutabilidade_da_homologacao"),
    ]

    operations = [
        migrations.CreateModel(
            name="CasoDeCpfCoincidente",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("cpf_normalizado", models.CharField(max_length=11)),
                ("revisao", models.PositiveBigIntegerField(default=1)),
                ("detectado_em", models.DateTimeField()),
                ("alterado_em", models.DateTimeField()),
                (
                    "edital",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="casos_de_cpf_coincidente",
                        to="processos.edital",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(fields=["edital", "alterado_em"], name="ix_caso_cpf_fila")
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("edital", "cpf_normalizado"), name="uq_caso_cpf_por_edital"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(cpf_normalizado__regex=r"^[0-9]{11}$"),
                        name="ck_caso_cpf_com_onze_digitos",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="RegraDeCpfCoincidente",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("email_institucional", models.EmailField(max_length=254)),
                ("instrucoes", models.TextField()),
                ("prazo_de_guarda_dias", models.PositiveIntegerField()),
                (
                    "edital",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="regra_de_cpf_coincidente",
                        to="processos.edital",
                    ),
                ),
                (
                    "evento_de_evidencia",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="regras_de_cpf_para_evidencia",
                        to="editais.eventocronograma",
                    ),
                ),
                (
                    "evento_de_revisao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="regras_de_cpf_para_revisao",
                        to="editais.eventocronograma",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=~models.Q(instrucoes=""), name="ck_regra_cpf_com_instrucoes"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(prazo_de_guarda_dias__gt=0),
                        name="ck_regra_cpf_guarda_positiva",
                    ),
                    models.CheckConstraint(
                        condition=~models.Q(evento_de_evidencia=models.F("evento_de_revisao")),
                        name="ck_regra_cpf_eventos_distintos",
                    ),
                ]
            },
        ),
        migrations.CreateModel(
            name="ConsultaCadastral",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "resultado",
                    models.CharField(
                        choices=[
                            ("REGULAR", "Regular"),
                            ("IRREGULAR", "Irregular"),
                            ("DIVERGENTE", "Dados divergentes"),
                            ("NAO_CONCLUSIVO", "Não conclusivo"),
                        ],
                        max_length=20,
                    ),
                ),
                (
                    "referencia_de_autenticidade",
                    models.CharField(blank=True, default="", max_length=255),
                ),
                (
                    "comprovante",
                    models.FileField(
                        blank=True,
                        max_length=255,
                        null=True,
                        storage=processo_seletivo.inscricoes.storage.ArmazenamentoPrivado(),
                        upload_to=processo_seletivo.coincidencias.storage.caminho_da_consulta,
                    ),
                ),
                ("nome_original", models.CharField(blank=True, default="", max_length=255)),
                ("tamanho", models.PositiveBigIntegerField(blank=True, null=True)),
                ("sha256", models.CharField(blank=True, default="", max_length=64)),
                ("consultada_por", models.CharField(max_length=255)),
                ("consultada_em", models.DateTimeField()),
                (
                    "caso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="consultas",
                        to="coincidencias.casodecpfcoincidente",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(fields=["caso", "consultada_em"], name="ix_consulta_cpf_caso_data")
                ]
            },
        ),
        migrations.CreateModel(
            name="ManifestacaoDoCaso",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("identity_subject", models.CharField(max_length=255)),
                (
                    "natureza",
                    models.CharField(
                        choices=[("INSTRUCAO", "Instrução"), ("REVISAO", "Revisão")], max_length=12
                    ),
                ),
                ("resumo", models.TextField()),
                ("recebida_em", models.DateTimeField()),
                ("registrada_por", models.CharField(max_length=255)),
                ("registrada_em", models.DateTimeField()),
                (
                    "caso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="manifestacoes",
                        to="coincidencias.casodecpfcoincidente",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["caso", "natureza", "recebida_em"], name="ix_manifestacao_cpf_caso"
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="DecisaoDeCpfCoincidente",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "natureza",
                    models.CharField(
                        choices=[("ORIGINARIA", "Originária"), ("REVISAO", "Revisão")],
                        max_length=12,
                    ),
                ),
                ("revisao_do_caso", models.PositiveBigIntegerField()),
                ("assinatura_do_universo", models.CharField(max_length=64)),
                ("fundamentacao", models.TextField()),
                ("decidida_por", models.CharField(max_length=255)),
                ("decidida_em", models.DateTimeField()),
                (
                    "antecessora",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="sucessora",
                        to="coincidencias.decisaodecpfcoincidente",
                    ),
                ),
                (
                    "caso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="decisoes",
                        to="coincidencias.casodecpfcoincidente",
                    ),
                ),
                (
                    "versao_consolidada",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="decisoes_de_cpf",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(fields=["caso", "decidida_em"], name="ix_decisao_cpf_caso_data")
                ],
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(natureza="ORIGINARIA", antecessora__isnull=True)
                        | models.Q(natureza="REVISAO", antecessora__isnull=False),
                        name="ck_decisao_cpf_natureza",
                    ),
                    models.CheckConstraint(
                        condition=~models.Q(fundamentacao=""),
                        name="ck_decisao_cpf_fundamentada",
                    ),
                ],
            },
        ),
        migrations.CreateModel(
            name="ConclusaoDaIdentidade",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("identity_subject", models.CharField(max_length=255)),
                ("grupo_de_pessoa", models.PositiveIntegerField()),
                (
                    "situacao_do_cpf",
                    models.CharField(
                        choices=[
                            ("CONFIRMADO", "Confirmado"),
                            ("INFORMADO_INCORRETAMENTE", "Informado incorretamente"),
                            ("CONTESTADO", "Contestado"),
                            ("POSSIVEL_USO_INDEVIDO", "Possível uso indevido"),
                            ("INCONCLUSIVO", "Inconclusivo"),
                        ],
                        max_length=28,
                    ),
                ),
                ("observacao", models.TextField(blank=True, default="")),
                (
                    "decisao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="conclusoes",
                        to="coincidencias.decisaodecpfcoincidente",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("decisao", "identity_subject"),
                        name="uq_conclusao_cpf_por_identidade",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="EfeitoDaInscricao",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "efeito",
                    models.CharField(
                        choices=[
                            ("EFETIVA", "Efetiva"),
                            ("SUBSTITUIDA_POR_ENVIO_POSTERIOR", "Substituída por envio posterior"),
                        ],
                        max_length=40,
                    ),
                ),
                (
                    "razao",
                    models.CharField(
                        choices=[
                            ("UNICA_NO_PERFIL", "Única no Perfil"),
                            ("MAIS_RECENTE_NO_PERFIL", "Mais recente no Perfil"),
                            ("LIMITE_DO_EDITAL", "Limite do Edital"),
                        ],
                        max_length=28,
                    ),
                ),
                ("ordem", models.PositiveIntegerField()),
                (
                    "decisao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="efeitos",
                        to="coincidencias.decisaodecpfcoincidente",
                    ),
                ),
                (
                    "inscricao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="efeitos_de_cpf",
                        to="inscricoes.inscricao",
                    ),
                ),
                (
                    "substituida_por",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="inscricoes_substituidas_por_esta",
                        to="inscricoes.inscricao",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("decisao", "inscricao"), name="uq_efeito_cpf_por_inscricao"
                    ),
                    models.CheckConstraint(
                        condition=models.Q(efeito="EFETIVA", substituida_por__isnull=True)
                        | models.Q(
                            efeito="SUBSTITUIDA_POR_ENVIO_POSTERIOR",
                            substituida_por__isnull=False,
                        ),
                        name="ck_efeito_cpf_substituicao",
                    ),
                ]
            },
        ),
        migrations.CreateModel(
            name="SolicitacaoDeEvidencia",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("identity_subject", models.CharField(max_length=255)),
                ("evento_id_publicado", models.UUIDField()),
                (
                    "motivo",
                    models.CharField(
                        choices=[("INICIAL", "Inicial"), ("COMPLEMENTACAO", "Complementação")],
                        max_length=20,
                    ),
                ),
                ("solicitada_por", models.CharField(max_length=255)),
                ("solicitada_em", models.DateTimeField()),
                (
                    "antecessora",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="sucessora",
                        to="coincidencias.solicitacaodeevidencia",
                    ),
                ),
                (
                    "caso",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="solicitacoes",
                        to="coincidencias.casodecpfcoincidente",
                    ),
                ),
                (
                    "versao_consolidada",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="solicitacoes_de_cpf",
                        to="publicacoes.versaoconsolidada",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(antecessora__isnull=True),
                        fields=("caso", "identity_subject"),
                        name="uq_solicitacao_cpf_raiz_por_identidade",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(motivo="INICIAL", antecessora__isnull=True)
                        | models.Q(motivo="COMPLEMENTACAO", antecessora__isnull=False),
                        name="ck_solicitacao_cpf_motivo",
                    ),
                ]
            },
        ),
        migrations.CreateModel(
            name="EvidenciaDeIdentificacao",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "tipo",
                    models.CharField(
                        choices=[
                            ("DOCUMENTO_COM_FOTO", "Documento oficial com foto"),
                            ("COMPROVANTE_DE_CPF", "Comprovante de CPF"),
                        ],
                        max_length=24,
                    ),
                ),
                (
                    "arquivo",
                    models.FileField(
                        max_length=255,
                        storage=processo_seletivo.inscricoes.storage.ArmazenamentoPrivado(),
                        upload_to=processo_seletivo.coincidencias.storage.caminho_da_evidencia,
                    ),
                ),
                ("nome_original", models.CharField(max_length=255)),
                ("tamanho", models.PositiveBigIntegerField()),
                ("sha256", models.CharField(max_length=64)),
                ("enviada_em", models.DateTimeField()),
                (
                    "antecessora",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="sucessora",
                        to="coincidencias.evidenciadeidentificacao",
                    ),
                ),
                (
                    "solicitacao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="evidencias",
                        to="coincidencias.solicitacaodeevidencia",
                    ),
                ),
            ],
            options={
                "indexes": [
                    models.Index(
                        fields=["solicitacao", "tipo", "enviada_em"],
                        name="ix_evidencia_cpf_solicitacao",
                    )
                ]
            },
        ),
        migrations.CreateModel(
            name="EvidenciaConsideradaNaDecisao",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                (
                    "consulta",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="consideracoes",
                        to="coincidencias.consultacadastral",
                    ),
                ),
                (
                    "decisao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="evidencias_consideradas",
                        to="coincidencias.decisaodecpfcoincidente",
                    ),
                ),
                (
                    "documento_submetido",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="consideracoes_em_casos_de_cpf",
                        to="inscricoes.documentosubmetido",
                    ),
                ),
                (
                    "evidencia",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="consideracoes",
                        to="coincidencias.evidenciadeidentificacao",
                    ),
                ),
                (
                    "manifestacao",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="consideracoes",
                        to="coincidencias.manifestacaodocaso",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(
                            evidencia__isnull=False,
                            documento_submetido__isnull=True,
                            consulta__isnull=True,
                            manifestacao__isnull=True,
                        )
                        | models.Q(
                            evidencia__isnull=True,
                            documento_submetido__isnull=False,
                            consulta__isnull=True,
                            manifestacao__isnull=True,
                        )
                        | models.Q(
                            evidencia__isnull=True,
                            documento_submetido__isnull=True,
                            consulta__isnull=False,
                            manifestacao__isnull=True,
                        )
                        | models.Q(
                            evidencia__isnull=True,
                            documento_submetido__isnull=True,
                            consulta__isnull=True,
                            manifestacao__isnull=False,
                        ),
                        name="ck_evidencia_considerada_uma_origem",
                    ),
                    models.UniqueConstraint(
                        fields=("decisao", "evidencia"), name="uq_decisao_evidencia_considerada"
                    ),
                    models.UniqueConstraint(
                        fields=("decisao", "documento_submetido"),
                        name="uq_decisao_documento_considerado",
                    ),
                    models.UniqueConstraint(
                        fields=("decisao", "consulta"), name="uq_decisao_consulta_considerada"
                    ),
                    models.UniqueConstraint(
                        fields=("decisao", "manifestacao"),
                        name="uq_decisao_manifestacao_considerada",
                    ),
                ]
            },
        ),
        migrations.CreateModel(
            name="EliminacaoDeEvidencia",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("encerramento_do_processo_em", models.DateTimeField()),
                ("prazo_de_guarda_dias", models.PositiveIntegerField()),
                ("eliminada_em", models.DateTimeField()),
                ("executada_por", models.CharField(max_length=255)),
                (
                    "consulta",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="eliminacao",
                        to="coincidencias.consultacadastral",
                    ),
                ),
                (
                    "evidencia",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="eliminacao",
                        to="coincidencias.evidenciadeidentificacao",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=models.Q(evidencia__isnull=False, consulta__isnull=True)
                        | models.Q(evidencia__isnull=True, consulta__isnull=False),
                        name="ck_eliminacao_cpf_uma_origem",
                    )
                ]
            },
        ),
        migrations.RunPython(proteger, desproteger),
    ]

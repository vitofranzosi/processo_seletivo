"""O menor de 18 anos na convocação, com e sem a exigência da assinatura (242).

O Edital exige publicando um Documento Exigido com a finalidade própria: `com_a_assinatura` o
acrescenta à lista, e o mesmo certame sem ele é a dispensa.
"""

from datetime import date

from django.utils import timezone

from processo_seletivo.editais.domain.documentos import ASSINATURA_DO_RESPONSAVEL
from processo_seletivo.requerimentos.domain import menoridade
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures.edital import identificador
from tests.fixtures.requerimento import campos_de_exemplo

ASSINATURA = identificador(2420, 0)
CONDICAO = "para quem tiver menos de 18 anos no dia do envio do Requerimento de Matrícula"
NOME = "Requerimento de Matrícula assinado pelo responsável legal"
RESPONSAVEL = {
    "emancipado": "0",
    "responsavel_nome": "Helena Prado Nunes",
    "responsavel_cpf": "390.533.447-05",
    "responsavel_vinculo": menoridade.MAE,
    "responsavel_telefone": "(27) 98888-0000",
}
EMANCIPACAO = {"emancipado": "1"}


def documento_da_assinatura(ordem=9, **ajustes):
    return {
        **d._documento(ASSINATURA, "assinatura", NOME, ordem, momento="AT_CALL"),
        "requiredWhen": CONDICAO,
        "identityEvidenceKind": ASSINATURA_DO_RESPONSAVEL,
        **ajustes,
    }


def com_a_assinatura(documentos=None):
    return [
        *(
            documentos
            or [d._documento(d.IDENTIDADE, "identidade", "Documento de identificação", 1)]
        ),
        documento_da_assinatura(),
    ]


def nascimento(anos, *, faltam_dias=30):
    """Quem tem `anos` completos hoje e faz aniversário daqui a `faltam_dias` dias."""
    from datetime import timedelta

    seguinte = timezone.localdate() + timedelta(days=faltam_dias)
    dia = min(seguinte.day, 28)
    return date(seguinte.year - anos - 1, seguinte.month, dia)


def montar(fx, prefixo, *, forma=None, exige=True, documentos=None, idade=17):
    """O certame, a pessoa convocada e a idade dela no cadastro. `forma=None` é *pelo GPS*."""
    base = documentos or [
        d._documento(d.IDENTIDADE, "identidade", "Documento de identificação", 1),
        d._documento(d.CERTIDAO, "certidao", "Certidão de nascimento", 2, momento="AT_CALL"),
    ]
    declaracao = a.do_balcao() if forma == a.PESSOALMENTE else a.Declaracao(forma or a.PELO_PORTAL)
    if forma == a.OUTRO_CANAL:
        declaracao = a.do_balcao(forma=a.OUTRO_CANAL, local="https://suap.ifes.edu.br/matricula")
    cenario = a.montar(
        fx,
        declaracao,
        prefixo=prefixo,
        documentos=com_a_assinatura(base) if exige else base,
        requerimento=True,
    )
    if idade is not None:
        nascer(cenario.pessoa, nascimento(idade))
    return cenario


def nascer(pessoa, dia):
    """A data de nascimento da inscrição já enviada, que o gatilho não deixa mudar.

    O cenário da convocação cria as inscrições sem ela; a `180` a tornou obrigatória no cadastro.
    """
    from django.db import connection, transaction

    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        type(pessoa).objects.filter(pk=pessoa.pk).update(data_nascimento=dia)
    pessoa.refresh_from_db()


def enviar(pessoa, *, idade=17, agora=None, **ajustes):
    """O Requerimento enviado por quem tem `idade` anos."""
    from processo_seletivo.requerimentos.application import preencher

    dados = {**campos_de_exemplo(), "data_de_nascimento": nascimento(idade).isoformat(), **ajustes}
    preencher.abrir_rascunho(inscricao=pessoa)
    preencher.gravar(inscricao=pessoa, dados=dados, expected_revision=None)
    versao = preencher._conteudo(pessoa)
    return preencher.enviar(
        identidade=d.Titular(pessoa),
        inscricao=pessoa,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
    )


def atualizar(pessoa, anterior, **ajustes):
    from processo_seletivo.requerimentos.application import preencher

    versao = preencher._conteudo(pessoa)
    return preencher.enviar_atualizacao(
        identidade=d.Titular(pessoa),
        inscricao=pessoa,
        dados=ajustes,
        anterior_exibido_id=anterior.id,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
    )

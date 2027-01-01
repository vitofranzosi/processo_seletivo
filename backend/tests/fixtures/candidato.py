"""Identidades, arquivos e atalhos de sessão do candidato.

As *fixtures* que dependem destes helpers vivem em `tests/conftest.py`, porque são usadas por
diretórios diferentes — integração e autorização — e o pytest só enxerga fixture do conftest da
raiz ou do próprio diretório.

**O que a 010 mudou aqui.** `MARIA` e `JOAO` continuam sendo o contrato que a jornada da `009`
consome, mas os identificadores deixaram de ser derivados do CPF pela chave secreta: agora são
valores fixos e opacos, como os que a aplicação passou a gerar. E `identificar` deixou de escrever
um dicionário na sessão — ela cria a identidade e a credencial, e guarda o identificador. É a mesma
troca que a feature fez no produto: o que estava declarado passou a estar registrado.
"""

from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from processo_seletivo.portal.identidade import IdentidadeDoCandidato
from tests.fixtures.arquivo_pdf import pdf_de
from tests.fixtures.edital import identificador

CPF_MARIA = "123.456.789-09"
# A data de nascimento entrou no núcleo com a `180`: sem ela, toda identidade de teste "faltaria o
# núcleo" e todo envio seria recusado. Uma data só para todas, porque nenhum teste a compara entre
# pessoas; os da `180` criam identidades **sem** ela quando é isso que medem.
NASCIMENTO_PADRAO = date(2000, 1, 1)
MARIA = IdentidadeDoCandidato(
    "cand:00000000000000000000000000000001",
    "Maria Silva",
    CPF_MARIA,
    "m@ex.br",
    NASCIMENTO_PADRAO,
)
CPF_JOAO = "987.654.321-00"
JOAO = IdentidadeDoCandidato(
    "cand:00000000000000000000000000000002",
    "João Souza",
    CPF_JOAO,
    "j@ex.br",
    NASCIMENTO_PADRAO,
)

# O telefone de toda inscrição que a suíte envia **pelo comando** (206, FR-11000): sem ele o envio
# é recusado. Um só para todos, porque nenhum teste o compara entre pessoas; os da `206` gravam
# outro, ou nenhum, quando é isso que medem. `tests.fixtures.comissao.inscrever` não o usa, de
# propósito: ela promove a inscrição pelo queryset, e continua representando também a enviada de
# antes da `206`.
TELEFONE = "(27) 99999-0000"

PERFIL_DOCENTE = identificador(401, 0)
PERFIL_TECNICO = identificador(406, 0)
MODALIDADE_AC = identificador(403, 0)
MODALIDADE_PPP = identificador(404, 0)


def informar(inscricao, fatos, *, identidade):
    """Os dados que o Edital exige, guardados no rascunho como a tela os guarda (280)."""
    from processo_seletivo.inscricoes.application.rascunho import guardar_campos

    guardar_campos(
        identidade=identidade,
        inscricao=inscricao,
        dados={"fatos": {str(chave): str(valor) for chave, valor in fatos.items()}},
    )
    inscricao.refresh_from_db()
    return inscricao


def pdf(nome="diploma.pdf", corpo=b"conteudo"):
    return SimpleUploadedFile(nome, pdf_de(corpo), content_type="application/pdf")


def imagem(nome="foto.pdf"):
    """O que o celular produz ao fotografar um documento — renomeado, como as pessoas fazem."""
    return SimpleUploadedFile(nome, b"\xff\xd8\xff\xe0" + b"0" * 64, content_type="image/jpeg")


def registrar(identidade):
    """A identidade persistida que corresponde ao contrato, com a credencial já provada.

    Reusa a existente quando já há uma com aquele identificador: as *fixtures* compõem, e criar
    duas violaria a unicidade do endereço canônico — que é justamente o invariante que se quer
    exercendo, e não contornando.
    """
    from processo_seletivo.identidade.application.associacao import associar_credencial
    from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity
    from processo_seletivo.inscricoes.domain.pessoais import digitos

    registro, _ = CandidateIdentity.objects.get_or_create(
        subject=identidade.subject,
        defaults={
            "nome_civil": identidade.nome,
            "cpf_normalizado": digitos(identidade.cpf),
            "data_nascimento": identidade.data_nascimento,
            "created_at": timezone.now(),
        },
    )
    if (
        identidade.email
        and not CandidateEmail.objects.filter(email_canonico=identidade.email.lower()).exists()
    ):
        associar_credencial(registro, identidade.email.lower(), identidade.email)
    return registro


def identificar(client, identidade):
    """Deixa a sessão do portal identificada — pelo registro, e não por declaração."""
    registro = registrar(identidade)
    sessao = client.session
    sessao["portal_identidade"] = str(registro.pk)
    sessao.save()
    return registro


def enviada_em_outra_vaga(
    edital, *, telefone, subject=MARIA.subject, ha_dias=1, status="SUBMETIDA"
):
    """Uma inscrição em outra vaga qualquer, enviada (ou não) `ha_dias` atrás (206).

    Gravada direto, e promovida pelo queryset — a única transição que o gatilho da enviada admite
    fora do comando. Serve aos testes do ponto de partida do telefone, que medem a escolha entre
    inscrições anteriores: montá-las pelo comando faria cada caso depender do período, do teto e
    dos documentos. **O CPF é o de Maria em toda linha**, de propósito: é o que deixa provar que a
    busca segue a identidade, e não o CPF.
    """
    import uuid
    from datetime import timedelta

    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    quando = timezone.now() - timedelta(days=ha_dias)
    inscricao = Inscricao.objects.create(
        created_at=quando,
        identity_subject=subject,
        edital=edital,
        profile_id=uuid.uuid4(),
        nome_civil="Maria Silva",
        cpf=CPF_MARIA,
        cpf_normalizado="12345678909",
        email="m@ex.br",
        telefone=telefone,
    )
    if status != "RASCUNHO":
        Inscricao.objects.filter(pk=inscricao.pk).update(
            status="SUBMETIDA",
            protocolo=f"INS-2026-{uuid.uuid4().hex[:8].upper()}",
            submitted_at=quando,
            versao_aceita=VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at"),
            declaracoes_aceitas_em=quando,
        )
    return inscricao

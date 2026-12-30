"""A identidade do candidato na sessão — agora lida de um registro, e não mais declarada.

O ator institucional tem escopo e permissões; o candidato não tem nem uma coisa nem outra. Ele é
titular de uma Inscrição, e titularidade é outra pergunta (`inscricoes/domain/titularidade.py`).
Acrescentar `CANDIDATO` ao mapa de papéis faria o candidato atravessar `require_permission` — e o
dia em que uma permissão fosse concedida a mais, ele praticaria ato institucional.

**Chave de sessão própria** (FR-039). A interface administrativa guarda a dela em
`interface_identidade`; esta fica em `portal_identidade`. As duas coexistem sem se confundir, e
cada canal lê apenas a sua: quem está identificado no `/gestao/` não é candidato, e vice-versa.

**A identificação por declaração saiu.** Quem entra prova o controle de um endereço de e-mail; o
provedor que deixava qualquer pessoa dizer quem era foi removido com a `010`, e com ele o
identificador derivado do CPF pela chave secreta — a dependência que tornava a propriedade de cada
inscrição refém da rotação de um segredo de configuração.

**O que a 010 mudou aqui.** A sessão guarda o **identificador da identidade**, e nada mais. Nome,
CPF e endereço vêm do registro a cada requisição (D-008). A `009` guardava os três na sessão, o que
era correto quando eram declarados e efêmeros; guardá-los agora deixaria a sessão exibir dado
obsoleto até a pessoa sair e entrar — e a regra é que corrigir o nome alcance os rascunhos abertos
(FR-014). O custo é uma consulta por requisição do portal, na ordem das que a página já faz.
"""

from dataclasses import dataclass
from datetime import date, datetime

from django.conf import settings
from django.utils.functional import SimpleLazyObject

from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.domain.pessoais import digitos, formatar_cpf

CHAVE_SESSAO = "portal_identidade"
#: Quando se provou o e-mail que abriu esta sessão (237, D-003).
CHAVE_DA_PROVA = "portal_identidade_provada_em"
PREFIXO_DEMONSTRACAO = "demo"
#: A pessoa já viu, neste acesso, a pendência de identificação (191, D-002). Mora aqui porque é
#: `abrir_sessao` e `encerrar` que delimitam o acesso.
CHAVE_IDENTIFICACAO_MOSTRADA = "portal_identificacao_mostrada"


@dataclass(frozen=True)
class IdentidadeDoCandidato:
    """O que o sistema afirma sobre quem está ali.

    `subject` é o identificador estável, e é o único campo que decide propriedade de inscrição
    (FR-001). Nome, CPF e e-mail são o que a identidade **fornece** — e por isso não são pedidos de
    novo a cada inscrição (FR-005).
    """

    subject: str
    #: Como a pessoa é tratada: o nome social, ou o civil de quem não tem um (243).
    nome: str = ""
    cpf: str = ""
    email: str = ""
    # A data de nascimento do cadastro (180). O envio a lê **daqui**, como lê nome e CPF: o
    # contrato é remontado do registro a cada requisição, e o ato congela o que ele carrega
    # (FR-8308).
    data_nascimento: date | None = None
    #: O do registro, que é o que a inscrição guarda; sem dizê-lo, é o mesmo `nome` (243).
    nome_civil: str = ""

    def __post_init__(self):
        if not self.nome_civil:
            object.__setattr__(self, "nome_civil", self.nome)


def normalizar_cpf(valor: str) -> str:
    """O CPF só com dígitos. Continua exposto daqui porque `rascunho.py` e as views o consomem."""
    return digitos(valor)


def _canal_da_conta(request, candidato):
    from processo_seletivo.portal import canal_da_conta

    # `CHAVE_DO_DESTINO` das views, que importam este módulo.
    return canal_da_conta.da_requisicao(candidato, request.session.get("portal_acesso_destino", ""))


def contexto_candidato(request):
    """A identidade do candidato em todo template do portal, para o cabeçalho poder oferecer `Sair`.

    Separado de `contexto_identidade`, que é da interface administrativa: são dois eixos, com
    chaves de sessão distintas, e um não identifica no outro (FR-039).
    """
    candidato = identidade_da_sessao(request)
    return {
        "candidato": candidato,
        # Onde pedir ajuda quando o sistema não resolve sozinho. No contexto, e não em cada view,
        # porque quem escreve a próxima tela de beco sem saída não vai lembrar de passá-lo.
        # **Preguiçoso**: quase nenhuma tela o mostra, e descobri-lo lê o banco (238).
        "atendimento": SimpleLazyObject(lambda: _canal_da_conta(request, candidato)),
    }


def identidade_da_sessao(request) -> IdentidadeDoCandidato | None:
    return contrato_de(identidade_autenticada(request))


def _registro(identidade_id) -> CandidateIdentity | None:
    return (
        CandidateIdentity.objects.filter(pk=identidade_id).prefetch_related("credenciais").first()
    )


def contrato_de(registro: CandidateIdentity | None) -> IdentidadeDoCandidato | None:
    """O que a jornada da `009` consome, montado a partir do que a `010` persiste (P-008).

    O e-mail é o da credencial **principal**, e não o endereço que autenticou a sessão: é ele que
    vai para a Inscrição, e trocar de caixa não pode trocar o contato de um certame em andamento
    (FR-013).
    """
    if registro is None:
        return None
    principal = next(
        (item for item in registro.credenciais.all() if item.principal),
        None,
    )
    return IdentidadeDoCandidato(
        subject=registro.subject,
        nome=registro.nome,
        cpf=formatar_cpf(registro.cpf_normalizado) if registro.cpf_normalizado else "",
        email=principal.email_como_informado if principal else "",
        data_nascimento=registro.data_nascimento,
        nome_civil=registro.nome_civil,
    )


def abrir_sessao(request, registro: CandidateIdentity, *, provado_em) -> IdentidadeDoCandidato:
    """Autentica — e a primeira coisa que faz é trocar o identificador da sessão (FR-035).

    Sem a rotação, quem induzir a pessoa a usar uma sessão conhecida antes de entrar continua
    dentro dela depois: o desafio inteiro é contornado sem ser tocado. `cycle_key` troca o
    identificador e preserva o conteúdo, que é o necessário para não perder o destino de retorno.

    **`provado_em` é quando o código do e-mail foi conferido, e não agora** (237, D-003). Um convite
    deixado aberto noutro computador entra depois, sem código novo, na conta que o e-mail abre
    naquele momento; com o instante da prova, a sessão que nasce dela já vem de antes do corte.
    """
    request.session.cycle_key()
    request.session[CHAVE_SESSAO] = str(registro.pk)
    renovar_sessao(request, provado_em)
    # Acesso novo, redirecionamento novo (191, D-002): `cycle_key` preserva o conteúdo, e a marca
    # do acesso anterior sobreviveria a ele.
    request.session.pop(CHAVE_IDENTIFICACAO_MOSTRADA, None)
    return contrato_de(registro)


def renovar_sessao(request, instante) -> None:
    """Esta sessão continua depois de um corte: é a de quem praticou o ato (237, FR-13911)."""
    request.session[CHAVE_DA_PROVA] = instante.isoformat()


def prova_da_sessao(request):
    """Quando se provou o e-mail que abriu esta sessão; `None`, na de antes da `237`."""
    provada_em = request.session.get(CHAVE_DA_PROVA)
    return datetime.fromisoformat(provada_em) if provada_em else None


def _vale(request, sessoes_desde) -> bool:
    """A sessão é de depois do corte da conta? Sem corte, toda sessão vale, como sempre valeu."""
    if sessoes_desde is None:
        return True
    provada_em = prova_da_sessao(request)
    return provada_em is not None and provada_em >= sessoes_desde


def ha_sessao(request) -> bool:
    """Há sessão que ainda vale — para quem decide antes de ler o objeto pedido."""
    guardado = request.session.get(CHAVE_SESSAO)
    if not guardado:
        return False
    contas = CandidateIdentity.objects.filter(pk=guardado)
    cortes = list(contas.values_list("sessoes_desde", flat=True))
    if cortes and not _vale(request, cortes[0]):
        encerrar(request)
        return False
    return True


def identidade_autenticada(request) -> CandidateIdentity | None:
    """O registro, para quem precisa dele — e não do contrato.

    A sessão que não vale mais perde a chave aqui, e a resposta é a de quem não entrou.
    """
    guardado = request.session.get(CHAVE_SESSAO)
    if not guardado:
        return None
    registro = _registro(guardado)
    if registro is not None and not _vale(request, registro.sessoes_desde):
        encerrar(request)
        return None
    return registro


def encerrar(request):
    request.session.pop(CHAVE_SESSAO, None)
    request.session.pop(CHAVE_DA_PROVA, None)
    request.session.pop(CHAVE_IDENTIFICACAO_MOSTRADA, None)


def provedor_de_demonstracao() -> bool:
    """Sobrevive apenas como armadilha, e nunca devolve verdade em produção.

    A tela que esta variável habilitava **não existe mais** (FR-048). A recusa de inicialização que
    ela dispara em `production.py` continua ativa de propósito: se a identificação por declaração
    voltar, por descuido ou por atalho de alguém com pressa, produção não sobe.
    """
    return bool(getattr(settings, "PORTAL_IDENTIDADE_DEMO", False))

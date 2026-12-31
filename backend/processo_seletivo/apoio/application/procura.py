"""Achar quem escreveu, dentro da unidade de quem atende (236, FR-13801, FR-13810 a FR-13814).

**O alcance é a inscrição na unidade** (decisão 002): a conta do candidato não tem unidade. Quem só
tem inscrição noutra responde como inexistente, por qualquer dado — dizer "é de outra unidade" já
contaria algo. Quem não tem inscrição em lugar nenhum só se acha pelo e-mail inteiro.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import timedelta
from difflib import SequenceMatcher

from django.contrib.auth import get_user_model
from django.db.models import CharField, Exists, Func, OuterRef, Q
from django.utils import timezone

from processo_seletivo.apoio.application.retencao import concluiu
from processo_seletivo.apoio.domain import frases, nomes
from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.identidade.domain.enderecos import canonizar
from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity, DesafioDeAcesso
from processo_seletivo.inscricoes.domain.pessoais import digitos, mascarar_cpf
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared import requisicao
from processo_seletivo.shared.api.problems import DomainError

PISO = 3
TETO = 20
TETO_DA_EQUIPE = 10

#: Os domínios que a pessoa provavelmente quis digitar, e os que se parecem com eles e existem.
DOMINIOS_COMUNS = (
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com.br",
    "yahoo.com",
    "icloud.com",
    "ifes.edu.br",
    "uol.com.br",
    "bol.com.br",
    "terra.com.br",
)
_PARECIDOS_QUE_EXISTEM = {
    "ymail.com",
    "mail.com",
    "email.com",
    "gmx.com",
    "live.com",
    "msn.com",
    "hotmail.com.br",
    "outlook.com.br",
}
#: Os outros institutos federais: diferem do Ifes por uma ou duas letras, e são de gente que se
#: inscreve aqui. Um erro de digitação dentro dessa forma não se distingue de um endereço certo.
_INSTITUTO_FEDERAL = re.compile(r"if[a-z]{1,4}(\.edu)?\.br")
_SEMELHANCA = 0.84
#: Mais folgada que a de cima: aqui o endereço existe, e quem atende o lê antes de abrir.
_PARECIDO = 0.7


def nao_encontrado():
    return DomainError("not_found", "Recurso não encontrado.", 404)


#: As vogais e o "ç" que se escrevem com e sem sinal em nome de gente.
_COM_SINAL = "áàâãäéèêëíìîïóòôõöúùûüçñ"
_SEM_SINAL = "aaaaaeeeeiiiiooooouuuucn"


class _SemAcento(Func):
    """O texto em minúsculas e sem acento, no banco: quem escreve o e-mail raramente acentua."""

    template = f"TRANSLATE(LOWER(%(expressions)s), '{_COM_SINAL}', '{_SEM_SINAL}')"
    output_field = CharField()

    def as_sqlite(self, compiler, connection, **extra):
        return self.as_sql(compiler, connection, template="LOWER(%(expressions)s)", **extra)


def _com_as_palavras(consulta, campo, termo):
    """Todas as palavras do termo no campo, em qualquer ordem, com ou sem acento."""
    # O nome colado de um arquivo do macOS vem com o acento separado da letra.
    limpo = (
        unicodedata.normalize("NFC", termo).lower().translate(str.maketrans(_COM_SINAL, _SEM_SINAL))
    )
    consulta = consulta.annotate(_procurado=_SemAcento(campo))
    for palavra in limpo.split():
        consulta = consulta.filter(_procurado__contains=palavra)
    return consulta


def inscricoes_da_unidade(ator):
    return Inscricao.objects.filter(edital__institution_scope=ator.institution_scope)


def conta_ao_alcance(ator, conta_id):
    """A conta, se quem atende a alcança; senão, 404 — a mesma resposta da inexistente."""
    conta = CandidateIdentity.objects.filter(pk=conta_id).first()
    if conta is None:
        raise nao_encontrado()
    dela = Inscricao.objects.filter(identity_subject=conta.subject)
    if dela.filter(edital__institution_scope=ator.institution_scope).exists() or not dela.exists():
        return conta
    raise nao_encontrado()


@dataclass
class Achado:
    """Uma pessoa na lista: o bastante para distinguir homônimos, e nada além (FR-13812)."""

    conta: CandidateIdentity
    cpf: str
    email: str
    inscricoes: list

    @property
    def situacoes(self):
        return [
            f"Edital {i.edital.number}/{i.edital.year}, {frases.SITUACOES[i.status]}"
            for i in self.inscricoes
        ]


@dataclass
class EnderecoSemConta:
    """Um endereço que pediu código e nunca concluiu a autenticação (FR-13813)."""

    chave: object
    endereco: str
    pedidos: int
    aceitos: int
    ultimo_em: object
    dominio_provavel: str = ""


@dataclass
class Achados:
    pessoas: list = field(default_factory=list)
    ha_mais: bool = False
    enderecos: list = field(default_factory=list)
    equipe: list = field(default_factory=list)
    referencia: str = ""
    curto: bool = False
    #: Endereços iguais antes do "@", com domínio parecido, quando o digitado nada achou (247).
    parecidos: list = field(default_factory=list)
    #: Só números, e menos que os onze do CPF: a procura não acha por parte dele.
    cpf_incompleto: bool = False

    @property
    def vazio(self):
        return not (self.pessoas or self.enderecos or self.equipe or self.referencia)


def procurar(ator, termo):
    termo = " ".join((termo or "").split())
    if len(termo) < PISO:
        return Achados(curto=True)
    achados = Achados(referencia=_referencia(termo))
    subjects = _pelo_protocolo(ator, termo) or _pelo_cpf(ator, termo)
    if subjects is None:
        subjects = _pelo_nome_ou_email(ator, termo)
        achados.enderecos = enderecos_sem_conta(termo)
        achados.equipe = pessoas_da_equipe(ator, termo)
    achados.ha_mais = len(subjects) > TETO
    achados.pessoas = _montar(ator, subjects)[:TETO]
    if achados.vazio:
        achados.parecidos = _emails_parecidos(ator, termo)
        so_numeros = not any(letra.isalpha() for letra in termo)
        achados.cpf_incompleto = so_numeros and len(digitos(termo)) < 11
    return achados


def _emails_parecidos(ator, termo):
    """Os e-mails que diferem do digitado só no domínio, e por pouco (247, FR-14943).

    **Só entre os que quem consulta já alcança**: a conta com inscrição nesta unidade, e o endereço
    que pediu código e nunca entrou, onde mora quase todo erro de digitação. Sugerir o de conta de
    outra unidade contaria que ela existe.
    """
    antes, arroba, dominio = canonizar(termo).rpartition("@")
    if not (antes and arroba and dominio) or " " in termo:
        return []
    da_unidade = inscricoes_da_unidade(ator).filter(
        identity_subject=OuterRef("identidade__subject")
    )
    achados = (
        CandidateEmail.objects.filter(Exists(da_unidade), email_canonico__startswith=f"{antes}@")
        .order_by("email_canonico")
        .values_list("email_canonico", flat=True)[:TETO]
    )
    sem_conta = [achado.endereco for achado in enderecos_sem_conta(f"{antes}@")]
    return [
        endereco
        for endereco in (*achados, *(e for e in sem_conta if e.startswith(f"{antes}@")))
        if SequenceMatcher(None, dominio, endereco.rpartition("@")[2]).ratio() >= _PARECIDO
    ]


def _referencia(termo):
    """O código de referência, quando existe ou quando só pode ser um.

    "FERNANDA" tem oito letras do alfabeto do código: sem registro e sem algarismo nem traço, o
    termo é um nome, e não um código que não se achou.
    """
    codigo = requisicao.normalizar_referencia(termo)
    if not codigo:
        return ""
    if TentativaNaoConcluida.objects.filter(referencia=codigo).exists():
        return codigo
    return codigo if any(letra.isdigit() or letra == "-" for letra in termo) else ""


def _pelo_protocolo(ator, termo):
    from processo_seletivo.convocacao.models import RenunciaAVaga
    from processo_seletivo.recursos.models import Recurso

    protocolo = termo.upper().replace(" ", "")
    prefixo = protocolo.partition("-")[0]
    da_unidade = inscricoes_da_unidade(ator)
    if prefixo == "INS":
        achadas = da_unidade.filter(protocolo=protocolo)
    elif prefixo == "REC":
        achadas = da_unidade.filter(
            pk__in=Recurso.objects.filter(protocolo=protocolo).values("inscricao")
        )
    elif prefixo == "REN":
        achadas = da_unidade.filter(
            pk__in=RenunciaAVaga.objects.filter(protocolo=protocolo).values("inscricao")
        )
    else:
        return None
    return list(achadas.values_list("identity_subject", flat=True))


def _pelo_cpf(ator, termo):
    """Só o CPF inteiro: com parte dele, a lista mostraria gente que ninguém procurou."""
    cpf = digitos(termo)
    if any(letra.isalpha() for letra in termo) or len(cpf) != 11:
        return None
    da_unidade = list(
        inscricoes_da_unidade(ator)
        .filter(cpf_normalizado=cpf)
        .values_list("identity_subject", flat=True)
        .distinct()
    )
    if not da_unidade:
        return []
    # A segunda conta da mesma pessoa, sem inscrição: só porque a primeira é desta unidade.
    sem_inscricao = _sem_inscricao().filter(cpf_normalizado=cpf).values_list("subject", flat=True)
    return list(dict.fromkeys([*da_unidade, *sem_inscricao]))


def _sem_inscricao():
    return CandidateIdentity.objects.exclude(
        Exists(Inscricao.objects.filter(identity_subject=OuterRef("subject")))
    )


def outras_contas(ator, conta):
    """As outras contas com o mesmo CPF, na forma da lista da procura (236, EC-3).

    Quem entrou com um segundo e-mail tem duas contas, e a página de uma dizia "não começou nenhuma
    inscrição" sem falar da outra. **Só quando uma das duas é da unidade**: a que só tem inscrição
    noutra não se menciona, e duas contas sem inscrição não dizem nada a esta unidade.
    """
    if not conta.cpf_normalizado:
        return []
    achadas = [
        achado
        for achado in _montar(ator, _pelo_cpf(ator, conta.cpf_normalizado) or [])
        if achado.conta.pk != conta.pk
    ]
    return achadas


def _pelo_nome_ou_email(ator, termo):
    da_unidade = inscricoes_da_unidade(ator)
    achados = [
        *_com_as_palavras(da_unidade, "nome", termo)
        .values_list("identity_subject", flat=True)
        .distinct()[: TETO + 1],
        *da_unidade.filter(email__icontains=termo)
        .values_list("identity_subject", flat=True)
        .distinct()[: TETO + 1],
    ]
    # A conta pode ter hoje outro nome ou outro e-mail que não o do dia da inscrição.
    com_inscricao = CandidateIdentity.objects.filter(
        Exists(da_unidade.filter(identity_subject=OuterRef("subject")))
    )
    for pela_conta in (
        _com_as_palavras(com_inscricao, "nome", termo),
        com_inscricao.filter(credenciais__email_canonico__icontains=termo),
    ):
        achados += pela_conta.values_list("subject", flat=True).distinct()[: TETO + 1]
    if "@" in termo:
        achados += (
            _sem_inscricao()
            .filter(credenciais__email_canonico=canonizar(termo))
            .values_list("subject", flat=True)
        )
    return list(dict.fromkeys(achados))


def _montar(ator, subjects):
    contas = CandidateIdentity.objects.filter(subject__in=subjects).prefetch_related("credenciais")
    por_pessoa = {}
    for inscricao in (
        inscricoes_da_unidade(ator)
        .filter(identity_subject__in=subjects)
        .select_related("edital")
        .order_by("-created_at")
    ):
        por_pessoa.setdefault(inscricao.identity_subject, []).append(inscricao)
    achados = []
    for conta in contas:
        dela = por_pessoa.get(conta.subject, [])
        principal = next((c for c in conta.credenciais.all() if c.principal), None)
        achados.append(
            Achado(
                conta=conta,
                cpf=mascarar_cpf(conta.cpf_normalizado) if conta.cpf_normalizado else "",
                email=principal.email_canonico if principal else "",
                inscricoes=dela,
            )
        )
    return sorted(achados, key=lambda item: (item.conta.nome.lower(), str(item.conta.pk)))


# --- Os endereços que nunca entraram -------------------------------------------------------------


#: Os pedidos feitos para um endereço que ainda não é de conta nenhuma: entrar com ele, ou
#: acrescentá-lo a uma conta. Os outros códigos vão a endereço já provado.
_PARA_ENDERECO_NOVO = (
    DesafioDeAcesso.Finalidade.ENTRAR,
    DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL,
)


def _pedidos_sem_conta():
    return DesafioDeAcesso.objects.filter(finalidade__in=_PARA_ENDERECO_NOVO).exclude(
        concluiu("email_canonico")
    )


def so_para_acrescentar(endereco):
    """Todo pedido deste endereço foi para acrescentá-lo a uma conta que já existe."""
    finalidades = {
        *DesafioDeAcesso.objects.filter(email_canonico=endereco).values_list(
            "finalidade", flat=True
        ),
        *_barrados_sem_conta()
        .filter(endereco=endereco)
        .values_list("detalhe__finalidade", flat=True),
    }
    return finalidades == {DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL}


def _barrados_sem_conta():
    """Os pedidos que um limite barrou: não geram código, e só existem como tentativa (235).

    Num polo, a 31ª pessoa da hora é barrada no primeiro pedido dela, e é este o único registro.
    """
    return TentativaNaoConcluida.objects.filter(
        ato=nomes.PEDIR_CODIGO,
        pessoa="",
        detalhe__finalidade__in=_PARA_ENDERECO_NOVO,
    ).exclude(concluiu("endereco"))


def enderecos_sem_conta(termo):
    termo = termo.lower()
    pedidos = [
        (quando, endereco, chave, envio == DesafioDeAcesso.Envio.ACEITO)
        for quando, endereco, chave, envio in _pedidos_sem_conta()
        .filter(email_canonico__icontains=termo)
        .order_by("-criado_em")
        .values_list("criado_em", "email_canonico", "pk", "envio")[:200]
    ] + [
        (quando, endereco, chave, False)
        for quando, endereco, chave in _barrados_sem_conta()
        .filter(endereco__icontains=termo)
        .order_by("-ocorrida_em")
        .values_list("ocorrida_em", "endereco", "pk")[:200]
    ]
    vistos = {}
    for quando, endereco, chave, aceito in sorted(pedidos, key=lambda p: p[0], reverse=True):
        item = vistos.get(endereco)
        if item is None:
            if len(vistos) == TETO:
                break
            item = vistos[endereco] = EnderecoSemConta(
                chave=chave,
                endereco=endereco,
                pedidos=0,
                aceitos=0,
                ultimo_em=quando,
                dominio_provavel=dominio_provavel(endereco),
            )
        item.pedidos += 1
        item.aceitos += aceito
    return list(vistos.values())


def endereco_do_pedido(pedido_id):
    """O endereço de um pedido, ou de um barrado, enquanto continuar sem conta (decisão 004)."""
    if pedido := _pedidos_sem_conta().filter(pk=pedido_id).first():
        return pedido.email_canonico
    if barrado := _barrados_sem_conta().filter(pk=pedido_id).first():
        return barrado.endereco
    raise nao_encontrado()


def dominio_provavel(endereco):
    """O domínio comum que difere por pouco do digitado, ou vazio. Hipótese, e nunca correção."""
    dominio = endereco.rpartition("@")[2]
    if not dominio or dominio in DOMINIOS_COMUNS or dominio in _PARECIDOS_QUE_EXISTEM:
        return ""
    if _INSTITUTO_FEDERAL.fullmatch(dominio):
        return ""
    melhor = max(DOMINIOS_COMUNS, key=lambda comum: SequenceMatcher(None, dominio, comum).ratio())
    return melhor if SequenceMatcher(None, dominio, melhor).ratio() >= _SEMELHANCA else ""


# --- A equipe -----------------------------------------------------------------------------------


def pessoas_da_equipe(ator, termo):
    """`[(identificador, nome)]` de quem tem acesso ou comissão nesta unidade."""
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.seguranca.application import acessos

    achadas = {}
    com_acesso = acessos.em_vigor().filter(escopo=ator.institution_scope).values("pessoa_id")
    for pessoa in (
        get_user_model()
        .objects.filter(pk__in=com_acesso)
        .filter(Q(first_name__icontains=termo) | Q(email__icontains=termo))
        .order_by("first_name")[:TETO_DA_EQUIPE]
    ):
        achadas[pessoa.username] = acessos.nome_legivel(pessoa)
    for subject, rotulo in (
        MembroComissao.objects.filter(
            ativo=True, processo__institution_scope=ator.institution_scope
        )
        .filter(Q(display_label__icontains=termo) | Q(identity_subject__icontains=termo))
        .values_list("identity_subject", "display_label")
        .order_by("identity_subject")[:100]
    ):
        if len(achadas) >= TETO_DA_EQUIPE:
            break
        achadas.setdefault(subject, rotulo or subject)
    return sorted(achadas.items(), key=lambda par: par[1].lower())


# --- O correio, para todo mundo -------------------------------------------------------------------


@dataclass(frozen=True)
class FalhaNoEnvio:
    falharam: int
    total: int


def falha_geral_no_envio(agora=None):
    """`FalhaNoEnvio` quando muitos códigos não saíram na última hora; senão, `None` (FR-13814).

    Ao menos três falhas e um quarto do total: um endereço errado sozinho não é indício de nada.
    """
    agora = agora or timezone.now()
    resultados = list(
        EnvioDeMensagem.objects.filter(
            tipo=nomes.CODIGO_DE_ACESSO, iniciado_em__gte=agora - timedelta(hours=1)
        ).values_list("resultado", flat=True)
    )
    falharam = sum(1 for resultado in resultados if resultado != dos_avisos.ACEITA)
    if falharam < 3 or falharam * 4 < len(resultados):
        return None
    return FalhaNoEnvio(falharam=falharam, total=len(resultados))


def credenciais_de(conta):
    return list(
        CandidateEmail.objects.filter(identidade=conta).order_by("-principal", "created_at")
    )

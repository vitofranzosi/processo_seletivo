"""As telas de gestão de acessos: a da unidade e a institucional (107).

**Dois níveis** (`D-002`). O institucional concede e revoga um papel só, o Administrador de acessos,
numa unidade escolhida. A unidade define, de uma vez, os papéis que uma pessoa tem ali (254): marcar
é conceder, desmarcar é revogar. A lista e a busca são comuns aos dois.

**As telas pedem capacidade, e não papel** (`D-001`): quem concede na unidade é proposta da `106`, e
se o usuário decidir que o Gestor concede, muda o catálogo e nenhuma linha daqui.

**Nada grava antes da confirmação, e a confirmação não confia na primeira etapa** (`D-003`). O
envio `conferir` só lê; o `confirmar` chama os comandos de `seguranca`, que reconferem tudo
sob a trava e gravam o ato e a trilha na mesma transação. A unidade do nível da unidade nunca vem
do formulário (`FR-3109`).

**O papel vale na unidade inteira ou num Processo só** (259), e a tela é a mesma: o que muda é o
Processo, que vem do endereço (`?processo=`). Por isso ele não passa pela porta do não publicado
(112), e o que se mostra dele aqui é só o código e o título.

**Quem, onde e o quê, numa página** (260). As duas primeiras respostas moram no endereço, e cada
escolha pede a página de novo: os papéis marcados são sempre os que a pessoa tem naquele lugar, e
nenhuma marca atravessa a troca de pessoa ou de alcance.

**Só a sessão institucional chega aqui** (`FR-3127`). A demonstração não tem as capacidades de
acesso — o seletor desenha só os papéis do `PAPEIS` —, e a conferência de origem é a segunda
barreira, para o dia em que alguém as acrescentar ao mapa.
"""

from dataclasses import dataclass
from urllib.parse import urlencode
from uuid import UUID

from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.acessos import (
    ADMINISTRADOR_DE_ACESSOS,
    ADMINISTRAR,
    CONSULTAR,
    ESCOPO_INSTITUCIONAL,
    GERIR,
    INTEGRANTE,
    PAPEIS_NO_PROCESSO,
)
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError

# O que cada papel permite, em palavras de quem o recebe (`FR-3108`, `FR-3116`). Os oito do `PAPEIS`
# já têm a frase da tela de entrada (075); os dois daqui são os do catálogo de acesso.
ALCANCE_DOS_PAPEIS_DE_ACESSO = {
    INTEGRANTE: (
        "Entra na unidade sem permissão nenhuma. Quem integra uma comissão já entra por ela, e "
        "não precisa deste papel."
    ),
    ADMINISTRADOR_DE_ACESSOS: (
        "Concede e revoga os papéis operacionais da unidade, e consulta quem atua nela. Não conduz "
        "Processo nem Edital, e não concede papel de acesso."
    ),
}

# Os papéis que a unidade concede, pela natureza do trabalho (254, FR-15802). A suíte cobra que cada
# papel concedível esteja em um grupo, e em um só.
GRUPOS_DE_PAPEIS = (
    ("Edital e publicação", ("elaborador", "homologador", "publicador")),
    ("Recursos", ("julgador",)),
    ("Condução dos Processos", ("gestor",)),
    ("Depois da convocação", ("formalizacao", "exportador")),
    ("Atendimento, captação e divulgação", ("apoio", "captacao", "comunicacao")),
    ("Consulta e outros", ("auditor", "participante-piloto-assistente", INTEGRANTE)),
)
CADEIA_DO_EDITAL = {"elaborador", "homologador", "publicador"}


@dataclass(frozen=True)
class Nivel:
    """Um dos dois níveis de administração (`D-002`)."""

    chave: str
    titulo: str
    ler: str
    conceder: str
    base_ler: str
    base_conceder: str
    rota: str
    rota_conceder: str

    @property
    def institucional(self):
        return self.chave == "institucional"

    def escopo_do_ator(self, ator):
        # O nível da unidade age na unidade ativa; o institucional, só no escopo institucional — a
        # pessoa que também atua numa unidade troca para ele no seletor da barra.
        return ESCOPO_INSTITUCIONAL if self.institucional else ator.institution_scope

    def papeis(self):
        """Os papéis que este nível concede, com o nome e o alcance em palavras."""
        if self.institucional:
            chaves = [ADMINISTRADOR_DE_ACESSOS]
        else:
            chaves = [*identidade.PAPEIS, INTEGRANTE]
        catalogo = acessos.catalogo()
        return [
            {"chave": chave, "nome": catalogo[chave][0], "alcance": alcance(chave)}
            for chave in chaves
        ]


UNIDADE = Nivel(
    chave="unidade",
    titulo="Acessos da unidade",
    ler=CONSULTAR,
    conceder=GERIR,
    base_ler="consultar os acessos da unidade",
    base_conceder="conceder e revogar os acessos da unidade",
    rota="interface:acessos",
    rota_conceder="interface:acessos-conceder",
)
INSTITUCIONAL = Nivel(
    chave="institucional",
    titulo="Administração de acessos",
    ler=ADMINISTRAR,
    conceder=ADMINISTRAR,
    base_ler="administrar os acessos das unidades",
    base_conceder="administrar os acessos das unidades",
    rota="interface:administracao-de-acessos",
    rota_conceder="interface:administracao-de-acessos-conceder",
)
NIVEIS = {UNIDADE.chave: UNIDADE, INSTITUCIONAL.chave: INSTITUCIONAL}


def alcance(papel):
    return identidade.DESCRICOES.get(papel) or ALCANCE_DOS_PAPEIS_DE_ACESSO.get(papel, "")


def _ator_do_nivel(request, nivel, permissao, base):
    """O ator que pode exercer `permissao` no nível, ou a recusa que diz o que falta.

    A capacidade se lê do ator, que só tem as permissões do escopo ativo; no institucional, o escopo
    ativo precisa ser o institucional. A recusa nomeia a base (`FR-481` da `033`), e a sessão de
    demonstração é recusada depois, pela origem (`FR-3127`).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    require_authorization_base(
        ator.can(permissao) and ator.institution_scope == nivel.escopo_do_ator(ator),
        bases=[base_de_permissao(base)],
    )
    if identidade.resolucao_institucional(request).pessoa is None:
        raise DomainError(
            "so_entrada_institucional",
            "A gestão de acessos é da entrada institucional; a demonstração não a alcança.",
            403,
        )
    return ator


def _unidades():
    from processo_seletivo.unidades.models import Unidade

    return {unidade.codigo: unidade for unidade in Unidade.objects.order_by("codigo")}


def _nome_da_unidade(codigo, unidades=None):
    unidades = unidades if unidades is not None else _unidades()
    return identidade.rotulo_do_escopo(codigo, unidades)


def _processo_do_endereco(request, ator):
    """O Processo de `?processo=`, da unidade ativa, ou `None` sem o parâmetro (259).

    O de outra unidade é indistinguível do inexistente, como em toda a gestão.
    """
    from processo_seletivo.processos.models import ProcessoSeletivo

    if not (pedido := request.GET.get("processo")):
        return None
    try:
        chave = UUID(pedido)
    except ValueError as erro:
        raise Http404 from erro
    processo = ProcessoSeletivo.objects.filter(
        pk=chave, institution_scope=ator.institution_scope
    ).first()
    if processo is None:
        raise Http404
    return processo


def _exigir_a_mesma_unidade(request, ator):
    """A página foi aberta na unidade em que a pessoa está agora (259).

    A unidade ativa é da sessão, e trocá-la em outra aba muda o que esta página gravaria. O campo
    só confere: a unidade do ato continua sendo a da sessão (`FR-3109`).
    """
    if request.POST.get("unidade") != ator.institution_scope:
        _recusar_outra_unidade(ator)


def _recusar_outra_unidade(ator):
    raise DomainError(
        "unidade_trocada",
        "Esta página foi aberta em outra unidade, e agora você está em "
        f"{_nome_da_unidade(ator.institution_scope)}. Nada foi gravado. Recomece por Acessos "
        "da unidade.",
        409,
    )


def _exigir_a_escolha_da_mesma_unidade(request, ator):
    """A mesma conferência nas escolhas de quem e onde, que são endereços (260, FR-16404).

    Sem ela, trocar a unidade em outra aba faria as escolhas seguirem na outra, sob o nome da
    primeira. A recusa, como qualquer outra daqui, `conceder.js` abre por inteiro.
    """
    if request.GET.get("unidade", ator.institution_scope) != ator.institution_scope:
        _recusar_outra_unidade(ator)


def _endereco(rota, *args, **parametros):
    limpos = {chave: valor for chave, valor in parametros.items() if valor}
    return reverse(rota, args=args) + (f"?{urlencode(limpos)}" if limpos else "")


@require_http_methods(["GET"])
def lista(request, nivel):
    """Quem atua no escopo do nível, e o histórico das concessões e revogações (`FR-3106`)."""
    nivel = NIVEIS[nivel]
    ator = _ator_do_nivel(request, nivel, nivel.ler, nivel.base_ler)
    if ator is None:
        return identidade.pedir_identificacao(request)
    if not nivel.institucional:
        if processo := _processo_do_endereco(request, ator):
            return _do_processo(request, ator, processo)
        if request.GET.get("em") == "processo":
            return _escolher_o_processo(request, ator)
    unidades = _unidades()
    pode_conceder = ator.can(nivel.conceder)
    if nivel.institucional:
        grupos = [
            {
                "unidade": unidade,
                "vinculos": [_linha(nivel, v, ator, pode_conceder) for v in vinculos],
            }
            for unidade, vinculos in acessos.administradores_por_unidade(ator)
        ]
        eventos = acessos.historico(
            ator,
            permissao=nivel.ler,
            no_escopo=ESCOPO_INSTITUCIONAL,
            escopos=list(unidades),
            papeis=[ADMINISTRADOR_DE_ACESSOS],
        )
    else:
        grupos = [
            {
                "unidade": unidades.get(ator.institution_scope),
                "vinculos": [
                    _linha(nivel, v, ator, pode_conceder)
                    for v in acessos.vinculos_vigentes_da_unidade(ator)
                ],
            }
        ]
        eventos = acessos.historico(
            ator,
            permissao=nivel.ler,
            no_escopo=ator.institution_scope,
            escopos=[ator.institution_scope],
        )
    autores = acessos.nomes_dos_autores(
        [v["vinculo"].concedido_por for g in grupos for v in g["vinculos"]]
        + [evento[2] for evento in eventos]
    )
    for grupo in grupos:
        for linha in grupo["vinculos"]:
            linha["quem_concedeu"] = autores.get(linha["vinculo"].concedido_por, "")
    catalogo = acessos.catalogo()
    da_unidade = {}
    if not nivel.institucional:
        linhas = grupos[0]["vinculos"]
        da_unidade = {
            **_alem_dos_papeis(ator),
            "pessoas": _por_pessoa(linhas, ator, pode_conceder),
            "por_papel": _por_papel(linhas) if request.GET.get("ver") == "papel" else None,
        }
    return render(
        request,
        "interface/acessos.html",
        {
            **da_unidade,
            "nivel": nivel,
            "codigo": ator.institution_scope,
            "nome_da_unidade": _nome_da_unidade(ator.institution_scope, unidades),
            "grupos": grupos,
            "historico": [
                {
                    "tipo": tipo,
                    "quando": quando,
                    "por": autores.get(por, por),
                    "motivo": motivo,
                    "pessoa": acessos.nome_legivel(vinculo.pessoa),
                    # A suspensão não é de papel: alcança todos os da pessoa na unidade.
                    "papel": (
                        ""
                        if tipo in ("suspensao", "reversao")
                        else catalogo.get(vinculo.papel, (vinculo.papel,))[0]
                    ),
                    "unidade": _nome_da_unidade(vinculo.escopo, unidades),
                    "processo": getattr(vinculo, "processo", None),
                }
                for tipo, quando, por, motivo, vinculo in eventos
            ],
            "pode_conceder": pode_conceder,
            "feito": request.GET.get("feito", ""),
        },
    )


POR_PAGINA = 20
#: Quantos Processos a página de conceder oferece por vez (260): os mais novos, ou os da busca.
SUGERIDOS = 5


def _busca_de_processo(request):
    return (request.GET.get("q") or "").replace("\x00", "").strip()[:100]


def _escolher_o_processo(request, ator):
    """Os Processos em andamento, para consultar quem tem papel em cada um (259).

    Uma unidade tem dezenas deles: busca por código ou título, e uma página por vez.
    """
    busca = _busca_de_processo(request)
    pagina = Paginator(acessos.processos_da_unidade(ator, busca), POR_PAGINA).get_page(
        request.GET.get("pagina")
    )
    da_busca = {"em": "processo", "q": busca}
    return render(
        request,
        "interface/acessos_processos.html",
        {
            "nivel": UNIDADE,
            "nome_da_unidade": _nome_da_unidade(ator.institution_scope),
            "busca": busca,
            "pagina": pagina,
            "processos": [
                {
                    "processo": processo,
                    "endereco": _endereco(UNIDADE.rota, processo=processo.pk),
                }
                for processo in pagina
            ],
            "anterior": (
                _endereco(UNIDADE.rota, **da_busca, pagina=pagina.previous_page_number())
                if pagina.has_previous()
                else ""
            ),
            "seguinte": (
                _endereco(UNIDADE.rota, **da_busca, pagina=pagina.next_page_number())
                if pagina.has_next()
                else ""
            ),
        },
    )


def _do_processo(request, ator, processo):
    """Quem tem papel só neste Processo, e quem já o tem pela unidade (259)."""
    pode_conceder = ator.can(GERIR)
    linhas = [
        _linha(UNIDADE, vinculo, ator, pode_conceder)
        for vinculo in acessos.nos_processos()
        .filter(processo=processo)
        .select_related("pessoa")
        .order_by("pessoa__username", "papel")
    ]
    pela_unidade = {}
    for vinculo in (
        acessos.que_valem()
        .filter(escopo=ator.institution_scope, papel__in=PAPEIS_NO_PROCESSO)
        .select_related("pessoa")
        .order_by("pessoa__first_name", "pessoa__username")
    ):
        pela_unidade.setdefault(vinculo.papel, []).append(vinculo.pessoa)
    eventos = acessos.historico(
        ator,
        permissao=CONSULTAR,
        no_escopo=ator.institution_scope,
        escopos=[ator.institution_scope],
        processo=processo,
    )
    autores = acessos.nomes_dos_autores([evento[2] for evento in eventos])
    catalogo = acessos.catalogo()
    return render(
        request,
        "interface/acessos_do_processo.html",
        {
            "nivel": UNIDADE,
            "nome_da_unidade": _nome_da_unidade(ator.institution_scope),
            "processo": processo,
            "aberto": _aberto(processo),
            "pessoas": _por_pessoa(linhas, ator, pode_conceder and _aberto(processo)),
            "suspensas_aqui": _suspensas_aqui(ator.institution_scope),
            "pela_unidade": [
                {
                    "papel": catalogo[papel][0],
                    "pessoas": [
                        {"identificador": p.username, "nome": acessos.nome_legivel(p)}
                        for p in pela_unidade.get(papel, [])
                    ],
                }
                for papel in PAPEIS_NO_PROCESSO
            ],
            "historico": [
                {
                    "tipo": tipo,
                    "quando": quando,
                    "por": autores.get(por, por),
                    "motivo": motivo,
                    "pessoa": acessos.nome_legivel(vinculo.pessoa),
                    "papel": catalogo.get(vinculo.papel, (vinculo.papel,))[0],
                }
                for tipo, quando, por, motivo, vinculo in eventos
            ],
            "pode_conceder": pode_conceder and _aberto(processo),
            "feito": request.GET.get("feito", ""),
        },
    )


def _aberto(processo):
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    return processo.status not in PROCESSO_FINAL


def _suspensas_aqui(escopo):
    from processo_seletivo.seguranca.models import SuspensaoNaUnidade

    return set(
        SuspensaoNaUnidade.objects.filter(escopo=escopo, reversao__isnull=True).values_list(
            "pessoa__username", flat=True
        )
    )


def comissoes_que_abrem(escopo, *, subject=None):
    """As participações que dão acesso à unidade: ativas, em Processo que não terminou (249, D-001).

    Só de pessoa institucional: a identidade de demonstração entra pelo seletor.
    """
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    consulta = MembroComissao.objects.filter(
        ativo=True,
        processo__institution_scope=escopo,
        identity_subject__startswith=PREFIXO_DO_IDENTIFICADOR,
    ).exclude(processo__status__in=PROCESSO_FINAL)
    if subject is not None:
        consulta = consulta.filter(identity_subject=subject)
    return list(
        consulta.select_related("processo").order_by("processo__institutional_code", "criado_em")
    )


def _alem_dos_papeis(ator):
    """Quem entra pela comissão e quem está suspenso na unidade, para a tela (FR-15214)."""
    from django.contrib.auth import get_user_model

    from processo_seletivo.seguranca.models import SuspensaoNaUnidade

    escopo = ator.institution_scope
    por_pessoa = {}
    for membro in comissoes_que_abrem(escopo):
        por_pessoa.setdefault(membro.identity_subject, []).append(membro)
    contas = {c.username: c for c in get_user_model().objects.filter(username__in=por_pessoa)}
    abertas = list(
        SuspensaoNaUnidade.objects.filter(escopo=escopo, reversao__isnull=True)
        .select_related("pessoa")
        .order_by("-suspensa_em")
    )
    suspensas = {s.pessoa.username for s in abertas}
    pela_comissao = [
        {
            "identificador": subject,
            "pessoa": acessos.nome_legivel(contas[subject]),
            "email": contas[subject].email,
            "suspensa": subject in suspensas or not contas[subject].is_active,
            "comissoes": membros,
        }
        for subject, membros in por_pessoa.items()
        if subject in contas
    ]
    pela_comissao.sort(key=lambda linha: (linha["pessoa"].casefold(), linha["identificador"]))
    return {
        "pela_comissao": pela_comissao,
        "suspensas": [
            {
                "identificador": s.pessoa.username,
                "pessoa": acessos.nome_legivel(s.pessoa),
                "email": s.pessoa.email,
                "desde": s.suspensa_em,
                "motivo": s.motivo,
            }
            for s in abertas
        ],
        "suspensas_aqui": suspensas,
    }


def _por_pessoa(linhas, ator, pode_conceder):
    """Uma linha por pessoa, com todos os papéis dela (254, FR-15800)."""
    pessoas = {}
    for linha in linhas:
        pessoa = linha["vinculo"].pessoa
        dela = pessoas.setdefault(
            pessoa.username,
            {
                "identificador": pessoa.username,
                "nome": linha["pessoa"],
                "email": linha["email"],
                "suspensa": linha["suspensa"],
                "papeis": [],
                "alteravel": pode_conceder and pessoa.username != ator.subject,
            },
        )
        dela["papeis"].append(linha["papel"])
    return sorted(pessoas.values(), key=lambda p: (p["nome"].casefold(), p["identificador"]))


def _por_papel(linhas):
    """A mesma leitura ao contrário: quem tem cada papel, e os papéis sem ninguém (FR-15800)."""
    quem = {}
    for linha in linhas:
        quem.setdefault(linha["papel"], []).append(linha)
    nomes = [papel["nome"] for papel in UNIDADE.papeis()]
    return [
        {"papel": nome, "linhas": sorted(quem.get(nome, []), key=lambda i: i["pessoa"].casefold())}
        for nome in [*nomes, *(nome for nome in quem if nome not in nomes)]
    ]


def _linha(nivel, vinculo, ator, pode_conceder):
    """Um vínculo vigente na tela, e se o ator pode revogá-lo daqui (`FR-3111`).

    O botão só aparece onde a regra da `106` aceitaria: papel que o nível concede, e vínculo que não
    é do próprio ator. O administrador da unidade lê os administradores dela, e não os revoga — é o
    nível acima. O servidor recusa os demais de qualquer modo.
    """
    catalogo = acessos.catalogo()
    revogavel = (
        pode_conceder
        and vinculo.pessoa.username != ator.subject
        and vinculo.papel in {papel["chave"] for papel in nivel.papeis()}
    )
    return {
        "vinculo": vinculo,
        "pessoa": acessos.nome_legivel(vinculo.pessoa),
        "email": vinculo.pessoa.email,
        "papel": catalogo.get(vinculo.papel, (vinculo.papel,))[0],
        "revogavel": revogavel,
        # Suspensa, o vínculo continua vigente e inerte (incremento 2, `FR-3139`). O `is_active` é o
        # efeito que a suspensão grava, e já veio com a pessoa: nenhuma consulta a mais.
        "suspensa": not vinculo.pessoa.is_active,
    }


@require_http_methods(["GET", "POST"])
def conceder(request, nivel):
    """Dizer a quem, e na unidade também onde; no institucional, conferir e confirmar.

    `FR-3108` a `FR-3119`. Na unidade, com a pessoa e o alcance escolhidos, a página é a dos papéis
    dela ali (260).
    """
    nivel = NIVEIS[nivel]
    ator = _ator_do_nivel(request, nivel, nivel.conceder, nivel.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    acao = request.POST.get("acao", "") if request.method == "POST" else ""
    if nivel.institucional and acao in ("conferir", "confirmar"):
        return _concessao(request, nivel, ator, acao)
    if not nivel.institucional:
        return _a_quem_e_onde(request, ator, acao)
    termo = request.POST.get("termo", "") if acao == "buscar" else ""
    pessoas, ha_mais = acessos.buscar_pessoas(
        ator, termo, permissao=nivel.conceder, escopo=nivel.escopo_do_ator(ator)
    )
    unidades = _unidades()
    return render(
        request,
        "interface/acessos_conceder.html",
        {
            "nivel": nivel,
            **_achadas(acao, termo, pessoas, ha_mais),
            "papeis": nivel.papeis(),
            "unidades": [u for u in unidades.values() if u.ativa],
        },
    )


def _achadas(acao, termo, pessoas, ha_mais):
    """O resultado da busca de pessoas, comum aos dois níveis."""
    return {
        "termo": termo.strip(),
        "buscou": acao == "buscar",
        "curto": acao == "buscar" and len(termo.strip()) < acessos.PISO_DA_BUSCA,
        "piso": acessos.PISO_DA_BUSCA,
        "teto": acessos.TETO_DA_BUSCA,
        "pessoas": [
            {"identificador": p.username, "nome": acessos.nome_legivel(p), "email": p.email}
            for p in pessoas
        ],
        "ha_mais": ha_mais,
    }


def _a_quem_e_onde(request, ator, acao):
    """As duas primeiras perguntas da concessão na unidade: a quem, e onde (260, FR-16400).

    O que já foi respondido está no endereço, e o que falta é o que a página pede. Respondidas as
    duas, vai aos papéis. A busca da pessoa é `POST`, para o nome não ficar no endereço (`FR-3113`).
    """
    _exigir_a_escolha_da_mesma_unidade(request, ator)
    processo = _processo_do_endereco(request, ator)
    pessoa = _pessoa_da_rota(request.GET.get("pessoa", ""))
    em = "processo" if processo else request.GET.get("em", "")
    if pessoa and (processo or em == "unidade"):
        return redirect(
            _endereco(
                "interface:acessos-pessoa-papeis",
                pessoa.username,
                processo=processo and processo.pk,
            )
        )
    termo = request.POST.get("termo", "") if acao == "buscar" else ""
    pessoas, ha_mais = acessos.buscar_pessoas(
        ator, termo, permissao=GERIR, escopo=ator.institution_scope
    )
    achadas = _achadas(acao, termo, pessoas, ha_mais)
    for achada in achadas["pessoas"]:
        achada["endereco"] = _escolha(
            ator.institution_scope,
            pessoa=achada["identificador"],
            em=em if not processo else "",
            processo=processo and processo.pk,
        )
    sugestoes = {}
    if em == "processo" and not processo:
        busca = _busca_de_processo(request)
        consulta = acessos.processos_da_unidade(ator, busca)
        sugestoes = {
            "busca": busca,
            # Só os que a página mostra saem do banco (FR-16403).
            "sugeridos": [
                {
                    "processo": sugerido,
                    "endereco": _escolha(
                        ator.institution_scope,
                        pessoa=pessoa and pessoa.username,
                        processo=sugerido.pk,
                    ),
                }
                for sugerido in consulta[:SUGERIDOS]
            ],
            "quantos": consulta.count(),
        }
    return render(
        request,
        "interface/acessos_papeis.html",
        {
            **_quem_e_onde(ator.institution_scope, pessoa, processo, em),
            **achadas,
            **sugestoes,
            "foco": _foco(request, pessoa, busca_de_processo=bool(sugestoes)),
        },
    )


def _foco(request, pessoa, *, busca_de_processo):
    """Onde fica o foco: no que falta responder, ou na resposta que a pessoa pediu para trocar.

    Sem isso, a troca do quadro deixava quem usa teclado ou leitor de tela no começo da página. O
    `HX-Trigger` é o `id` do link acionado. Na página aberta por inteiro, só as buscas o recebem.
    """
    acionado = request.headers.get("HX-Trigger")
    if acionado == "trocar-pessoa":
        return "termo"
    if acionado == "mudar-onde":
        return "onde"
    if busca_de_processo:
        return "q"
    if not pessoa:
        return "termo"
    return "onde" if request.headers.get("HX-Request") == "true" else ""


def _quem_e_onde(escopo, pessoa, processo, em):
    """O que as duas primeiras seções mostram, com as escolhas feitas ou por fazer."""
    chave = processo and processo.pk
    return {
        "nivel": UNIDADE,
        "codigo_da_unidade": escopo,
        "nome_da_unidade": _nome_da_unidade(escopo),
        "pessoa": pessoa,
        "nome": acessos.nome_legivel(pessoa) if pessoa else "",
        "processo": processo,
        "em": em,
        "onde_escolhido": bool(processo) or em == "unidade",
        "voltar": _endereco(UNIDADE.rota, processo=chave),
        # Trocar uma resposta conserva a outra, e só ela: os papéis são lidos de novo (FR-16402).
        "outra_pessoa": _escolha(escopo, processo=chave, em="" if processo else em),
        "outro_lugar": _escolha(escopo, pessoa=pessoa and pessoa.username),
        "num_processo": _escolha(escopo, pessoa=pessoa and pessoa.username, em="processo"),
        "na_unidade": _escolha(escopo, pessoa=pessoa and pessoa.username, em="unidade"),
    }


def _escolha(escopo, **respostas):
    """O endereço da página com estas respostas, dizendo em que unidade ela foi aberta."""
    return _endereco(UNIDADE.rota_conceder, **respostas, unidade=escopo)


def _concessao(request, nivel, ator, acao):
    """A confirmação da concessão (`conferir`) e a gravação (`confirmar`)."""
    pessoa = acessos.pessoa_institucional(request.POST.get("pessoa", ""))
    papel = request.POST.get("papel", "")
    if papel not in {p["chave"] for p in nivel.papeis()}:
        raise DomainError(
            acessos.PAPEL_INEXISTENTE, "Escolha um dos papéis que esta tela concede.", 422
        )
    # A unidade é a escolhida, e a concessão a confere contra as registradas e ativas.
    escopo = request.POST.get("unidade", "")
    contexto = _contexto_da_confirmacao(nivel, "conceder", pessoa, escopo, papel)
    erro, status, codigo = "", 200, ""
    try:
        if acao == "confirmar":
            acessos.conceder(
                ator,
                pessoa=pessoa,
                escopo=escopo,
                papel=papel,
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            return redirect(f"{reverse(nivel.rota)}?feito=concedido")
        acessos.conferir_concessao(ator, pessoa=pessoa, escopo=escopo, papel=papel)
    except DomainError as recusa:
        erro, status, codigo = recusa.detail, recusa.status, recusa.code
    contexto.update(
        {
            "erro": erro,
            "motivo": request.POST.get("motivo", ""),
            # Só o motivo faltou: a confirmação continua confirmável, com a frase do que falta.
            "confirmavel": not erro or codigo == acessos.MOTIVO_OBRIGATORIO,
        }
    )
    return render(request, "interface/acessos_confirmar.html", contexto, status=status)


@require_http_methods(["POST"])
def revogar(request, nivel, vinculo_id):
    """Conferir e confirmar a revogação de um vínculo do nível (`FR-3110`, `FR-3116`)."""
    nivel = NIVEIS[nivel]
    ator = _ator_do_nivel(request, nivel, nivel.conceder, nivel.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # O vínculo se procura **pelo papel do nível**, na própria consulta (`FR-487` da `033`): o de
    # outro papel é indistinguível de inexistente.
    from processo_seletivo.seguranca.models import Vinculo

    vinculo = (
        Vinculo.objects.select_related("pessoa")
        .filter(pk=vinculo_id, papel=ADMINISTRADOR_DE_ACESSOS)
        .first()
    )
    if vinculo is None:
        raise Http404
    acao = request.POST.get("acao", "")
    contexto = _contexto_da_confirmacao(
        nivel, "revogar", vinculo.pessoa, vinculo.escopo, vinculo.papel, vinculo=vinculo
    )
    erro, status, codigo = "", 200, ""
    try:
        if acao == "confirmar":
            acessos.revogar(
                ator,
                vinculo=vinculo,
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            return redirect(f"{reverse(nivel.rota)}?feito=revogado")
        acessos.conferir_revogacao(ator, vinculo=vinculo)
    except DomainError as recusa:
        erro, status, codigo = recusa.detail, recusa.status, recusa.code
    contexto.update(
        {
            "erro": erro,
            "motivo": request.POST.get("motivo", ""),
            "confirmavel": not erro or codigo == acessos.MOTIVO_OBRIGATORIO,
        }
    )
    return render(request, "interface/acessos_confirmar.html", contexto, status=status)


def _contexto_da_confirmacao(nivel, ato, pessoa, escopo, papel, *, vinculo=None):
    """Pessoa, unidade, papel, alcance e consequência — o que a confirmação mostra (`FR-3116`)."""
    catalogo = acessos.catalogo()
    nome = acessos.nome_legivel(pessoa)
    unidade = _nome_da_unidade(escopo)
    nome_do_papel = catalogo.get(papel, (papel,))[0]
    if ato == "conceder":
        consequencias = [
            f"{nome} passa a ter o papel {nome_do_papel} em {unidade} na próxima ação que fizer "
            "na gestão, mesmo com a sessão já aberta.",
            "A concessão vai à trilha com o seu nome, a data e o motivo, e não se apaga: para "
            "tirar o acesso depois, revoga-se.",
        ]
    else:
        consequencias = [
            f"{nome} perde o papel {nome_do_papel} em {unidade} na próxima ação que fizer na "
            "gestão, mesmo com a sessão aberta.",
            "Os outros papéis dela na unidade e as comissões que integra continuam valendo.",
            "A revogação fica registrada ao lado da concessão, que não se apaga. Para devolver o "
            "acesso, concede-se de novo.",
        ]
    return {
        "nivel": nivel,
        "ato": ato,
        "pessoa": {"identificador": pessoa.username, "nome": nome, "email": pessoa.email},
        "escopo": escopo,
        "unidade": unidade,
        "papel": {"chave": papel, "nome": nome_do_papel, "alcance": alcance(papel)},
        "consequencias": consequencias,
        "vinculo": vinculo,
        "acao_do_formulario": (
            reverse("interface:administracao-de-acessos-revogar", args=[vinculo.pk])
            if vinculo is not None
            else reverse(nivel.rota_conceder)
        ),
    }


# --- Os papéis de uma pessoa na unidade, numa operação (254) -------------------------------------


@require_http_methods(["GET", "POST"])
def papeis_da_pessoa(request, identificador):
    """Marcar o que a pessoa passa a ter, conferir e gravar de uma vez (FR-15801 a FR-15806).

    Na unidade inteira, ou só no Processo de `?processo=` (259).
    """
    ator = _ator_do_nivel(request, UNIDADE, GERIR, UNIDADE.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    pessoa = _pessoa_da_rota(identificador)
    if pessoa is None:
        raise Http404
    if request.method == "GET" and pessoa.username == ator.subject:
        # Ninguém altera o próprio acesso: a página dela só mostra. O envio, o comando recusa.
        return redirect("interface:acessos-pessoa", identificador)
    escopo = ator.institution_scope
    if request.method == "POST":
        _exigir_a_mesma_unidade(request, ator)
    processo = _processo_do_endereco(request, ator)
    concediveis = PAPEIS_NO_PROCESSO if processo else [p["chave"] for p in UNIDADE.papeis()]
    marcados = tinha = {v.papel for v in acessos.papeis_de(pessoa, escopo, processo)}
    if request.method == "POST":
        marcados, tinha = set(request.POST.getlist("papel")), set(request.POST.getlist("tinha"))
        if not marcados | tinha <= set(concediveis):
            raise DomainError(
                acessos.PAPEL_INEXISTENTE, "Escolha entre os papéis que esta tela concede.", 422
            )
    # `corrigir` volta ao formulário com as marcas; só os outros dois perguntam ao domínio.
    acao = request.POST.get("acao", "")
    alteracao, erro, status = None, "", 200
    pedido = {
        "pessoa": pessoa,
        "escopo": escopo,
        "processo": processo,
        "papeis": marcados,
        "tinha": tinha,
    }
    try:
        if acao in ("conferir", "confirmar"):
            alteracao = acessos.conferir_alteracao(ator, **pedido)
        if acao == "confirmar":
            acessos.alterar_papeis(
                ator,
                **pedido,
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            return redirect(
                _endereco(UNIDADE.rota, processo=processo and processo.pk, feito="alterado")
            )
    except DomainError as recusa:
        erro, status = recusa.detail, recusa.status
        if recusa.code != acessos.MOTIVO_OBRIGATORIO:
            alteracao = None
        if recusa.code == acessos.ACESSO_MUDOU:
            # Recomeça do que vale agora: manter as marcas proporia retirar um papel que quem opera
            # nunca viu.
            marcados = tinha = {v.papel for v in acessos.papeis_de(pessoa, escopo, processo)}
    na_unidade = acessos.papeis_de(pessoa, escopo) if processo else []
    contexto = {
        **_quem_e_onde(escopo, pessoa, processo, "processo" if processo else "unidade"),
        "foco": "oque" if request.headers.get("HX-Request") == "true" else "",
        "ja_pode": {v.papel for v in na_unidade},
        "pela_unidade": _papeis(v.papel for v in na_unidade),
        "marcados": sorted(marcados),
        "tinha": sorted(tinha),
        # Num Processo só, as comissões dos outros não dizem nada ao que se decide aqui.
        "comissoes": [
            membro
            for membro in comissoes_que_abrem(escopo, subject=pessoa.username)
            if processo is None or membro.processo_id == processo.pk
        ],
        # Tirar o papel da unidade não tira os que valem só num Processo, e a conferência o diz.
        "em_processos": (
            0
            if processo
            else acessos.nos_processos()
            .filter(pessoa=pessoa, escopo=escopo)
            .values("processo")
            .distinct()
            .count()
        ),
        "erro": erro,
    }
    if alteracao is None:
        contexto["grupos"] = [
            (titulo, _papeis(dele))
            for titulo, chaves in GRUPOS_DE_PAPEIS
            if (dele := [chave for chave in chaves if chave in concediveis])
        ]
        return render(request, "interface/acessos_papeis.html", contexto, status=status)
    novos, retirados = alteracao
    contexto.update(
        novos=_papeis(novos),
        retirados=_papeis(vinculo.papel for vinculo in retirados),
        continua=_papeis(sorted(marcados & tinha)),
        total=len(novos) + len(retirados),
        fecha_a_cadeia=CADEIA_DO_EDITAL <= marcados,
        motivo=request.POST.get("motivo", ""),
    )
    return render(request, "interface/acessos_papeis_conferir.html", contexto, status=status)


def _papeis(chaves):
    catalogo = acessos.catalogo()
    return [
        {"chave": chave, "nome": catalogo[chave][0], "alcance": alcance(chave)} for chave in chaves
    ]


@require_http_methods(["GET"])
def sem_acesso(request):
    """Quem entrou pelo provedor e não tem acesso vigente na unidade ativa (`FR-3101`, `FR-3102`).

    Mostra a própria pessoa, os escopos em que ainda atua — cada um com a troca — e a saída. Nada
    mais: nem papéis, nem quem concedeu.
    """
    if identidade.ator_da_sessao(request) is not None:
        return redirect(reverse("interface:lista"))
    resolucao = identidade.resolucao_institucional(request)
    if resolucao.pessoa is None:
        return redirect(reverse("interface:identificar"))
    return render(
        request,
        "interface/sem_acesso.html",
        {
            "pessoa": {
                "nome": acessos.nome_legivel(resolucao.pessoa),
                "email": resolucao.pessoa.email,
            },
            "escopos": identidade.escopos_da_pessoa(request),
        },
    )


# --- A pessoa na unidade: por que entra, e a suspensão (249) --------------------------------------


def _porque_entra(pessoa, escopo):
    """Os papéis, as comissões e as suspensões da pessoa nesta unidade (FR-15215)."""
    from processo_seletivo.seguranca.models import SuspensaoNaUnidade

    papeis = list(
        acessos.vigentes().filter(pessoa=pessoa, escopo=escopo).order_by("concedido_em", "id")
    )
    no_processo = list(
        acessos.nos_processos()
        .filter(pessoa=pessoa, escopo=escopo)
        .select_related("pessoa", "processo")
        .order_by("processo__institutional_code", "papel")
    )
    comissoes = comissoes_que_abrem(escopo, subject=pessoa.username)
    suspensoes = list(
        SuspensaoNaUnidade.objects.filter(pessoa=pessoa, escopo=escopo)
        .select_related("reversao")
        .order_by("-suspensa_em")
    )
    return papeis, no_processo, comissoes, suspensoes


def _o_que_para(membros):
    """As presidências e as avaliações pendentes de quem vai ser suspenso (FR-15211)."""
    from processo_seletivo.avaliacoes.application.selectors import trabalho_nas_etapas
    from processo_seletivo.comissoes.models import Funcao

    pendentes = {}
    for (membro_id, _, _), (faltam, _) in trabalho_nas_etapas([m.id for m in membros]).items():
        pendentes[membro_id] = pendentes.get(membro_id, 0) + faltam
    return [
        {
            "processo": membro.processo,
            "preside": membro.funcao == Funcao.PRESIDENTE,
            "pendentes": pendentes.get(membro.id, 0),
        }
        for membro in membros
    ]


@require_http_methods(["GET"])
def pessoa_na_unidade(request, identificador):
    """Por que esta pessoa tem acesso à unidade, e o que cada vínculo permite (FR-15215)."""
    ator = _ator_do_nivel(request, UNIDADE, CONSULTAR, UNIDADE.base_ler)
    if ator is None:
        return identidade.pedir_identificacao(request)
    pessoa = _pessoa_da_rota(identificador)
    escopo = ator.institution_scope
    papeis, no_processo, comissoes, suspensoes = (
        _porque_entra(pessoa, escopo) if pessoa else ([], [], [], [])
    )
    # Só quem consta na unidade: a página não serve de sonda de quem existe no GPS.
    if not (papeis or no_processo or comissoes or suspensoes):
        raise Http404
    catalogo = acessos.catalogo()
    alcances = {papel["nome"]: papel["alcance"] for papel in UNIDADE.papeis()}
    autores = acessos.nomes_dos_autores(
        [v.concedido_por for v in papeis + no_processo]
        + [m.criado_por for m in comissoes]
        + [s.suspensa_por for s in suspensoes]
        + [s.reversao.revertida_por for s in suspensoes if hasattr(s, "reversao")]
    )
    aberta = next((s for s in suspensoes if not hasattr(s, "reversao")), None)
    return render(
        request,
        "interface/acessos_da_pessoa.html",
        {
            "nivel": UNIDADE,
            "nome_da_unidade": _nome_da_unidade(escopo),
            "pessoa": pessoa,
            "nome": acessos.nome_legivel(pessoa),
            "papeis": [
                {
                    "nome": (nome := catalogo.get(v.papel, (v.papel,))[0]),
                    "alcance": alcances.get(nome, ""),
                    "desde": v.concedido_em,
                    "por": autores[v.concedido_por],
                    "motivo": v.motivo,
                }
                for v in papeis
            ],
            "por_processo": _agrupar_por_processo(no_processo, autores),
            "codigo_da_unidade": escopo,
            "comissoes": [{"membro": m, "por": autores[m.criado_por]} for m in comissoes],
            "suspensao": aberta,
            "suspensa_por": autores[aberta.suspensa_por] if aberta else "",
            "pode_agir": ator.can(GERIR) and pessoa.username != ator.subject,
        },
    )


def _agrupar_por_processo(vinculos, autores):
    """Uma linha por Processo, com os papéis da pessoa nele e o caminho para alterá-los (259)."""
    catalogo = acessos.catalogo()
    linhas = {}
    for vinculo in vinculos:
        linha = linhas.setdefault(
            vinculo.processo_id,
            {
                "processo": vinculo.processo,
                "alterar": _endereco(
                    "interface:acessos-pessoa-papeis",
                    vinculo.pessoa.username,
                    processo=vinculo.processo_id,
                ),
                "papeis": [],
            },
        )
        linha["papeis"].append(
            {
                "nome": catalogo.get(vinculo.papel, (vinculo.papel,))[0],
                "desde": vinculo.concedido_em,
                "por": autores[vinculo.concedido_por],
                "motivo": vinculo.motivo,
            }
        )
    return list(linhas.values())


@require_http_methods(["POST"])
def suspender_na_unidade(request, identificador):
    return _ato_na_unidade(request, identificador, "suspender")


@require_http_methods(["POST"])
def reverter_na_unidade(request, identificador):
    return _ato_na_unidade(request, identificador, "reativar")


def _ato_na_unidade(request, identificador, ato):
    """Conferir e confirmar a suspensão, ou a reversão, só nesta unidade (FR-15207, FR-15211)."""
    ator = _ator_do_nivel(request, UNIDADE, GERIR, UNIDADE.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    from processo_seletivo.seguranca.application import suspensao_na_unidade as suspensao

    pessoa = _pessoa_da_rota(identificador)
    escopo = ator.institution_scope
    _exigir_a_mesma_unidade(request, ator)
    papeis, no_processo, comissoes, suspensoes = (
        _porque_entra(pessoa, escopo) if pessoa else ([], [], [], [])
    )
    if not (papeis or no_processo or comissoes or suspensoes):
        raise Http404
    praticar, conferir, rota = (
        (suspensao.suspender, suspensao.conferir_suspensao, "acessos-pessoa-suspender")
        if ato == "suspender"
        else (suspensao.reverter, suspensao.conferir_reversao, "acessos-pessoa-reverter")
    )
    da_pessoa = reverse("interface:acessos-pessoa", args=[pessoa.username])
    erro, status, codigo = "", 200, ""
    try:
        if request.POST.get("acao") == "confirmar":
            praticar(
                ator,
                pessoa=pessoa,
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            return redirect(f"{da_pessoa}?feito={ato}")
        conferir(ator, pessoa=pessoa)
    except DomainError as recusa:
        erro, status, codigo = recusa.detail, recusa.status, recusa.code
    catalogo = acessos.catalogo()
    return render(
        request,
        "interface/acessos_suspensao_na_unidade.html",
        {
            "nivel": UNIDADE,
            "ato": ato,
            "nome_da_unidade": _nome_da_unidade(escopo),
            "pessoa": {"nome": acessos.nome_legivel(pessoa), "email": pessoa.email},
            "papeis": [
                catalogo.get(v.papel, (v.papel,))[0]
                + (f", só em {v.processo.institutional_code}" if v.processo_id else "")
                for v in papeis + no_processo
            ],
            "codigo_da_unidade": escopo,
            "comissoes": _o_que_para(comissoes),
            "acao_do_formulario": reverse(f"interface:{rota}", args=[pessoa.username]),
            "voltar": da_pessoa,
            "motivo": request.POST.get("motivo", ""),
            "erro": erro,
            "confirmavel": not erro or codigo == acessos.MOTIVO_OBRIGATORIO,
        },
        status=status,
    )


# --- Suspensão e reativação (incremento 2, US6 e US7) ---------------------------------------------


@require_http_methods(["GET", "POST"])
def pessoas(request):
    """Buscar quem suspender ou reativar, e as pessoas suspensas agora (`D-017`).

    Só do nível institucional: a suspensão é global, e é o administrador institucional quem
    suspende (decisão P1). A busca inclui as suspensas — é aqui, e só aqui, que elas aparecem.
    """
    ator = _ator_do_nivel(request, INSTITUCIONAL, ADMINISTRAR, INSTITUCIONAL.base_ler)
    if ator is None:
        return identidade.pedir_identificacao(request)
    from processo_seletivo.seguranca.application import suspensao
    from processo_seletivo.seguranca.models import SuspensaoDePessoa

    buscou = request.method == "POST" and request.POST.get("acao") == "buscar"
    termo = request.POST.get("termo", "") if buscou else ""
    achadas, ha_mais = acessos.buscar_pessoas(
        ator, termo, permissao=ADMINISTRAR, escopo=ESCOPO_INSTITUCIONAL, com_inativas=True
    )
    suspensas = suspensao.suspensas(p.pk for p in achadas)
    abertas = (
        SuspensaoDePessoa.objects.filter(reativacao__isnull=True)
        .select_related("pessoa")
        .order_by("-suspensa_em")
    )
    return render(
        request,
        "interface/acessos_pessoas.html",
        {
            "nivel": INSTITUCIONAL,
            "termo": termo.strip(),
            "buscou": buscou,
            "curto": buscou and len(termo.strip()) < acessos.PISO_DA_BUSCA,
            "piso": acessos.PISO_DA_BUSCA,
            "teto": acessos.TETO_DA_BUSCA,
            "ha_mais": ha_mais,
            "pessoas": [
                {
                    "identificador": p.username,
                    "nome": acessos.nome_legivel(p),
                    "email": p.email,
                    "suspensa": p.pk in suspensas,
                }
                for p in achadas
            ],
            "suspensas": [
                {
                    "identificador": s.pessoa.username,
                    "nome": acessos.nome_legivel(s.pessoa),
                    "email": s.pessoa.email,
                    "desde": s.suspensa_em,
                }
                for s in abertas
            ],
            "feito": request.GET.get("feito", ""),
        },
    )


def _pessoa_da_rota(identificador):
    from django.contrib.auth import get_user_model

    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    return (
        get_user_model()
        .objects.filter(username=identificador, username__startswith=PREFIXO_DO_IDENTIFICADOR)
        .first()
    )


@require_http_methods(["POST"])
def suspender(request, identificador):
    """Conferir e confirmar a suspensão global de uma pessoa (`FR-3136`, `FR-3138`, `FR-3142`)."""
    return _ato_sobre_a_pessoa(request, identificador, "suspender")


@require_http_methods(["POST"])
def reativar(request, identificador):
    """Conferir e confirmar a reativação, com o que volta a valer (`FR-3143`, `FR-3145`)."""
    return _ato_sobre_a_pessoa(request, identificador, "reativar")


def _ato_sobre_a_pessoa(request, identificador, ato):
    ator = _ator_do_nivel(request, INSTITUCIONAL, ADMINISTRAR, INSTITUCIONAL.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    from processo_seletivo.seguranca.application import suspensao

    # A pessoa institucional daquele identificador, ativa ou não; outro texto qualquer é nada.
    pessoa = _pessoa_da_rota(identificador)
    if pessoa is None:
        raise Http404
    acao = request.POST.get("acao", "")
    unidades = _unidades()
    contexto = {
        "nivel": INSTITUCIONAL,
        "ato": ato,
        "pessoa": {
            "identificador": pessoa.username,
            "nome": acessos.nome_legivel(pessoa),
            "email": pessoa.email,
        },
        "acessos": [
            {"unidade": _nome_da_unidade(escopo, unidades), "papeis": papeis}
            for escopo, papeis in suspensao.acessos_que_voltam(pessoa).items()
        ],
        "acao_do_formulario": reverse(
            "interface:administracao-de-acessos-suspender"
            if ato == "suspender"
            else "interface:administracao-de-acessos-reativar",
            args=[pessoa.username],
        ),
        "motivo": request.POST.get("motivo", ""),
    }
    praticar, conferir = (
        (suspensao.suspender, suspensao.conferir_suspensao)
        if ato == "suspender"
        else (suspensao.reativar, suspensao.conferir_reativacao)
    )
    erro, status, codigo = "", 200, ""
    try:
        if acao == "confirmar":
            praticar(
                ator,
                pessoa=pessoa,
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            feito = "suspensa" if ato == "suspender" else "reativada"
            return redirect(
                f"{reverse('interface:administracao-de-acessos-pessoas')}?feito={feito}"
            )
        conferir(ator, pessoa=pessoa)
    except DomainError as recusa:
        erro, status, codigo = recusa.detail, recusa.status, recusa.code
    contexto.update({"erro": erro, "confirmavel": not erro or codigo == acessos.MOTIVO_OBRIGATORIO})
    return render(request, "interface/acessos_suspensao.html", contexto, status=status)


# ---------------------------------------------------------------------------
# Os Editais da formalização (117, US2)
# ---------------------------------------------------------------------------


def _editais_designaveis(ator):
    """Os Editais publicados da unidade: só eles têm Perfis e documentos a alcançar (FR-3710).

    Encerrado continua designável: o encerramento não fecha a página nem a exportação.
    """
    from processo_seletivo.formalizacao.application.designar import ESTADOS_DESIGNAVEIS
    from processo_seletivo.processos.models import Edital

    return list(
        Edital.objects.filter(
            institution_scope=ator.institution_scope, status__in=list(ESTADOS_DESIGNAVEIS)
        ).order_by("-year", "number")
    )


@require_http_methods(["GET", "POST"])
def formalizacao(request):
    """Quem do setor alcança os documentos de cada Edital, e a designação nova (FR-3662, FR-3663).

    A mesma capacidade que concede o papel, `acesso:gerir`, e a mesma regra de nunca a si mesmo. O
    Edital escolhido vem pela URL só para desenhar os Perfis dele; a gravação confere tudo de novo.
    """
    from processo_seletivo.formalizacao.application import designar
    from processo_seletivo.formalizacao.application.definir import perfis_do_edital
    from processo_seletivo.formalizacao.domain import nomes
    from processo_seletivo.formalizacao.domain.autorizacao import designacoes_vigentes

    ator = _ator_do_nivel(request, UNIDADE, GERIR, UNIDADE.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    editais = _editais_designaveis(ator)
    por_id = {str(e.id): e for e in editais}
    escolhido = por_id.get(request.POST.get("edital") or request.GET.get("edital") or "")
    erro, status = "", 200
    if request.method == "POST":
        try:
            if escolhido is None:
                raise DomainError("not_found", "Recurso não encontrado.", 404)
            designar.designar(
                ator,
                edital_id=escolhido.id,
                # Só entre as pessoas que esta tela ofereceu para o Edital escolhido (134,
                # FR-6731): a pessoa de treino entra no Edital de treino, e só nele.
                pessoa=designar.pessoa_da_lista(
                    ator, request.POST.get("pessoa", ""), alvo=escolhido
                ),
                perfis=request.POST.getlist("perfil"),
                motivo=request.POST.get("motivo", ""),
                now=timezone.now(),
                correlation_id=getattr(request, "correlation_id", ""),
            )
            return redirect(f"{reverse('interface:acessos-formalizacao')}?feito=designado")
        except DomainError as recusa:
            if recusa.status == 404:
                raise
            erro, status = recusa.detail, recusa.status
    vigentes = list(
        designacoes_vigentes()
        .filter(edital__institution_scope=ator.institution_scope)
        .select_related("edital")
        .order_by("edital__year", "edital__number", "designado_em")
    )
    autores = acessos.nomes_dos_autores(
        {d.pessoa for d in vigentes} | {d.designado_por for d in vigentes}
    )
    pessoas, todas_designadas = designar.oferta_para_designar(ator, alvo=escolhido)
    perfis_por_edital = {}
    for designacao in vigentes:
        if designacao.edital_id not in perfis_por_edital:
            perfis_por_edital[designacao.edital_id] = {
                p.id: p.nome for p in perfis_do_edital(designacao.edital)
            }
    return render(
        request,
        "interface/acessos_formalizacao.html",
        {
            "nivel": UNIDADE,
            "nome_da_unidade": _nome_da_unidade(ator.institution_scope),
            "papel": nomes.NOME_DO_PAPEL,
            "editais": editais,
            "escolhido": escolhido,
            "perfis": perfis_do_edital(escolhido) if escolhido else [],
            "pessoas": [
                {
                    "identificador": v.pessoa.username,
                    "nome": acessos.nome_legivel(v.pessoa),
                    "email": v.pessoa.email,
                }
                for v in pessoas
            ],
            "todas_designadas": todas_designadas,
            "vigentes": [
                {
                    "designacao": d,
                    "pessoa": autores.get(d.pessoa, d.pessoa),
                    "por": autores.get(d.designado_por, d.designado_por),
                    "perfis": [
                        perfis_por_edital[d.edital_id].get(str(p), "Perfil") for p in d.perfis
                    ],
                    "revogavel": d.pessoa != ator.subject,
                }
                for d in vigentes
            ],
            "erro": erro or request.session.pop("erro_da_designacao", ""),
            "selecionados": set(request.POST.getlist("perfil")),
            "pessoa_escolhida": request.POST.get("pessoa", ""),
            "motivo": request.POST.get("motivo", ""),
            "feito": request.GET.get("feito", ""),
        },
        status=status,
    )


@require_http_methods(["POST"])
def revogar_designacao(request, designacao_id):
    """A revogação de uma designação, com motivo (FR-3662). A de outra unidade é inexistente."""
    from processo_seletivo.formalizacao.application import designar

    ator = _ator_do_nivel(request, UNIDADE, GERIR, UNIDADE.base_conceder)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        designar.revogar(
            ator,
            designacao_id=designacao_id,
            motivo=request.POST.get("motivo", ""),
            now=timezone.now(),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        request.session["erro_da_designacao"] = recusa.detail
        return redirect(reverse("interface:acessos-formalizacao"))
    return redirect(f"{reverse('interface:acessos-formalizacao')}?feito=revogado")

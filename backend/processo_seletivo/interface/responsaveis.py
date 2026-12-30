"""Quem tem a base para cada ato de um Edital: o resolvedor de responsáveis (161, FR-6907).

**Só nomeia** (D-009 da `161`). Nada aqui concede, verifica ou grava: lê as bases que as telas dos
atos já aceitam e diz quem as tem. Uma pessoa nomeada aqui não ganha acesso a nada, e quem pratica o
ato continua passando pela porta da tela.

**Peça comum, e não do Centro** (R-001). O Centro de Controle a lê para o bloco "Quem faz o quê"; a
MA-2 ("o que eu conduzo e está com outra pessoa", entre Editais) vai lê-la depois. Por isso ela não
importa `centro.py` nem `views.py`, e a chave da pergunta é o **papel que a derivação dá à
providência** (`andamento.CONDUZ`, `AVALIA`…), e não a natureza do ato: uma natureza nova que a
`127` emitir com um papel conhecido já sai com nomes.

**Os predicados são os das telas** (FR-6916, R-003), lidos de onde elas os leem, numa leitura por
base e não por pessoa: chamar o predicado de cada tela por pessoa custaria uma consulta por nome
(FR-6923). O papel na unidade é achado **pela permissão** que a tela exige, no catálogo, e não por
uma lista de nomes de papel. A pessoa suspensa não tem ator (FR-3139 da `107`): nos papéis da
unidade e na presidência ela não conta; nas alocações, a leitura é a da derivação (ver `ler`).

**A demonstração não tem vínculo** (FR-6907). O seletor declara o papel na sessão; quem lê pessoas
por vínculo não acha ninguém, e é isso que a tela diz — "nenhum vínculo registrado", e não "ninguém
pode".
"""

from dataclasses import dataclass, field

from processo_seletivo.interface import andamento as a

#: As bases em texto, na forma substantiva (FR-6908, R-007): o GPS não sabe o gênero de quem nomeia.
PRESIDENCIA = "presidência"
ALOCACAO_A_ETAPA = "alocação à Etapa"
ALOCACAO_A_CONFERENCIA = "alocação à conferência"
DESIGNACAO = "designação para a formalização"

#: Os papéis da unidade que a derivação nomeia, pela permissão que a tela do ato exige (R-003), e o
#: nome com que a falta é dita ("nenhum vínculo de Julgador de recursos registrado na unidade").
_PERMISSAO_DO_PAPEL = {
    a.PUBLICA: ("resultado:publicar", "Publicador"),
    a.JULGA: ("recurso:julgar", "Julgador de recursos"),
    a.ACESSOS: ("acesso:gerir", "administração de acessos"),
    # A Retificação a propor que a derivação cobra (155): a porta é `acoes.pode_retificar` (R-2 da
    # revisão de 21/12 da `161`).
    a.RETIFICA: ("retificacao:elaborar", "Elaborador"),
}


@dataclass(frozen=True)
class Pessoa:
    subject: str
    nome: str
    #: Tem a função e ainda não entra na unidade (248, FR-15110). Só marca o nome: quem conduz
    #: continua sendo a pergunta de `funcoes.quem_conduz`.
    sem_acesso: bool = False


@dataclass(frozen=True)
class Quem:
    """Uma pessoa e as bases dela para um ato, juntas ("presidência; alocação à conferência")."""

    pessoa: Pessoa
    bases: tuple

    @property
    def subject(self):
        return self.pessoa.subject

    @property
    def nome(self):
        return self.pessoa.nome

    @property
    def sem_acesso(self):
        return self.pessoa.sem_acesso

    @property
    def texto_das_bases(self):
        return "; ".join(self.bases)


@dataclass
class Bases:
    """As bases de um Edital, lidas uma vez. `quem_pratica` responde sem consulta."""

    presidentes: list = field(default_factory=list)
    #: Há presidência pelo vínculo, e toda ela está com o acesso suspenso (227, FR-12900).
    presidencia_suspensa: bool = False
    #: `{etapa_id: [(Pessoa, membro_id)]}`
    alocados: dict = field(default_factory=dict)
    #: `[(Pessoa, perfil_id | None)]` — `None` é todos os Perfis.
    conferencia: list = field(default_factory=list)
    #: `[(Pessoa, (perfil_id, …))]` — vazio é todos os Perfis.
    designacoes: list = field(default_factory=list)
    #: `{papel da derivação: [Pessoa]}`, pelos vínculos vigentes na unidade do Edital.
    por_papel: dict = field(default_factory=dict)

    @property
    def tem_presidencia(self):
        return bool(self.presidentes)

    @property
    def falta_da_presidencia(self):
        """Por que ninguém conduz, em palavras; vazio quando alguém conduz."""
        if self.presidentes:
            return ""
        if self.presidencia_suspensa:
            return "a presidência da comissão está com o acesso suspenso"
        return "comissão sem presidência"

    def quem_pratica(self, responsavel, *, etapa_id=None, perfil_id=None):
        """`[Quem]` com a base para o papel; vazio sem ninguém; `None` se o papel não nomeia base.

        `etapa_id` restringe a avaliação à Etapa; `perfil_id`, a conferência ao Perfil.
        """
        partes = []
        if responsavel == a.CONDUZ:
            partes = [(p, PRESIDENCIA) for p in self.presidentes]
        elif responsavel == a.AVALIA:
            partes = [(p, ALOCACAO_A_ETAPA) for p, _ in self.alocados.get(str(etapa_id or ""), ())]
        elif responsavel == a.CONFERE:
            partes = [(p, PRESIDENCIA) for p in self.presidentes] + [
                (p, ALOCACAO_A_CONFERENCIA)
                for p, perfil in self.conferencia
                if perfil is None or not perfil_id or str(perfil) == str(perfil_id)
            ]
        elif responsavel == a.ACESSOS:
            # Designar: a presidência e quem administra os acessos (FR-6708 da `117`).
            partes = [(p, PRESIDENCIA) for p in self.presidentes] + [
                (p, papel_na_unidade(a.ACESSOS)) for p in self.por_papel.get(a.ACESSOS, ())
            ]
        elif responsavel == a.SETOR:
            partes = [(p, DESIGNACAO) for p, _ in self.designacoes]
        elif responsavel in _PERMISSAO_DO_PAPEL:
            partes = [
                (p, papel_na_unidade(responsavel)) for p in self.por_papel.get(responsavel, ())
            ]
        else:
            return None
        return juntar(partes)


def papel_na_unidade(responsavel):
    return f"papel {_PERMISSAO_DO_PAPEL[responsavel][1]} na unidade"


def nome_do_papel(responsavel):
    """O nome do papel da unidade, para dizer a falta do vínculo; vazio fora da unidade."""
    return _PERMISSAO_DO_PAPEL.get(responsavel, ("", ""))[1]


def juntar(partes):
    """`[(Pessoa, base)]` → `[Quem]`, uma pessoa por nome, as bases juntas, na ordem da primeira."""
    ordem, bases = [], {}
    for pessoa, base in partes:
        if pessoa.subject not in bases:
            ordem.append(pessoa)
            bases[pessoa.subject] = []
        if base not in bases[pessoa.subject]:
            bases[pessoa.subject].append(base)
    return [Quem(pessoa, tuple(bases[pessoa.subject])) for pessoa in ordem]


def _papeis_que_concedem(permissao):
    from processo_seletivo.seguranca.application.acessos import catalogo

    return [papel for papel, (_, permissoes) in catalogo().items() if permissao in permissoes]


def _comissao(processo_id, escopo):
    """Os membros ativos da comissão e as pessoas institucionais deles, pelo `username`."""
    from django.contrib.auth import get_user_model
    from django.db.models import Exists, OuterRef

    from processo_seletivo.comissoes.domain.funcoes import com_o_acesso
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.seguranca.application.acessos import vigentes
    from processo_seletivo.seguranca.autenticacao import PREFIXO_DO_IDENTIFICADOR

    membros = list(
        com_o_acesso(MembroComissao.objects.filter(processo_id=processo_id, ativo=True)).only(
            "id", "identity_subject", "display_label", "funcao"
        )
    )
    # O nome das pessoas institucionais da comissão, numa consulta: o `subject` da demonstração não
    # tem pessoa, e volta como veio. A designação não precisa dela: o vínculo já traz a pessoa.
    citados = {m.identity_subject for m in membros}
    institucionais = [s for s in citados if s.startswith(PREFIXO_DO_IDENTIFICADOR)]
    pessoas = (
        {
            u.username: u
            for u in get_user_model()
            .objects.filter(username__in=institucionais)
            .annotate(entra=Exists(vigentes().filter(pessoa=OuterRef("pk"), escopo=escopo)))
            .only("username", "first_name", "email")
        }
        if institucionais
        else {}
    )
    return membros, pessoas


def ler(edital, *, memoria=None):
    """As bases do Edital, em seis consultas fixas, no máximo (FR-6923, R-006).

    Membros da comissão; alocações à Etapa; alocações à conferência; designações vigentes; vínculos
    da unidade nos papéis que interessam; as pessoas institucionais da comissão (o nome).
    A contagem da Mesa não mora aqui: é da Etapa, e quem a quer a pede
    (`pendentes_por_membro_nas_etapas`).

    **`memoria`**, para quem lê vários Editais na mesma requisição (a MA-2, `200`, R-003): um
    dicionário que guarda o que não depende do Edital — a comissão e as pessoas dela, pelo
    Processo; os vínculos, pela unidade. Com ela, cada Edital a mais do mesmo Processo custa as três
    leituras que são dele. A regra não muda: é a mesma consulta, feita uma vez.
    """
    from processo_seletivo.comissoes.models import AlocacaoAConferencia, AlocacaoEtapa, Funcao
    from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
    from processo_seletivo.formalizacao.domain.autorizacao import designacoes_vigentes
    from processo_seletivo.seguranca.application.acessos import nome_legivel, vigentes

    memoria = {} if memoria is None else memoria
    da_comissao = ("comissao", edital.processo_id)
    if da_comissao not in memoria:
        memoria[da_comissao] = _comissao(edital.processo_id, edital.processo.institution_scope)
    membros, pessoas = memoria[da_comissao]
    alocacoes = list(
        AlocacaoEtapa.objects.filter(edital=edital, ativo=True, membro__ativo=True).values_list(
            "etapa_id", "membro_id"
        )
    )
    # Ordem completa: a limpeza dos casos transacionais apaga por `DELETE`, e a ordem física deixa
    # de ser a de inserção (CLAUDE.md, "A limpeza depois de cada caso transacional").
    conferencias = list(
        AlocacaoAConferencia.objects.filter(edital=edital, ativo=True, membro__ativo=True)
        .order_by("criado_em", "id")
        .values_list("membro_id", "perfil_id")
    )
    designacoes = list(
        designacoes_vigentes(edital=edital)
        .order_by("designado_em", "id")
        .values_list("pessoa", "perfis")
    )
    # Os papéis da unidade, pela permissão de cada um; a Formalização entra para conferir que quem
    # foi designado ainda tem o papel (FR-3667 da `117`: revogar o papel corta as designações).
    papeis = {
        responsavel: set(_papeis_que_concedem(permissao))
        for responsavel, (permissao, _) in _PERMISSAO_DO_PAPEL.items()
    }
    formalizacao = set(_papeis_que_concedem(nomes_da_formalizacao.CAPACIDADE))
    todos = set().union(formalizacao, *papeis.values())
    da_unidade = ("unidade", edital.processo.institution_scope)
    if da_unidade not in memoria:
        memoria[da_unidade] = list(
            vigentes()
            .filter(
                escopo=edital.processo.institution_scope, papel__in=todos, pessoa__is_active=True
            )
            .select_related("pessoa")
            .only("papel", "pessoa__username", "pessoa__first_name", "pessoa__email")
            .order_by("pessoa__first_name", "pessoa__username")
        )
    vinculos = memoria[da_unidade]

    def pessoa_de(subject, rotulo=""):
        conta = pessoas.get(subject)
        sem_acesso = conta is not None and not conta.entra
        if rotulo:
            return Pessoa(subject, rotulo, sem_acesso)
        if conta is not None:
            return Pessoa(subject, nome_legivel(conta), sem_acesso)
        return Pessoa(subject, subject)

    # **A comissão como a derivação a lê** (code review do #660). A presidência suspensa não conduz,
    # nem aqui nem em `Alcance` (227, FR-12900): as duas leem `funcoes.com_o_acesso`, e por isso "O
    # que fazer agora" e este bloco não discordam. As alocações continuam pelo vínculo, nas duas.
    por_membro = {m.id: pessoa_de(m.identity_subject, m.display_label) for m in membros}
    presidencias = [m for m in membros if m.funcao == Funcao.PRESIDENTE]
    presidentes = [por_membro[m.id] for m in presidencias if not m.acesso_suspenso]
    alocados = {}
    for etapa_id, membro_id in alocacoes:
        if membro_id in por_membro:
            alocados.setdefault(str(etapa_id), []).append((por_membro[membro_id], membro_id))
    for lista in alocados.values():
        lista.sort(key=lambda par: (par[0].nome.lower(), par[0].subject))

    por_papel = {responsavel: [] for responsavel in papeis}
    com_formalizacao = {}
    for vinculo in vinculos:
        pessoa = Pessoa(vinculo.pessoa.username, nome_legivel(vinculo.pessoa))
        if vinculo.papel in formalizacao:
            com_formalizacao[pessoa.subject] = pessoa
        for responsavel, nomes in papeis.items():
            if vinculo.papel in nomes and pessoa not in por_papel[responsavel]:
                por_papel[responsavel].append(pessoa)

    return Bases(
        presidentes=presidentes,
        presidencia_suspensa=bool(presidencias) and not presidentes,
        alocados=alocados,
        conferencia=[
            (por_membro[membro_id], perfil)
            for membro_id, perfil in conferencias
            if membro_id in por_membro
        ],
        designacoes=[
            (com_formalizacao[pessoa], tuple(str(p) for p in perfis or ()))
            for pessoa, perfis in designacoes
            if pessoa in com_formalizacao
        ],
        por_papel=por_papel,
    )

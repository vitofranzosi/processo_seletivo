"""O bloco "Quem faz o quê neste Edital", no Centro de Controle (161).

**Lê junto, e não grava nada** (FR-6921, FR-6922). As linhas de trabalho são as providências que o
Centro já compôs, fase a fase (`Macrofase.providencias`): o bloco não roda a derivação de novo nem
escreve frase própria para um ato (FR-6905, D-002), e é por isso que as duas listas coincidem por
construção (SC-2290). Os nomes saem do resolvedor (`responsaveis.py`), que lê as bases que as telas
dos atos aceitam.

**Duas camadas**, como o Centro: `compor` é pura, e se prova sem banco; `ler` faz as leituras — o
resolvedor e a conta da Mesa — e só roda para quem vê a matriz (FR-6901, FR-6924).

**"Sem ninguém", uma vez por ausência** (R-009 da `161`). A comissão sem presidência conta no alto,
e não de novo em cada ato de condução; a Etapa sem alocação conta na Etapa, e não na linha de
avaliar; a conferência sem alocado não conta, porque a presidência confere (D-008).
"""

from dataclasses import dataclass, field

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import centro as ce
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import equipe
from processo_seletivo.interface import responsaveis as r

#: A nota única do Gestor (FR-6911, D-004; R-4 da revisão de 21/12, depois da Q-MA-1 da `196`).
NOTA_DO_GESTOR = (
    "Os Gestores da unidade também podem intervir nos atos de condução, por permissão de gestão; "
    "o bloco não os lista pelo nome."
)
NOTA_SEM_PRESIDENCIA = "Enquanto ninguém preside, os Gestores da unidade respondem pela condução."
#: A presidência existe, e não pode agir (227, FR-12900): a nota diz que a condução volta sozinha.
NOTA_DA_SUSPENSAO = "Enquanto durar a suspensão, os Gestores da unidade respondem pela condução."
PROCESSO_ENCERRADO = (
    "O Processo está encerrado: a comissão não pratica mais nenhum ato neste Edital. "
    "A formalização continua."
)

#: A nota de cobertura (FR-6920): a frase à vista e o que fica fora, com onde está.
COBERTURA = (
    "Este bloco lê os atos do GPS e as bases que o GPS guarda — presidência, alocações, "
    "designações e papéis da unidade. Ele não registra responsabilidade, e nomear alguém aqui não "
    "lhe dá acesso a nada."
)
FORA = (
    ("A Retificação em curso", "na Lista de Processos e em “O que fazer agora”"),
    # Desde a `198`, o aviso e o encerramento moram em "Precisa fazer outra coisa?" (FR-10023), e a
    # nota precisa apontar para onde eles estão, e não para onde estavam.
    (
        "Os avisos por e-mail aos candidatos",
        "em «Precisa fazer outra coisa?», neste Centro, quando há o que avisar; o histórico, em "
        "Documentos, consultas e histórico",
    ),
    (
        "O Requerimento de Matrícula",
        "em Documentos, consultas e histórico, neste Centro, para quem exporta",
    ),
    ("O encerramento do Edital", "em «Precisa fazer outra coisa?», neste Centro"),
    (
        "O trabalho feito fora do GPS — a sessão pública do sorteio, o contato com o convocado, a "
        "conferência em papel",
        "o GPS não o vê, e não o mostra como feito nem como em aberto",
    ),
)

_DA_COMISSAO = frozenset({a.CONDUZ, a.AVALIA, a.CONFERE})


@dataclass(frozen=True)
class Linha:
    """Uma providência do Centro, e quem tem a base para ela."""

    item: ce.ItemDeProvidencia
    #: `[Quem]`; vazio é "sem ninguém"; `None` quando a linha não diz quem pode (espera,
    #: impedimento, papel sem base, ou ato da comissão com o Processo encerrado e ninguém na base).
    quem: list | None = None
    #: A base que falta, em palavras (FR-6909).
    falta: str = ""
    #: A falta entra na contagem do título (R-009).
    conta: bool = False
    nota: str = ""
    url_da_base: str = ""

    @property
    def sem_ninguem(self):
        return self.quem == [] and bool(self.falta)

    @property
    def origem_da_data(self):
        return a.FRASES_DA_ORIGEM.get(self.item.p.origem, "")


@dataclass(frozen=True)
class Alocado:
    quem: r.Quem
    #: As pendentes na Mesa da Etapa; `None` quando a Etapa não tem a conta (R-004).
    pendentes: int | None = None


@dataclass(frozen=True)
class EtapaNaFrente:
    nome: str
    alocados: list
    sem_ninguem: bool = False
    url_da_base: str = ""


@dataclass(frozen=True)
class ComPerfis:
    quem: r.Quem
    perfis: str


@dataclass
class Frente:
    fase: ce.Macrofase
    linhas: list = field(default_factory=list)
    etapas: list = field(default_factory=list)
    #: `[ComPerfis]`, ou `None` quando a frente não fala da conferência (R-008).
    conferencia: list | None = None
    #: A tela que aloca à conferência, para quem pode alocar, quando ninguém está alocado (FR-6909).
    url_da_conferencia: str = ""
    #: `[ComPerfis]`, ou `None` quando a frente não fala da designação (R-008).
    designacoes: list | None = None
    designacao_conta: bool = False
    url_da_designacao: str = ""

    @property
    def tem_algo(self):
        return bool(
            self.linhas
            or self.etapas
            or self.conferencia is not None
            or self.designacoes is not None
        )

    @property
    def sem_ninguem(self):
        return (
            sum(1 for linha in self.linhas if linha.conta)
            + sum(1 for etapa in self.etapas if etapa.sem_ninguem)
            + (1 if self.designacao_conta else 0)
        )


@dataclass
class Bloco:
    presidencia: list
    processo_ativo: bool
    frentes: list
    #: Os nomes das fases sem trabalho e sem base, para a linha única (FR-6904).
    sem_frente: list
    #: Por que ninguém conduz (227, FR-12900), como as `Bases` o disseram.
    falta_da_presidencia: str = ""
    presidencia_suspensa: bool = False

    @property
    def sem_presidencia(self):
        return not self.presidencia

    @property
    def frentes_com_trabalho(self):
        return sum(1 for frente in self.frentes if frente.linhas)

    @property
    def sem_ninguem(self):
        presidencia = 1 if self.sem_presidencia and self.processo_ativo else 0
        return presidencia + sum(frente.sem_ninguem for frente in self.frentes)

    @property
    def nota_do_gestor(self):
        return NOTA_DO_GESTOR

    @property
    def nota_sem_presidencia(self):
        return nota_da_falta(self)

    @property
    def processo_encerrado(self):
        return "" if self.processo_ativo else PROCESSO_ENCERRADO

    @property
    def cobertura(self):
        return COBERTURA

    @property
    def fora(self):
        return FORA


# ---------------------------------------------------------------------------------------------
# A composição, pura
# ---------------------------------------------------------------------------------------------


def etapa_da(providencia):
    """A Etapa de uma providência, pela chave que a derivação lhe dá. A MA-2 (`200`) também a lê."""
    chave = providencia.chave or ()
    return str(chave[1]) if len(chave) > 1 and chave[0] == "etapa" else None


def nota_da_falta(leitura):
    """Quem responde enquanto ninguém conduz; serve às `Bases` e ao `Bloco`."""
    return NOTA_DA_SUSPENSAO if leitura.presidencia_suspensa else NOTA_SEM_PRESIDENCIA


def frase_da_falta(responsavel, bases):
    """A ausência dita com o que foi lido (FR-6909). A MA-2 (`200`, FR-10310) diz a mesma frase."""
    if responsavel == a.AVALIA:
        return "nenhum membro alocado a esta Etapa"
    if responsavel == a.SETOR:
        return "ninguém designado para receber"
    if responsavel == a.CONDUZ:
        return bases.falta_da_presidencia
    if responsavel == a.CONFERE:
        return f"{bases.falta_da_presidencia}, e ninguém alocado à conferência"
    papel = r.nome_do_papel(responsavel)
    vinculo = f"nenhum vínculo de {papel} registrado na unidade" if papel else ""
    if responsavel == a.ACESSOS and not bases.tem_presidencia:
        return f"{bases.falta_da_presidencia}, e {vinculo}"
    return vinculo


#: Quantos nomes cabem numa frase; do terceiro em diante, "e mais N" (290, FR-19606).
NOMES_NA_FRASE = 2


def em_palavras(quem):
    """ "Paula e João", ou "Paula, João e mais 3"."""
    nomes = [q.nome for q in quem]
    if len(nomes) <= NOMES_NA_FRASE:
        return " e ".join(nomes)
    return f"{', '.join(nomes[:NOMES_NA_FRASE])} e mais {len(nomes) - NOMES_NA_FRASE}"


def leitor(edital, andamento):
    """`com_quem(responsavel, …) -> (nomes, falta)`, para a frase de uma tela de ato (290).

    As telas diziam "está com quem publica resultados", que não diz quem, e calavam que ninguém
    tinha o papel. Aqui saem o nome e a falta do bloco "Quem faz o quê", **só para quem o vê no
    Centro** (`ve_a_matriz`): para os demais devolve `("", "")`, e a tela diz o papel. As bases se
    leem uma vez, e só quando há o que nomear.
    """
    lidas = []

    def com_quem(responsavel, *, etapa_id=None, perfil_id=None):
        if not andamento.ve_a_matriz:
            return "", ""
        if not lidas:
            lidas.append(r.ler(edital))
        quem = lidas[0].quem_pratica(responsavel, etapa_id=etapa_id, perfil_id=perfil_id)
        if quem is None:
            return "", ""
        if quem:
            return em_palavras(quem), ""
        falta = frase_da_falta(responsavel, lidas[0])
        # Sem presidência, a condução não fica parada: o Centro já diz quem responde (227).
        if responsavel in (a.CONDUZ, a.CONFERE):
            falta += "; por enquanto, os Gestores da unidade respondem pela condução"
        return "", falta

    return com_quem


def _so_quem_deve(quem, etapa_id, bases, pendentes):
    """Os alocados que têm avaliação pendente na Etapa (248, FR-15102).

    Todo alocado tem a base, e nem todo alocado tem o que avaliar: a linha dizia "quem pode" e
    nomeava quem não tinha inscrição nenhuma. Sem a conta — a Etapa sem panorama —, ficam todos.
    """
    devem = {
        pessoa.subject
        for pessoa, membro_id in bases.alocados.get(etapa_id or "", ())
        if pendentes.get((etapa_id, membro_id))
    }
    return [q for q in quem if q.subject in devem] or quem


def _linha(item, bases, *, ativo, urls, pendentes):
    p = item.p
    if p.situacao not in a.A_PRATICAR:
        return Linha(item)
    quem = bases.quem_pratica(p.responsavel, etapa_id=etapa_da(p), perfil_id=p.perfil_id)
    if quem is None:
        return Linha(item)
    da_comissao = p.responsavel in _DA_COMISSAO
    if p.responsavel == a.AVALIA:
        quem = _so_quem_deve(quem, etapa_da(p), bases, pendentes)
    if quem:
        return Linha(item, quem)
    if da_comissao and not ativo:
        # Processo encerrado: o bloco o diz uma vez, no alto, e não "sem ninguém" (caso-limite).
        return Linha(item)
    return Linha(
        item,
        [],
        falta=frase_da_falta(p.responsavel, bases),
        # A condução conta na presidência; a avaliação, na Etapa (R-009).
        conta=p.responsavel not in (a.CONDUZ, a.AVALIA, a.CONFERE),
        nota=nota_da_falta(bases) if p.responsavel in (a.CONDUZ, a.CONFERE) else "",
        url_da_base=(
            urls.get("alocacoes", "")
            if p.responsavel in (a.AVALIA, a.CONFERE)
            else urls.get("designacao", "")
            if p.responsavel == a.SETOR
            else ""
        ),
    )


def _perfis(perfis, nomes):
    if not perfis:
        return "todos os Perfis"
    return a._lista_de_nomes(
        [nomes.get(str(perfil), "Perfil fora deste Edital") for perfil in perfis]
    )


def _etapas_na_fase(chave, etapas, governadas, bases, pendentes, *, ativo, urls):
    saida = []
    for etapa in etapas:
        fase = c.VAGAS if etapa.id in governadas else c.AVALIACAO
        if fase != chave:
            continue
        alocados = [
            Alocado(
                r.Quem(pessoa, (r.ALOCACAO_A_ETAPA,)),
                None if etapa.participantes is None else pendentes.get((etapa.id, membro_id), 0),
            )
            for pessoa, membro_id in bases.alocados.get(etapa.id, ())
        ]
        vazia = not alocados and ativo
        saida.append(
            EtapaNaFrente(
                etapa.nome,
                alocados,
                sem_ninguem=vazia,
                url_da_base=urls.get("alocacoes", "") if vazia else "",
            )
        )
    return saida


def compor(centro, bases, *, etapas, perfis, pendentes=None, ativo=True, urls=None):
    """O bloco, a partir do Centro já composto e das bases. Puro.

    `etapas` são as `EtapaDoEdital` do andamento; `perfis`, os `PerfilNoAndamento` (para a Etapa
    governada e o nome dos Perfis); `pendentes`, a conta da Mesa por (Etapa, membro); `urls`, os
    destinos que criam a base, só para quem pode criá-la (R-010).
    """
    pendentes = pendentes or {}
    urls = urls or {}
    governadas = ce.etapas_governadas(perfis)
    nomes_dos_perfis = {str(perfil.perfil.get("id")): perfil.nome for perfil in perfis}
    frentes, sem_frente = [], []
    for fase in centro.fases:
        frente = Frente(
            fase,
            [
                _linha(item, bases, ativo=ativo, urls=urls, pendentes=pendentes)
                for item in fase.providencias
            ],
        )
        if fase.chave in (c.AVALIACAO, c.VAGAS):
            frente.etapas = _etapas_na_fase(
                fase.chave, etapas, governadas, bases, pendentes, ativo=ativo, urls=urls
            )
        elif fase.chave == c.CONVOCACAO:
            confere = any(item.p.responsavel == a.CONFERE for item in fase.providencias)
            if bases.conferencia or confere:
                frente.conferencia = [
                    ComPerfis(
                        r.Quem(pessoa, (r.ALOCACAO_A_CONFERENCIA,)),
                        _perfis([perfil] if perfil else (), nomes_dos_perfis),
                    )
                    for pessoa, perfil in bases.conferencia
                ]
                if not bases.conferencia and ativo:
                    # Com o Processo encerrado, alocar seria recusado: nada a oferecer.
                    frente.url_da_conferencia = urls.get("alocacoes", "")
        elif fase.chave == c.CONCLUSAO:
            designar = any(item.p.responsavel == a.ACESSOS for item in fase.providencias)
            if bases.designacoes or centro.passagem is not None or designar:
                frente.designacoes = [
                    ComPerfis(r.Quem(pessoa, (r.DESIGNACAO,)), _perfis(perfis_, nomes_dos_perfis))
                    for pessoa, perfis_ in bases.designacoes
                ]
                # "Ninguém designado" conta só com a providência de designar (FR-6915).
                frente.designacao_conta = not bases.designacoes and designar
                frente.url_da_designacao = urls.get("designacao", "") if designar else ""
        if frente.tem_algo:
            frentes.append(frente)
        else:
            sem_frente.append(fase.nome)
    presidencia = r.juntar([(pessoa, r.PRESIDENCIA) for pessoa in bases.presidentes])
    return Bloco(
        presidencia,
        ativo,
        frentes,
        sem_frente,
        falta_da_presidencia=bases.falta_da_presidencia,
        presidencia_suspensa=bases.presidencia_suspensa,
    )


# ---------------------------------------------------------------------------------------------
# A leitura
# ---------------------------------------------------------------------------------------------


def ler(edital, centro, andamento):
    """O bloco do Edital para quem vê a matriz. Quem chama decide se a pessoa o vê (FR-6901)."""
    from processo_seletivo.avaliacoes.application.selectors import (
        pendentes_por_membro_nas_etapas,
    )

    alcance = andamento.alcance
    bases = r.ler(edital)
    pendentes = pendentes_por_membro_nas_etapas(
        edital=edital,
        participantes_por_etapa={
            etapa.id: etapa.participantes
            for etapa in andamento.etapas
            if etapa.participantes is not None and bases.alocados.get(etapa.id)
        },
    )
    urls = {}
    if alcance is not None and alcance.conduz:
        urls["alocacoes"] = equipe.endereco_de(edital.processo_id, edital=edital.id)
    # O destino de quem designa é o da providência de designar, que a derivação já resolveu com
    # `_onde_designar` (FR-6708 da `117`) e só preenche para quem designa: perguntá-lo de novo
    # repetiria as consultas (code review do #660).
    designar = next((i.p.url for i in centro.itens if i.p.responsavel == a.ACESSOS and i.p.url), "")
    if designar:
        urls["designacao"] = designar
    return compor(
        centro,
        bases,
        etapas=andamento.etapas,
        perfis=andamento.perfis,
        pendentes=pendentes,
        ativo=alcance.ativo if alcance is not None else True,
        urls=urls,
    )

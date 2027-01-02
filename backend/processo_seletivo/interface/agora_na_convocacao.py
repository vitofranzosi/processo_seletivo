"""O que a convocação de uma lista diz primeiro: a situação, e o que cabe a quem abriu (263).

**Nada aqui decide, e nada aqui lê o banco.** As contagens são as do índice da `143`
(`conducao_da_convocacao.indice`), que já diz o que há a fazer e de quem é, e a leitura, a do
recorte. Este módulo escreve a frase da situação e transforma as perguntas com trabalho em ações,
com o nome que o Centro e Minhas atividades lhes dão.

**O verbo diz se o clique já faz** (UX-5202): só a ação imediata leva "agora"; *Conferir*, *Rever*,
*Decidir* e *Abrir* levam a uma tela que ainda não gravou nada.

**A causa só se diz comprovada** (FR-16702): "após desistência" exige que toda vaga da lista tenha
tido titular convocado e que toda chamada encerrada sem ocupar vaga tenha sido desistência.
"""

from dataclasses import dataclass, field

from django.utils import timezone

from processo_seletivo.convocacao.domain import atendimento, nomes
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import conceitos
from processo_seletivo.interface.quadro_da_convocacao import Consulta, filtrar
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao

#: As seções da tela que têm o formulário da ação: com uma ação só, a seção vem no lugar da lista.
TITULARES, PENDENTES, FILA = "titulares", "pendentes", "fila"

#: Sem ninguém que se possa escolher, a seção só explica.
VER_A_FILA = "Ver a fila"

#: O que o estado permite, e não exige: as que a derivação do Centro marca como condicionais.
CONDICIONAIS = frozenset({"vaga_sem_chamada", "faixa"})

NAO_APURADA, SEM_QUADRO, OBSOLETA = "NOT_APPRAISED", "NO_VACANCY_TABLE", "OBSOLETE"


@dataclass(frozen=True)
class Acao:
    chave: str
    titulo: str
    verbo: str
    url: str = ""
    sub: str = ""
    #: A seção desta tela onde o formulário está; vazia, a ação leva a outra página.
    secao: str = ""
    #: O clique já produz o efeito: a tela diz isso no botão e traz as ressalvas ao lado (UX-5202).
    imediata: bool = False


@dataclass(frozen=True)
class Situacao:
    frase: str
    complemento: str = ""


@dataclass(frozen=True)
class Agora:
    situacao: Situacao
    acoes: list = field(default_factory=list)
    #: `[(quem, [o que])]`: o que está com outra pessoa, para quem lê e não pratica.
    com_outros: list = field(default_factory=list)
    #: O que está parado, e por quê, quando a frase da situação não o diz; e onde ver quem.
    porque: str = ""
    porque_url: str = ""
    #: Se a tela ainda tem de dizer por que o aviso de pendência não sai agora.
    aviso_a_explicar: bool = False

    @property
    def principal(self):
        """A seção no lugar da lista: a da única ação, quando ela é desta tela (FR-16704).

        Havendo algo parado a explicar, a lista fica: é nela que a explicação aparece.
        """
        if len(self.acoes) != 1 or self.porque or self.aviso_a_explicar:
            return ""
        return self.acoes[0].secao

    @property
    def nada_necessario(self):
        """Se a lista não pede ato desta pessoa: o que há é condicional, ou não há (290)."""
        return all(acao.chave in CONDICIONAIS for acao in self.acoes)

    @property
    def convoca(self):
        """Se alguma ação desta pessoa chama alguém: é onde cabe o aviso do resultado (291)."""
        return any(
            acao.secao in (TITULARES, FILA) and acao.verbo != VER_A_FILA for acao in self.acoes
        )

    @property
    def acao_unica(self):
        return len(self.acoes) == 1

    @property
    def secoes(self):
        return {acao.secao for acao in self.acoes if acao.secao}


def _n(quantos, singular, plural):
    return f"{quantos} {singular if quantos == 1 else plural}"


def _quando(instante):
    return timezone.localtime(instante).strftime("%d/%m/%Y às %H:%M")


# --- A situação (FR-16700 a FR-16703) -----------------------------------------------------------


def suplente_a_frente(leitura):
    """Se a primeira da fila é suplente: nem titular, nem posta à frente por recurso, nem
    chamada por outra lista. A palavra só vale para ela (UX-5201)."""
    fila = leitura.get("fila") or []
    if not fila or fila[0].get("noutra_lista"):
        return False
    alvo = chave_da_inscricao(fila[0]["id"])
    fora = {chave_da_inscricao(i) for i in (*leitura["ocupando"], *leitura["reabilitados"])}
    return alvo not in fora


def _depois_de_desistencia(leitura, vagas, sem_chamada):
    """Se as vagas sem ninguém chamado ficaram livres por desistência, e só por ela."""
    linhas = leitura["linhas"]
    encerradas = [x for x in linhas if x["desfecho"] is not None and not x.get("apto")]
    desistencias = [x for x in encerradas if x["desfecho"].especie == nomes.DESISTENCIA_EXPRESSA]
    iniciais = sum(1 for x in linhas if x["convocacao"].especie == nomes.VAGA_INICIAL)
    return (
        len(desistencias) == len(encerradas)
        and len(desistencias) >= sem_chamada
        and iniciais >= vagas
    )


def _pessoas(linhas):
    """As três contagens que a frase leva: confirmadas, prontas e no prazo. As demais são ações."""
    confirmadas = sum(1 for x in linhas if x.get("apto"))
    prontas = len(filtrar(linhas, Consulta(grupo=atendimento.PRONTAS)))
    no_prazo = filtrar(linhas, Consulta(grupo=atendimento.EM_CURSO))
    return confirmadas, prontas, no_prazo


def _complemento(linhas, ativas, *, nao_preenchidas=0, nomeadas=False):
    """O que há de pé, em contagens. `nomeadas` diz que a frase já falou das pessoas convocadas: só
    então "todas" e "ela" têm a quem se referir."""
    confirmadas, prontas, no_prazo = _pessoas(linhas)
    partes = []
    if nao_preenchidas:
        partes.append(
            _n(
                nao_preenchidas,
                "vaga foi declarada não preenchida",
                "vagas foram declaradas não preenchidas",
            )
            + "."
        )
    if confirmadas:
        partes.append(_n(confirmadas, "vaga confirmada", "vagas confirmadas") + ".")
    if prontas:
        partes.append(
            _n(prontas, "vaga pronta para confirmação", "vagas prontas para confirmação") + "."
        )
    if no_prazo:
        quantas = len(no_prazo)
        vencimentos = [x["convocacao"].vencimento for x in no_prazo if x["convocacao"].vencimento]
        # "No prazo de resposta" afirma um prazo que ninguém informou (290, FR-19610).
        uma_so, varias_ = (
            ("está no prazo de resposta", "estão no prazo de resposta")
            if vencimentos
            else ("aguarda resposta", "aguardam resposta")
        )
        if nomeadas and quantas == ativas:
            frase = f"Ela {uma_so}" if quantas == 1 else f"Todas {varias_}"
        elif confirmadas or prontas:
            frase = (
                f"Outra pessoa {uma_so}" if quantas == 1 else f"Outras {quantas} pessoas {varias_}"
            )
        else:
            frase = _n(quantas, f"pessoa convocada {uma_so}", f"pessoas convocadas {varias_}")
        if vencimentos:
            ate = _quando(min(vencimentos))
            frase += f", até {ate}" if quantas == 1 else f"; o primeiro prazo termina em {ate}"
            if sem_data := quantas - len(vencimentos):
                frase += f", e {sem_data} {'não tem' if sem_data == 1 else 'não têm'} data"
        else:
            frase += ", sem data de vencimento"
        partes.append(frase + ".")
    return " ".join(partes)


def situacao(
    *, leitura, vagas, sem_chamada, sem_inscrito, titulares, nao_preenchidas=0, ha_acao=False
):
    """A situação da lista, em uma frase e um complemento (FR-16700).

    Separa as três coisas que quem conduz precisa distinguir: vagas, pessoas convocadas e vagas
    confirmadas. "Ocupada na apuração" não entra: o titular conta como ocupante antes de qualquer
    chamada, e a palavra se lia como vaga preenchida (143, M-09).
    """
    estado = leitura["ocupacao"]["estado"]
    linhas = leitura["linhas"]
    if sem_inscrito and ha_acao:
        # A lista sem concorrente cuja vaga tem destino (155, FR-6332): há o que fazer.
        return Situacao("Ninguém concorre por esta lista.")
    if sem_inscrito:
        return Situacao(
            "Não se aplica.",
            "Ninguém concorre por esta lista: não há vaga a ocupar nem quem convocar.",
        )
    # Quem está de pé: em aberto ou com a vaga confirmada. Quem encerrou sem ocupar fica no quadro.
    de_pe = [x for x in linhas if x["desfecho"] is None or x.get("apto")]
    # A chamada para regularizar ainda não é para a vaga; a regularizada, sim.
    para_vaga = [
        x for x in de_pe if x.get("apto") or x["convocacao"].especie != nomes.PARA_REGULARIZAR
    ]
    complemento = _complemento(linhas, len(de_pe), nao_preenchidas=nao_preenchidas)
    if estado == SEM_QUADRO:
        return Situacao("Este Edital não publicou quadro de vagas para esta lista.", complemento)
    if estado == NAO_APURADA:
        return Situacao("Ainda não foi definido quem ocupa as vagas.", complemento)
    if estado == OBSOLETA:
        return Situacao("A definição das vagas precisa ser atualizada.", complemento)
    if not vagas:
        return Situacao("Nenhuma vaga a ocupar nesta lista.", complemento)
    if not linhas:
        faltam = leitura["ocupacao"]["faltando"]
        return Situacao(
            _n(vagas, "vaga disponível.", "vagas disponíveis."),
            "Nenhuma pessoa foi convocada até o momento."
            + (
                f" Há {_n(faltam, 'vaga', 'vagas')} sem titular definido."
                if faltam and (titulares or {}).get("pessoas")
                else ""
            )
            + (f" {complemento}" if complemento else ""),
        )
    if sem_chamada:
        frase = f"Há {_n(sem_chamada, 'vaga disponível', 'vagas disponíveis')} "
        frase += (
            "após desistência."
            if _depois_de_desistencia(leitura, vagas, sem_chamada)
            else "para nova convocação."
        )
        return Situacao(frase, " ".join(filter(None, [_quem_vem(leitura), complemento])))
    confirmadas = sum(1 for x in linhas if x.get("apto"))
    if confirmadas >= vagas and confirmadas == len(de_pe):
        return Situacao(
            "A vaga está confirmada." if vagas == 1 else f"As {vagas} vagas estão confirmadas.",
            _complemento([], 0, nao_preenchidas=nao_preenchidas),
        )
    if not para_vaga:
        return Situacao(f"{_n(vagas, 'vaga', 'vagas')} nesta lista.", complemento)
    return Situacao(
        f"{_n(len(para_vaga), 'pessoa convocada', 'pessoas convocadas')} para "
        f"{_n(vagas, 'vaga', 'vagas')}.",
        _complemento(
            linhas,
            len(de_pe),
            nao_preenchidas=nao_preenchidas,
            nomeadas=len(para_vaga) == len(de_pe),
        ),
    )


def _quem_vem(leitura):
    fila = leitura.get("fila") or []
    if leitura.get("esgotou") or not fila:
        if leitura.get("corte"):
            return "Não há mais quem convocar até o limite definido."
        return "Nenhum candidato a convocar nesta lista."
    if all(pessoa.get("noutra_lista") for pessoa in fila):
        return "Quem está na fila foi convocado por outra lista do curso."
    if suplente_a_frente(leitura):
        return "Há suplente na fila."
    return "Há quem convocar na fila."


# --- As ações (FR-16704 a FR-16707) -------------------------------------------------------------


def nome_da_proxima(leitura):
    """O ato sobre quem está à frente na fila, com o nome que o Centro também usa (UX-5201)."""
    fila = leitura.get("fila") or []
    if fila and fila[0].get("noutra_lista"):
        return a.VAGA_COM_A_FILA_PARADA
    return a.PROXIMO_SUPLENTE if suplente_a_frente(leitura) else a.PROXIMA_DA_FILA


def _da_vaga(leitura, pergunta):
    fila = leitura["fila"]
    parada = fila[0].get("noutra_lista")
    detalhe = pergunta.detalhe.replace(f", por {CONDUZ}", "")
    return Acao(
        "vaga_sem_chamada",
        nome_da_proxima(leitura),
        # Sem ninguém que se possa escolher, a seção explica, e não tem formulário.
        VER_A_FILA if all(x.get("noutra_lista") for x in fila) else "Abrir formulário",
        sub=(
            f"{detalhe[:1].upper()}{detalhe[1:]}."
            if parada
            else f"{fila[0]['nome']} · {fila[0]['protocolo']}"
        ),
        secao=FILA,
    )


#: `(verbo de uma, verbo de várias, a linha de baixo)` de cada ação que leva a outra página.
_TEXTOS = {
    "renuncias": (
        "Conferir renúncia",
        "Conferir renúncias",
        "A vaga só fica livre depois do registro.",
    ),
    "vencidas": (
        "Conferir não atendimento",
        "Conferir não atendimento",
        "Nada do que foi pedido chegou no prazo.",
    ),
    "vencidas_a_decidir": ("Abrir convocação", "Abrir convocações", ""),
    "a_conferir": ("Conferir documentos", "Conferir documentos", ""),
    "prontas": (
        "Conferir confirmações",
        "Conferir confirmações",
        "Tudo o que foi pedido pelo sistema está recebido e conferido.",
    ),
    "a_rever": (
        "Rever não atendimento",
        "Rever não atendimentos",
        "Antes do registro, o sistema já tinha recebido resposta.",
    ),
    "avisos_que_nao_sairam": ("Ver aviso", "Ver avisos", "O prazo já está correndo."),
}


def _que_leva(chave, quantas, url, **opcoes):
    uma, varias, sub = _TEXTOS[chave]
    titulo = a.nome_na_convocacao(chave, quantas, **opcoes)
    return Acao(chave, titulo, uma if quantas == 1 else varias, url, sub)


#: De quem é cada ato: quem confere documentos, quem retifica, e, nos demais, quem conduz.
CONDUZ, CONFERE = "quem conduz a convocação", "quem confere os documentos"
RETIFICA = "quem elabora Retificações"
_DE_QUEM = {"a_conferir": CONFERE, "pendencia": CONFERE, "retificar": RETIFICA}


@dataclass(frozen=True)
class Fatos:
    """O que a view já leu para a tela, e as páginas que ela não monta (263)."""

    #: As vagas da lista, sem as declaradas não preenchidas; e quantas foram declaradas.
    vagas: int
    nao_preenchidas: int
    #: As que nenhuma chamada cobre (133, FR-4547).
    sem_chamada: int
    #: As convocações cuja comunicação o gesto emite: a de resultado indeterminado fica de fora.
    a_comunicar: int
    #: Quantas o aviso de pendência alcançaria agora; e se há pendência que ele não alcança.
    a_avisar: int
    aviso_a_explicar: bool
    #: `(quantas, endereço, sem vencimento)` das que se decidem uma a uma, e não estão a conferir
    #: nem prontas: a conta do Centro, que cobra cada pessoa uma vez (211, FR-11553).
    a_decidir: tuple
    #: `(quantas, endereço)` dos avisos de convocação que não saíram.
    avisos_que_nao_sairam: tuple
    #: Por que a convocação ainda depende de outro passo, na razão do Centro: uma função, porque a
    #: resposta custa consultas, e só importa quando a próxima faixa seria oferecida.
    espera: object
    continuacao_admitida: bool
    com_quadro: bool
    #: A vaga da lista em que ninguém concorre, quando ela tem destino (155, FR-6332).
    vaga_sem_concorrente: dict | None
    #: `ocupacao`, `confirmar`, `nao_atendimento` e `retificar` — vazio se a fase não a admite.
    enderecos: dict


def ler(
    *,
    leitura,
    perguntas,
    titulares,
    fatos,
    sem_inscrito,
    pode_emitir,
    confere,
    pode_retificar,
):
    """`Agora`: a situação e as ações de quem está vendo, na ordem fixa do índice (143, FR-5003).

    As ações que o índice não conta — a apuração para trás, a próxima faixa, o ato que a vaga pede e
    o aviso que não saiu — são as que o andamento deriva, nas mesmas condições: sem elas, o Centro
    mandava solicitar a faixa e esta tela dizia que não havia ato (FR-16707).

    **O ato que não é de quem lê não some** (FR-16706): vira "com quem conduz", ou "com quem
    confere".
    """
    estado = leitura["ocupacao"]["estado"]
    todas, porque, porque_url = [], "", ""
    if estado == OBSOLETA and not sem_inscrito:
        todas.append(
            Acao(
                "obsoleta",
                conceitos.ato_simples(a.APURACAO, a.SUCEDER_APURACAO),
                "Abrir ocupação",
                fatos.enderecos["ocupacao"],
                "Enquanto isso, o GPS não aceita convocar por esta lista.",
            )
        )
    for pergunta in perguntas:
        if leitura.get("empate") and pergunta.chave in ("a_convocar", "vaga_sem_chamada"):
            # Com a última vaga em empate, o comando recusa toda chamada nova (265).
            continue
        if pergunta.chave == "vaga_sem_chamada" and not pergunta.ato:
            acoes, porque = _sem_ninguem_a_chamar(leitura, pergunta.vaga, fatos)
            porque_url = pergunta.detalhe_url if porque else ""
            todas += acoes
            continue
        acao = _acao(pergunta, leitura=leitura, fatos=fatos)
        if acao is not None:
            todas.append(acao)
    if sem_inscrito and fatos.vaga_sem_concorrente is not None:
        acoes, porque = _da_ocupacao(fatos.vaga_sem_concorrente, fatos)
        todas += acoes
    quantos, url = fatos.avisos_que_nao_sairam
    if quantos:
        todas.append(_que_leva("avisos_que_nao_sairam", quantos, url))
    impedimento = (titulares or {}).get("impedimento")
    if impedimento and estado not in (NAO_APURADA, OBSOLETA, SEM_QUADRO):
        porque, porque_url = impedimento["detalhe"], ""

    pode = {CONDUZ: pode_emitir, CONFERE: confere, RETIFICA: pode_retificar}
    minhas, com_outros = [], {}
    for acao in todas:
        de_quem = _DE_QUEM.get(acao.chave, CONDUZ)
        if pode[de_quem]:
            minhas.append(acao)
        else:
            titulo = acao.titulo[:1].lower() + acao.titulo[1:]
            com_outros.setdefault(de_quem, []).append(titulo)
    return Agora(
        situacao=situacao(
            leitura=leitura,
            vagas=fatos.vagas,
            nao_preenchidas=fatos.nao_preenchidas,
            sem_chamada=fatos.sem_chamada,
            sem_inscrito=sem_inscrito,
            titulares=titulares,
            ha_acao=bool(todas or porque),
        ),
        acoes=minhas,
        com_outros=list(com_outros.items()),
        porque=porque,
        porque_url=porque_url,
        aviso_a_explicar=fatos.aviso_a_explicar,
    )


def _acao(pergunta, *, leitura, fatos):
    """A ação de uma linha do índice, seja de quem for; `None` onde não há ato a praticar."""
    chave, quantas, url = pergunta.chave, pergunta.quantas, pergunta.url
    if chave == "pendencia":
        # **Do gesto, e não da linha** (134): ele alcança quem não foi avisado hoje, e a linha só
        # conta quem nunca foi avisado desta pendência.
        if not fatos.a_avisar:
            return None
        return Acao(
            "pendencia",
            f"Avisar {_n(fatos.a_avisar, 'pessoa', 'pessoas')} com documento pendente",
            "Enviar aviso agora"
            if fatos.a_avisar == 1
            else f"Enviar {fatos.a_avisar} avisos agora",
            imediata=True,
        )
    if chave == "vencidas_a_decidir":
        quantas, url, sem_vencimento = fatos.a_decidir
        return _que_leva(chave, quantas, url, sem_vencimento=sem_vencimento) if quantas else None
    if not quantas or not pergunta.ato:
        return None
    if chave == "a_convocar":
        titulo = a.nome_na_convocacao(chave, quantas)
        return Acao(chave, titulo, "Abrir formulário", secao=TITULARES)
    if chave == "sem_comunicacao":
        if not fatos.a_comunicar:
            return None
        titulo = a.nome_na_convocacao(
            chave, fatos.a_comunicar, por_publicacao=leitura["canal"].publicacao
        )
        sub = "O prazo ainda não começou a correr."
        return Acao(chave, titulo, "Abrir formulário", sub=sub, secao=PENDENTES)
    if chave == "vaga_sem_chamada":
        return _da_vaga(leitura, pergunta)
    if chave == "vencidas":
        url = fatos.enderecos["nao_atendimento"]
    elif chave == "prontas":
        url = fatos.enderecos["confirmar"]
    return _que_leva(chave, quantas, url) if chave in _TEXTOS else None


def _da_ocupacao(vaga, fatos):
    """`(ações, razão)` da vaga que ninguém pode ocupar (155): os caminhos dela, ou o que espera."""
    if vaga["disponivel"]:
        ocupacao = fatos.enderecos["ocupacao"]
        acoes = [Acao("ato_da_vaga", vaga["ato"], "Abrir ocupação", ocupacao, vaga["frase"])]
        if vaga.get("silente") and fatos.enderecos["retificar"]:
            acoes.append(
                Acao(
                    "retificar",
                    a.RETIFICAR_A_REVERSAO,
                    "Abrir Retificação",
                    fatos.enderecos["retificar"],
                )
            )
        return acoes, ""
    if vaga.get("reversao"):
        return [], vaga["frase"]
    motivos = "; ".join(i["frase"] for i in vaga["impedimentos"])
    if not motivos:
        return [], ""
    return [], motivos[:1].upper() + motivos[1:] + ("" if motivos.endswith(".") else ".")


def _sem_ninguem_a_chamar(leitura, vaga, fatos):
    """`(ações, razão)` da vaga sem ninguém na fila (155; 014, D-011)."""
    if vaga is not None:
        acoes, razao = _da_ocupacao(vaga, fatos)
        return acoes, razao if acoes or razao else "Não há mais quem convocar nesta lista."
    if not (leitura.get("esgotou") and leitura.get("corte") and fatos.com_quadro):
        return [], "Não há mais quem convocar nesta lista."
    if not fatos.continuacao_admitida:
        return [], (
            "Este Edital não prevê chamar além do limite definido. A vaga fica a ocupar; o que "
            "fazer com ela é o que o Edital disser."
        )
    if espera := fatos.espera():
        # O beco `J-06`: a faixa já trouxe gente, e a Etapa que a habilita ainda não terminou.
        return [], f"{espera[:1].upper()}{espera[1:]}."
    sub = "Há vaga a ocupar, e não há mais quem convocar até o limite definido."
    return [Acao("faixa", a.PROXIMA_FAIXA, "Abrir ocupação", fatos.enderecos["ocupacao"], sub)], ""

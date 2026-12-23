"""Como atender à convocação, e em que pé ela está: a projeção da página do candidato (214).

**Por que existe.** A página tinha duas estruturas. Com documento pedido, ela conduzia; sem, dizia
*"siga as instruções do Edital"* e deixava "Desistir desta vaga" como o único botão. Aqui a situação
é uma só, decidida pela primeira linha que valer (FR-11801), e a página, o acompanhamento e a lista
leem dela (FR-11812).

**Puro, como `situacao.py` e `obrigacoes.py`** (D-001): recebe o que as views já leram, não lê
relógio, não consulta o banco e não grava. Não há estado de atendimento gravado, nem ato em que a
pessoa diga que atendeu (FR-11806).

**O que o GPS não sabe tem palavra própria.** O que se faz fora dele não chega aqui; *"feito"* só se
diz do que foi pedido pelo GPS e veio por ele (FR-11804, FR-11805).
"""

from dataclasses import dataclass

from django.urls import reverse

from processo_seletivo.convocacao.domain import nomes as convocacao_nomes
from processo_seletivo.convocacao.domain import o_que_fazer
from processo_seletivo.editais.domain import secoes
from processo_seletivo.portal import obrigacoes as da_convocacao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.publicacoes.infrastructure import apresentacao

RESULTADO = "RESULTADO"
FECHADA = "FECHADA"
VENCIDA = "VENCIDA"
TAREFA_NO_GPS = "TAREFA_NO_GPS"
SO_NO_EDITAL = "SO_NO_EDITAL"
PARTE_FEITA = "PARTE_FEITA"
#: As situações em que ainda se espera algo da pessoa, ou não se sabe se há.
A_FAZER = frozenset({TAREFA_NO_GPS, SO_NO_EDITAL})
ABERTAS = A_FAZER | {PARTE_FEITA}

TITULOS = {
    TAREFA_NO_GPS: da_convocacao.TITULO_ABERTA,
    SO_NO_EDITAL: da_convocacao.TITULO_ABERTA,
    PARTE_FEITA: da_convocacao.TITULO_SEM_PROVIDENCIA,
    VENCIDA: da_convocacao.TITULO_ENCERRADA_PELO_PRAZO,
    FECHADA: da_convocacao.TITULO_ENCERRADA_PELO_PROCESSO,
    RESULTADO: da_convocacao.TITULO_DECIDIDA,
}
O_QUE_FAZER = "O que você precisa fazer"
NADA_A_FAZER_AGORA = "Nada a fazer agora"
E_AGORA = "E agora?"
O_QUE_VEM_DEPOIS = "O que vem depois"
TITULOS_DO_BLOCO = {
    TAREFA_NO_GPS: O_QUE_FAZER,
    SO_NO_EDITAL: O_QUE_FAZER,
    PARTE_FEITA: NADA_A_FAZER_AGORA,
    VENCIDA: E_AGORA,
    FECHADA: E_AGORA,
    RESULTADO: O_QUE_VEM_DEPOIS,
}

VER_O_EDITAL = "Ver o Edital publicado"
CONFERIR_O_QUE_ENVIOU = "Conferir o que você enviou"
CONFERIR_O_REQUERIMENTO = "Conferir o Requerimento de Matrícula enviado"
PREENCHER_O_REQUERIMENTO = "Preencher o Requerimento de Matrícula"
RESSALVA_SEM_PEDIDO = "Esta convocação ainda não é o resultado: a comissão o registra depois."
GUARDE_O_COMPROVANTE = "Se você atendeu fora do GPS, guarde o comprovante."
# O começo da frase do contato; o endereço entra depois, como link (FR-6415 da `156`).
DUVIDA = "Se tiver dúvida, fale com"
NAO_CONSEGUIU = "Se não conseguiu atender, fale com"
ENVIOU_E_NAO_APARECE = "Se você enviou algo que não aparece aqui, fale com"

# --- Onde você está ------------------------------------------------------------------------------
FEITO = "Feito"
AGORA = "Agora"
EM_PARALELO = "Em paralelo"
DEPOIS = "Depois"
PRAZO_ENCERRADO = "Prazo encerrado"
ENVIO_ENCERRADO = "Envio encerrado"
NADA_OBRIGATORIO = "Nada obrigatório"
SEM_REGISTRO = "Sem registro no GPS"

O_GPS_NAO_RECEBE = (
    "O GPS não recebe confirmação do que é feito fora dele; a comissão registra o resultado."
)
AINDA_VAI_REGISTRAR = "Ela ainda vai registrar o resultado."
A_ANALISE_NAO_TERMINOU = "A análise ainda não terminou."
APARECE_AQUI = "Aparece nesta página."


@dataclass(frozen=True)
class Elo:
    rotulo: str
    destino: str


@dataclass(frozen=True)
class Trecho:
    """O texto de uma seção do Edital publicado, com o título que ele lhe deu (FR-11803)."""

    titulo: str
    texto: str


@dataclass(frozen=True)
class Passo:
    nome: str
    estado: str
    #: A regra da folha: `feito`, `agora`, `encerrado` ou vazia. A cor só acompanha a palavra.
    marca: str = ""
    detalhe: str = ""

    @property
    def atual(self):
        return self.marca == "agora"


@dataclass(frozen=True)
class Atendimento:
    situacao: str
    frases: tuple = ()
    #: **No máximo uma**, e só onde há o que fazer (FR-11801).
    acao: Elo | None = None
    secundarios: tuple = ()
    trechos: tuple = ()
    contato: str = ""
    cabe_a_consequencia: bool = False
    ressalva: str = ""
    passos: tuple = ()
    #: O que vem depois do resultado, e o caminho dele (FR-6410 a FR-6414 da `156`).
    proximo_passo: str = ""
    proximo_passo_no_edital: Elo | None = None
    proximo_passo_fim: str = "."
    #: O desfecho encerrou a convocação sem incluir a pessoa.
    encerrou_sem_incluir: bool = False

    @property
    def titulo(self):
        return TITULOS[self.situacao]

    @property
    def titulo_do_bloco(self):
        return TITULOS_DO_BLOCO[self.situacao]

    @property
    def proximo_passo_em_texto(self):
        """O próximo passo sem link, para o acompanhamento, que já tem o seu."""
        if self.proximo_passo_no_edital is None:
            return ""
        elo = self.proximo_passo_no_edital
        return f"{self.proximo_passo} {elo.rotulo}{self.proximo_passo_fim}"

    @property
    def aberta(self):
        return self.situacao in ABERTAS

    @property
    def marca(self):
        """A regra da folha para o bloco: pede ação, não pede, ou está encerrado.

        O verde é de quem cumpriu ou foi incluído: um indeferimento em verde diria o contrário do
        que está escrito.
        """
        if self.situacao in A_FAZER:
            return ""
        encerrado = self.situacao in (VENCIDA, FECHADA) or self.encerrou_sem_incluir
        return "encerrado" if encerrado else "nada-a-fazer"


def do_candidato(
    *,
    inscricao,
    obrigacoes,
    politica,
    requerimento,
    estado,
    desfecho,
    vencimento,
    status_do_processo="",
    conteudo=None,
    rotulo_do_desfecho="",
):
    """O atendimento da convocação vigente.

    `obrigacoes` é a projeção da `118`, ou `None` sem documento pedido; `politica`, a
    `Disponibilidade` do Requerimento; `requerimento`, o chamado dele na tela (`"preencher"`,
    `"conferir"` ou vazio), que já não oferece o que o comando recusaria (FR-1098 da `059`).
    """
    lido = _Lido(
        inscricao=inscricao,
        obrigacoes=obrigacoes,
        politica=politica,
        requerimento=requerimento,
        estado=estado,
        desfecho=desfecho,
        vencimento=vencimento,
        status_do_processo=status_do_processo,
        conteudo=conteudo or {},
        rotulo_do_desfecho=rotulo_do_desfecho,
    )
    situacao = _situacao(lido)
    campos = {
        RESULTADO: _resultado,
        FECHADA: _fechada,
        VENCIDA: _vencida,
        TAREFA_NO_GPS: _tarefa,
        SO_NO_EDITAL: _so_no_edital,
        PARTE_FEITA: _parte_feita,
    }[situacao](lido)
    return Atendimento(
        situacao=situacao,
        cabe_a_consequencia=situacao in A_FAZER and lido.prazo_correndo,
        ressalva=_ressalva(lido, situacao),
        passos=_passos(lido, situacao),
        **campos,
    )


@dataclass(frozen=True)
class _Lido:
    inscricao: object
    obrigacoes: object
    politica: object
    requerimento: str
    estado: str
    desfecho: object
    vencimento: object
    status_do_processo: str
    conteudo: dict
    rotulo_do_desfecho: str

    @property
    def requerimento_na_chamada(self):
        return da_convocacao.requerimento_na_chamada(self.politica)

    @property
    def requerimento_enviado(self):
        return bool(self.politica is not None and self.politica.exigido and self.politica.enviado)

    @property
    def requerimento_a_preencher(self):
        if self.obrigacoes is not None:
            return self.obrigacoes.requerimento_a_preencher_na_chamada
        return self.requerimento == "preencher"

    @property
    def pede_obrigatorio(self):
        """Algo obrigatório foi pedido pelo GPS nesta convocação."""
        tem_documento = self.obrigacoes is not None and self.obrigacoes.pede_documento_obrigatorio
        return tem_documento or self.requerimento_na_chamada

    @property
    def pede_algo(self):
        return self.obrigacoes is not None or self.requerimento_na_chamada

    @property
    def obrigatorio_todo_recebido(self):
        """Tudo o que era obrigatório chegou pelo GPS (FR-11805)."""
        sem_tarefa = self.obrigacoes is None or not self.obrigacoes.tarefas_de_documento
        return sem_tarefa and (not self.requerimento_na_chamada or self.requerimento_enviado)

    @property
    def prazo_correndo(self):
        return (
            self.estado == convocacao_nomes.CONVOCADO_PRAZO_EM_CURSO
            and self.vencimento is not None
            and self.status_do_processo not in PROCESSO_FINAL
        )

    @property
    def edital(self):
        # A página pública não tem âncora por seção; a mais próxima é a do documento publicado.
        pagina = reverse("portal:selecao", args=[self.inscricao.edital_id])
        return f"{pagina}#documentos-titulo"

    @property
    def conferir_o_requerimento(self):
        if not self.requerimento_enviado:
            return ()
        return (Elo(CONFERIR_O_REQUERIMENTO, self.pagina_do_requerimento),)

    @property
    def pagina_do_requerimento(self):
        return reverse("portal:requerimento", args=[self.inscricao.id])

    @property
    def linha_do_requerimento(self):
        """*"Requerimento de Matrícula: não enviado…"*, sem link, quando já não cabe enviar."""
        return da_convocacao.linha_informativa_do_requerimento(
            self.politica, desfecho=self.desfecho
        )


def _situacao(lido):
    """A primeira linha que vale (FR-11801). A renúncia tem página própria e não chega aqui."""
    if lido.desfecho is not None:
        return RESULTADO
    if lido.status_do_processo in PROCESSO_FINAL:
        return FECHADA
    if lido.estado == convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO:
        return VENCIDA
    if (lido.obrigacoes is not None and lido.obrigacoes.tarefas) or lido.requerimento_a_preencher:
        return TAREFA_NO_GPS
    # O Requerimento pedido, não enviado e que a política não deixa preencher agora também cai no
    # Edital: "nada a fazer" seria falso.
    if lido.obrigacoes is None and not (lido.requerimento_na_chamada and lido.requerimento_enviado):
        return SO_NO_EDITAL
    return PARTE_FEITA


def _tarefa(lido):
    if lido.obrigacoes is not None:
        acao = lido.obrigacoes.acao
        return {
            "frases": (lido.obrigacoes.resumo_do_que_falta,),
            "acao": Elo(acao.rotulo, f"#{acao.ancora}"),
        }
    return {
        "frases": (o_que_fazer.SO_O_REQUERIMENTO,),
        "acao": Elo(PREENCHER_O_REQUERIMENTO, lido.pagina_do_requerimento),
    }


def _so_no_edital(lido):
    return {
        "frases": (o_que_fazer.sem_pedido(prazo_correndo=lido.prazo_correndo),)
        + _sem_vazias(lido.linha_do_requerimento),
        "acao": Elo(VER_O_EDITAL, lido.edital),
        "secundarios": lido.conferir_o_requerimento,
        "trechos": trechos_do_edital(lido.conteudo),
        "contato": DUVIDA,
    }


def _parte_feita(lido):
    o = lido.obrigacoes
    if o is None:
        return {
            "frases": (requerimento_recebido(lido.politica),),
            "secundarios": lido.conferir_o_requerimento,
        }
    secundarios = ()
    if o.convite_ao_opcional:
        secundarios += (Elo(o.convite_ao_opcional, "#documentos-opcionais"),)
    if o.ja_apresentados or o.requerimento_enviado:
        secundarios += (Elo(CONFERIR_O_QUE_ENVIOU, "#o-que-voce-ja-apresentou"),)
    else:
        secundarios += (Elo(VER_O_EDITAL, lido.edital),)
    return {
        "frases": _sem_vazias(o.frase_de_conclusao, o.frase_do_opcional),
        "secundarios": secundarios,
    }


def _vencida(lido):
    secundarios = lido.conferir_o_requerimento + (Elo(VER_O_EDITAL, lido.edital),)
    if lido.obrigacoes is not None:
        # A frase do contato sai do texto e volta com o endereço em link; o que ficou sem envio está
        # no resumo, logo abaixo.
        return {
            "frases": lido.obrigacoes.frase_do_fechamento[:-1],
            "contato": ENVIOU_E_NAO_APARECE,
            "secundarios": (Elo(VER_O_EDITAL, lido.edital),),
        }
    decorrido = da_convocacao.frase_do_prazo_decorrido(lido.vencimento)
    if lido.pede_algo:
        return {
            "frases": (decorrido, *_sem_vazias(lido.linha_do_requerimento)),
            "contato": ENVIOU_E_NAO_APARECE,
            "secundarios": secundarios,
        }
    # **Nada de "algo enviado"** (FR-11808): esta convocação não pediu envio nenhum.
    return {
        "frases": (decorrido, GUARDE_O_COMPROVANTE),
        "contato": NAO_CONSEGUIU,
        "secundarios": secundarios,
    }


def _fechada(lido):
    if lido.obrigacoes is not None:
        return {
            "frases": lido.obrigacoes.frase_do_fechamento[:-1],
            "contato": ENVIOU_E_NAO_APARECE,
            "secundarios": (Elo(VER_O_EDITAL, lido.edital),),
        }
    return {
        "frases": (
            f"Este Processo Seletivo foi {_participio(lido)}, e o portal não recebe mais envios.",
            *_sem_vazias(lido.linha_do_requerimento),
        ),
        "contato": DUVIDA,
        "secundarios": lido.conferir_o_requerimento + (Elo(VER_O_EDITAL, lido.edital),),
    }


def _resultado(lido):
    texto, elo, fim = _proximo_passo(lido)
    secundarios = () if lido.obrigacoes is not None else lido.conferir_o_requerimento
    if elo is None:
        secundarios += (Elo(VER_O_EDITAL, lido.edital),)
    return {
        "frases": _sem_vazias(lido.linha_do_requerimento if lido.obrigacoes is None else ""),
        "proximo_passo": texto,
        "proximo_passo_no_edital": elo,
        "proximo_passo_fim": fim,
        "encerrou_sem_incluir": (
            lido.desfecho.especie not in convocacao_nomes.DESFECHOS_QUE_INCLUEM
        ),
        "contato": DUVIDA,
        "secundarios": secundarios,
    }


def _proximo_passo(lido):
    """O que vem depois, **só do Edital publicado** (FR-6410 a FR-6414 da `156`, FR-11809).

    Nenhuma frase presume matrícula, bolsa ou contratação, nem diz que a documentação foi entregue a
    alguém: o GPS não sabe disso.
    """
    especie = lido.desfecho.especie
    if especie in convocacao_nomes.DESFECHOS_QUE_INCLUEM:
        titulo = _titulo_da_secao(lido.conteudo, "matricula")
        if titulo:
            return "O Edital explica o que vem depois em", Elo(f"«{titulo}»", lido.edital), "."
        return (
            "Consulte o",
            Elo("Edital publicado", lido.edital),
            " para saber o que vem depois.",
        )
    if especie == convocacao_nomes.INDEFERIMENTO:
        titulo = _titulo_da_secao(lido.conteudo, "recursos")
        if titulo:
            return "O Edital diz se e como recorrer em", Elo(f"«{titulo}»", lido.edital), "."
    return "", None, ""


def requerimento_recebido(politica):
    em = getattr(politica, "enviado_em", None)
    quando = f" em {da_convocacao.data_e_hora(em)}" if em else ""
    return (
        f"Recebemos o seu Requerimento de Matrícula{quando}. A comissão ainda vai concluir a "
        "análise."
    )


def _ressalva(lido, situacao):
    if situacao not in ABERTAS:
        return ""
    if lido.obrigacoes is not None:
        return lido.obrigacoes.ressalva
    # *"A comissão confere o que você enviar"* só a quem algo foi pedido.
    return da_convocacao.ressalva(lido.politica) if lido.pede_algo else RESSALVA_SEM_PEDIDO


# --- Os passos -----------------------------------------------------------------------------------


def _passos(lido, situacao):
    return (
        Passo("Convocação", FEITO, "feito"),
        _sua_parte(lido, situacao),
        _com_a_comissao(lido, situacao),
        _o_resultado(lido, situacao),
    )


def _contagens(lido, *rotulos):
    """As contagens da FR-3727 da `118`, só as que contam algo, na ordem dela."""
    if lido.obrigacoes is None:
        return ""
    return " ".join(
        f"{rotulo}: {numero}."
        for rotulo, numero in lido.obrigacoes.andamento
        if numero and rotulo in rotulos
    )


def _sua_parte(lido, situacao):
    nome = "Sua parte"
    if situacao == TAREFA_NO_GPS:
        falta = "Falta o Requerimento de Matrícula." if lido.requerimento_a_preencher else ""
        detalhe = " ".join(_sem_vazias(_contagens(lido, "A corrigir", "A enviar"), falta))
        return Passo(nome, AGORA, "agora", detalhe)
    if situacao == SO_NO_EDITAL:
        return Passo(nome, AGORA, "agora", "Ver no Edital se há algo a fazer.")
    if lido.pede_obrigatorio:
        if lido.obrigatorio_todo_recebido:
            return Passo(nome, FEITO, "feito")
        # Com o resultado, ou com o Processo encerrado antes do vencimento, dizer "prazo encerrado"
        # inventaria um prazo que talvez não tenha vencido.
        estado = PRAZO_ENCERRADO if situacao == VENCIDA else ENVIO_ENCERRADO
        return Passo(nome, estado, "encerrado")
    return Passo(nome, NADA_OBRIGATORIO if lido.pede_algo else SEM_REGISTRO, "encerrado")


def _com_a_comissao(lido, situacao):
    nome = "Com a comissão"
    contagens = _contagens(lido, "Aguardando conferência", "Conferidos")
    if situacao == RESULTADO:
        return Passo(nome, FEITO, "feito")
    if situacao == FECHADA:
        # **Ninguém mais confere nem registra** (D-015 da `118`): "agora" prometeria um ato que o
        # sistema recusa.
        return Passo(nome, f"Processo {_participio(lido)}", "encerrado")
    if situacao == TAREFA_NO_GPS:
        if contagens or lido.requerimento_enviado:
            return Passo(nome, EM_PARALELO, "", contagens)
        return Passo(nome, DEPOIS)
    if situacao == SO_NO_EDITAL:
        return Passo(nome, DEPOIS, "", O_GPS_NAO_RECEBE)
    if situacao == VENCIDA:
        return Passo(
            nome, AGORA, "agora", AINDA_VAI_REGISTRAR if lido.pede_algo else O_GPS_NAO_RECEBE
        )
    terminou = lido.obrigacoes is not None and lido.obrigacoes.conferencia_terminada
    detalhe = AINDA_VAI_REGISTRAR if terminou else A_ANALISE_NAO_TERMINOU
    return Passo(nome, AGORA, "agora", " ".join(_sem_vazias(contagens, detalhe)))


def _o_resultado(lido, situacao):
    nome = "Resultado"
    if situacao == RESULTADO:
        return Passo(nome, lido.rotulo_do_desfecho or "Registrado", "agora")
    if situacao == FECHADA:
        return Passo(nome, SEM_REGISTRO, "encerrado")
    return Passo(nome, DEPOIS, "", APARECE_AQUI)


# --- O trecho do Edital --------------------------------------------------------------------------


def trechos_do_edital(conteudo):
    """O texto publicado das seções de convocação e de matrícula que não estão vazias (D-009).

    Inteiro, com o título que o Edital lhe deu, e sem resumo nem dedução: quem interpreta o Edital
    não é o sistema (FR-11803).
    """
    trechos = []
    for chave in ("convocacao", "matricula"):
        texto = _texto_da_secao(conteudo, chave)
        if texto:
            trechos.append(Trecho(_titulo_da_secao(conteudo, chave), texto))
    return tuple(trechos)


def _texto_da_secao(conteudo, chave):
    """O texto redigido da seção, na ordem do documento.

    Por perguntas, a matrícula reúne o acesso ao curso e a homologação: mostrar só a primeira parte
    sob o título da seção esconderia a instrução que estivesse nas outras.
    """
    textos = _textos(conteudo)
    if secoes.apresentacao_de(conteudo) != secoes.POR_PERGUNTAS:
        return textos.get(chave, "")
    apresentada = next(s for s in secoes.APRESENTACAO if s.principal == chave)
    partes = []
    for parte in apresentada.ordem:
        if not textos.get(parte):
            continue
        if parte != chave:
            partes.append(secoes.POR_CHAVE[parte].title)
        partes.append(textos[parte])
    return "\n\n".join(partes)


def _textos(conteudo):
    return {
        secao.get("key"): secoes.texto_redigido(secao.get("content"))
        for secao in conteudo.get("sections") or []
        if isinstance(secao, dict)
    }


def _titulo_da_secao(conteudo, chave):
    """O título da seção como o documento publicado o traz, ou vazio com a seção vazia.

    Na apresentação por perguntas da `069`, a seção reúne outras e o que o sistema gera, e quem sabe
    se ela sai no documento é o plano dele (R-003 da `156`).
    """
    if secoes.apresentacao_de(conteudo) == secoes.POR_PERGUNTAS:
        if not apresentacao.plano(conteudo).numeros.get(chave):
            return ""
        return next(s.titulo for s in secoes.APRESENTACAO if s.principal == chave)
    if not _textos(conteudo).get(chave):
        return ""
    return next((s.get("title") or "" for s in conteudo["sections"] if s.get("key") == chave), "")


def _participio(lido):
    return da_convocacao.ENCERRADO_OU_CANCELADO.get(lido.status_do_processo, "encerrado")


def _sem_vazias(*frases):
    return tuple(frase for frase in frases if frase)

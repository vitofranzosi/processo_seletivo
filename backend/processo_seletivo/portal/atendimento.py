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
from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.editais.domain import secoes
from processo_seletivo.portal import obrigacoes as da_convocacao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.publicacoes.infrastructure import apresentacao

RESULTADO = "RESULTADO"
FECHADA = "FECHADA"
VENCIDA = "VENCIDA"
TAREFA_NO_GPS = "TAREFA_NO_GPS"
#: A comissão disse o que fazer por outro meio, ou que não há nada a fazer (Entrega C).
ORIENTADA = "ORIENTADA"
NADA_A_FAZER = "NADA_A_FAZER"
SO_NO_EDITAL = "SO_NO_EDITAL"
PARTE_FEITA = "PARTE_FEITA"
#: Entregue no local, com o registro da comissão: tudo, ou com algo a levar (217, Entrega 2).
RECEBIDA = "RECEBIDA"
A_LEVAR = "A_LEVAR"
#: As situações em que ainda se espera algo da pessoa, ou não se sabe se há.
A_FAZER = frozenset({TAREFA_NO_GPS, ORIENTADA, SO_NO_EDITAL, A_LEVAR})
#: As em que a página abre com o painel verde (231, FR-13311): ainda se espera a pessoa, ou não há o
#: que fazer. Quem já foi ao balcão e precisa voltar com algo lê primeiro o que falta.
COM_O_PAINEL = frozenset({TAREFA_NO_GPS, ORIENTADA, SO_NO_EDITAL, NADA_A_FAZER})
ABERTAS = A_FAZER | {PARTE_FEITA, NADA_A_FAZER, RECEBIDA}

TITULOS = {
    TAREFA_NO_GPS: da_convocacao.TITULO_ABERTA,
    ORIENTADA: da_convocacao.TITULO_ABERTA,
    SO_NO_EDITAL: da_convocacao.TITULO_ABERTA,
    NADA_A_FAZER: da_convocacao.TITULO_SEM_PROVIDENCIA,
    PARTE_FEITA: da_convocacao.TITULO_SEM_PROVIDENCIA,
    RECEBIDA: da_convocacao.TITULO_SEM_PROVIDENCIA,
    A_LEVAR: da_convocacao.TITULO_ABERTA,
    VENCIDA: da_convocacao.TITULO_ENCERRADA_PELO_PRAZO,
    FECHADA: da_convocacao.TITULO_ENCERRADA_PELO_PROCESSO,
    RESULTADO: da_convocacao.TITULO_DECIDIDA,
}
# O rótulo, pequeno, acima da ação, que é o título (FR-11816). O resultado não tem rótulo: ele é a
# resposta, e não um passo da pessoa.
SEU_PROXIMO_PASSO = "Seu próximo passo"
E_AGORA = "E agora?"
ROTULOS_DO_BLOCO = {
    TAREFA_NO_GPS: SEU_PROXIMO_PASSO,
    ORIENTADA: SEU_PROXIMO_PASSO,
    SO_NO_EDITAL: SEU_PROXIMO_PASSO,
    NADA_A_FAZER: SEU_PROXIMO_PASSO,
    PARTE_FEITA: SEU_PROXIMO_PASSO,
    RECEBIDA: SEU_PROXIMO_PASSO,
    A_LEVAR: SEU_PROXIMO_PASSO,
    VENCIDA: E_AGORA,
    FECHADA: E_AGORA,
    RESULTADO: "",
}

VER_O_EDITAL = "Ver o Edital publicado"
CONFERIR_O_QUE_ENVIOU = "Conferir o que você enviou"
CONFERIR_O_REQUERIMENTO = "Conferir o Requerimento de Matrícula enviado"
PREENCHER_O_REQUERIMENTO = "Preencher o Requerimento de Matrícula"
RESSALVA_SEM_PEDIDO = "Esta convocação ainda não é o resultado: a comissão o registra depois."
SE_ATENDEU_FORA = (
    "Se você já atendeu por outro meio, não precisa fazer mais nada. Guarde o comprovante, se "
    "recebeu um."
)
FALE_COM = "Fale com"
# O começo da frase do contato; o endereço entra depois, como link (FR-6415 da `156`).
DUVIDA = "Se tiver dúvida, fale com"
# --- Depois da vaga confirmada (241) ---
# **A página diz só o que o sistema sabe**: de onde vem a orientação, e nunca se ainda há o que
# fazer. *"Nenhuma outra ação é necessária"* não tem como sair daqui, porque a falta de texto não
# prova a falta de obrigação.
PROXIMOS_PASSOS = "Próximos passos"
NADA_MAIS_POR_AQUI = "Você não precisa enviar mais nada por aqui."
SIGA_A_COMISSAO = "Siga a orientação da comissão."
LEIA_E_ANOTE = "Leia as orientações do Edital e anote os prazos."
LEIA_O_EDITAL = "Leia as orientações do Edital."
# Vale também com a seção que só o sistema preencheu: dizer que ela não existe seria falso.
SEM_ORIENTACAO = "Veja no Edital se há outras providências."
FICOU_COM_DUVIDA = "Ficou com dúvida? Pergunte a"
PARA_SABER_O_QUE_VEM = "Para saber o que vem agora, pergunte a"
VER_OS_PROXIMOS_PASSOS = "Ver os próximos passos"
NAO_CONSEGUIU = "Se não conseguiu atender, fale com"
ENVIOU_E_NAO_APARECE = "Se você enviou algo que não aparece aqui, fale com"

# --- O que vem depois (FR-11817) -----------------------------------------------------------------
# Só promete o que a página faz: sem tarefa, ela passa a dizer que não há mais o que enviar.
QUANDO_TUDO_CHEGAR = (
    "Quando tudo chegar, esta página avisa que você não tem mais o que enviar.",
    "O resultado aparece nesta página.",
)
QUANDO_O_REQUERIMENTO_CHEGAR = (
    "Quando você enviar, esta página avisa que o Requerimento foi recebido.",
    "O resultado aparece nesta página.",
)
O_RESULTADO_APARECE = ("O resultado aparece nesta página.",)
NAO_APARECE_AQUI = (
    "O que é feito por outro meio não aparece aqui: se receber um comprovante, guarde."
)
DEPOIS_DE_ATENDER = (
    "A comissão registra o resultado, que aparece nesta página.",
    NAO_APARECE_AQUI,
)
A_COMISSAO_REGISTRA = ("A comissão registra o resultado, que aparece nesta página.",)
#: Com tarefa por aqui **e** orientação (FR-11802, FR-11883): uma não dispensa a outra.
ALEM_DO_ENVIO = "Além do envio por aqui"
RECEBEMOS_O_QUE_SE_PEDIU = "O que era para enviar por aqui já chegou."

# --- Onde você está ------------------------------------------------------------------------------
PERGUNTAR_COMO_ATENDER = "Perguntar como atender"
#: O segundo passo, pelo que foi pedido: (documentos, Requerimento).
O_QUE_SE_FEZ = {
    (True, True): "Enviar os documentos e preencher o Requerimento",
    (True, False): "Enviar os documentos",
    (False, True): "Preencher e enviar o Requerimento",
}
#: Com a forma declarada no Edital (217): o passo tem o nome do que se faz lá fora.
ENTREGA_PESSOAL = "Entrega pessoal dos documentos"
DOCUMENTOS_DA_INSCRICAO = "Documentos da inscrição"
JA_ENVIADOS = "Já enviados"
A_ENTREGA_NAO_APARECE = "A entrega não aparece aqui."
VER_O_QUE_LEVAR = "Ver o que levar"
LEVAR_O_QUE_FALTA = "Levar o que falta"
#: Por outro canal não se leva nada: é o que veio da inscrição e a comissão recusou.
APRESENTAR_O_QUE_FALTA = "Apresentar o que falta"
O_MOTIVO_ESTA_NA_LISTA = "O motivo está na lista abaixo."
NAO_FALTA_NADA_SEU = "Não falta nada seu."
VER_O_QUE_TER_EM_MAOS = "Ver o que ter em mãos"
SE_NENHUM_FOR_O_CASO = "Se nenhum for o seu caso, você não precisa fazer nada."
DEPOIS_DA_ENTREGA = (
    "A comissão confere os documentos e registra o resultado, que aparece nesta página.",
    "A entrega pessoal não aparece aqui: se receber um comprovante, guarde.",
)
MATRICULA_COM_OS_DA_INSCRICAO = "Sua matrícula usa os documentos que você enviou na inscrição."
VALEM_OS_DA_INSCRICAO = "Valem os documentos que você enviou na inscrição."
NAO_PRECISA_IR = "Não é preciso comparecer nem enviar de novo."
O_QUE_SE_PEDIU = {
    (True, True): "Envio dos documentos e do Requerimento",
    (True, False): "Envio dos documentos",
    (False, True): "Envio do Requerimento",
}
ATENDIMENTO_A_CONVOCACAO = "Atendimento à convocação"
#: Com quem está o passo em curso ou por vir (FR-11818).
COM_VOCE = " · com você"
COM_A_COMISSAO = " · com a comissão"
FEITO = "Feito"
AGORA = "Agora"
EM_PARALELO = "Em paralelo"
DEPOIS = "Depois"
PRAZO_ENCERRADO = "Prazo encerrado"
ENVIO_ENCERRADO = "Envio encerrado"
NADA_OBRIGATORIO = "Nada obrigatório"
NADA_PEDIDO = "Nada pedido"
SEM_REGISTRO = "Sem registro aqui"
#: Com a vaga confirmada: *"sem registro"* faria a pessoa achar que algo dela não chegou.
NADA_PENDENTE = "Nada pendente"

# **"Não aparece aqui", e não "não recebemos"**: lido por quem não conhece o portal, o segundo
# parecia dizer que o e-mail ou a entrega não chegou (leituras de 23/12/2026).
FORA_DO_GPS_NAO_APARECE = (
    "O que é feito por outro meio não aparece aqui; a comissão registra o resultado."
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
    chave: str = ""


@dataclass(frozen=True)
class PorOutroMeio:
    """A orientação do ato, como a comissão a escreveu (FR-11876)."""

    linhas: tuple
    #: Só quando a orientação vem **além** da tarefa: sozinha, ela é o próprio título do bloco.
    rotulo: str = ""
    titulo: str = ""


@dataclass(frozen=True)
class Passo:
    nome: str
    estado: str
    #: A regra da folha: `feito`, `agora`, `agora encerrado`, `encerrado` ou vazia. A cor só
    #: acompanha a palavra.
    marca: str = ""
    detalhe: str = ""

    @property
    def atual(self):
        return self.marca.split()[:1] == ["agora"]


@dataclass(frozen=True)
class Atendimento:
    situacao: str
    #: A ação da pessoa, no maior texto do bloco (FR-11816).
    titulo_do_bloco: str = ""
    frases: tuple = ()
    #: O que vem depois: quem age, onde aparece e como se sabe que terminou (FR-11817).
    depois: tuple = ()
    #: **No máximo uma**, e só onde há o que fazer (FR-11801).
    acao: Elo | None = None
    secundarios: tuple = ()
    trechos: tuple = ()
    #: Com a orientação da comissão, o Edital é conferência, e o trecho vem recolhido (D-009).
    trechos_abertos: bool = True
    por_outro_meio: PorOutroMeio | None = None
    #: O convite a ler o trecho, ou a lista, **só da página que os mostra**: o acompanhamento lê
    #: `frases`, e ali
    #: *"abaixo"* não teria o que apontar.
    convite_ao_trecho: str = ""
    contato: str = ""
    ao_perguntar: str = ""
    #: O que ler, conforme a origem da orientação; só com a vaga confirmada (241, FR-14304).
    guia: str = ""
    cabe_a_consequencia: bool = False
    ressalva: str = ""
    passos: tuple = ()
    #: O que vem depois do resultado, e o caminho dele (FR-6410 a FR-6414 da `156`).
    proximo_passo: str = ""
    proximo_passo_no_edital: Elo | None = None
    proximo_passo_fim: str = "."
    #: O desfecho encerrou a convocação sem incluir a pessoa.
    encerrou_sem_incluir: bool = False
    #: O que era obrigatório pelo portal chegou todo: vale também depois do prazo, em que a página
    #: segue esperando a comissão (236, FR-13824).
    tudo_recebido: bool = False

    @property
    def vaga_confirmada(self):
        """A comissão registrou um resultado que inclui a pessoa (241)."""
        return self.situacao == RESULTADO and not self.encerrou_sem_incluir

    @property
    def titulo(self):
        if self.vaga_confirmada:
            return da_convocacao.TITULO_VAGA_CONFIRMADA
        return TITULOS[self.situacao]

    @property
    def rotulo_do_bloco(self):
        return ROTULOS_DO_BLOCO[self.situacao]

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
    def vez_da_pessoa(self):
        """Esta convocação espera algo da pessoa agora."""
        return self.situacao in A_FAZER

    @property
    def marca(self):
        """A regra da folha para o bloco: pede ação, não pede, ou está encerrado.

        O verde é de quem cumpriu ou foi incluído: um indeferimento em verde diria o contrário do
        que está escrito.
        """
        if self.vez_da_pessoa:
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
    canal="",
    orientacao=None,
    fuso=None,
    a_levar=None,
    agora=None,
):
    """O atendimento da convocação vigente.

    `obrigacoes` é a projeção da `118`, ou `None` sem documento pedido; `politica`, a
    `Disponibilidade` do Requerimento; `requerimento`, o chamado dele na tela (`"preencher"`,
    `"conferir"` ou vazio), que já não oferece o que o comando recusaria (FR-1098 da `059`).
    `canal` é o atendimento da unidade: sem ele, não há a quem perguntar (FR-11820). `orientacao` é
    a do ato, ou `None`, e `fuso`, o da instalação, em que o início dela se lê: com a forma
    declarada no Edital, ela já vem composta (217, `convocacao/domain/forma_de_atender.py`).
    `a_levar` é a lista do que se apresenta fora do portal, e `agora`, o instante da requisição.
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
        canal=canal,
        orientacao=orientacao,
        fuso=fuso,
        a_levar=a_levar,
        agora=agora,
    )
    situacao = _situacao(lido)
    campos = {
        RESULTADO: _resultado,
        FECHADA: _fechada,
        VENCIDA: _vencida,
        NADA_A_FAZER: _nada_a_fazer,
        TAREFA_NO_GPS: _tarefa_e_orientacao,
        ORIENTADA: _orientada,
        SO_NO_EDITAL: _so_no_edital,
        PARTE_FEITA: _parte_feita,
        RECEBIDA: _recebida,
        A_LEVAR: _levar_o_que_falta,
    }[situacao](lido)
    return Atendimento(
        situacao=situacao,
        cabe_a_consequencia=(
            situacao in A_FAZER
            and lido.prazo_correndo
            # Com orientação, há o que atender mesmo a quem o condicional não alcança.
            and (lido.orientada or not lido.so_condicional)
            and not lido.so_se_for_o_caso
        ),
        ressalva=_ressalva(lido, situacao),
        passos=_passos(lido, situacao),
        tudo_recebido=lido.pede_obrigatorio and lido.obrigatorio_todo_recebido,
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
    canal: str
    orientacao: object = None
    fuso: object = None
    a_levar: object = None
    agora: object = None

    @property
    def do_edital(self):
        """A forma de atender é a que o Edital declara (217)."""
        return getattr(self.orientacao, "do_edital", False)

    @property
    def entrega_pessoal(self):
        return self.do_edital and self.orientacao.tipo == da_orientacao.PRESENCIAL

    @property
    def so_se_for_o_caso(self):
        """Só documento condicional a levar, e nada pelo portal: quem não está no caso não deve."""
        return (
            self.a_levar is not None
            and self.a_levar.so_se_for_o_caso
            and not self.requerimento_na_chamada
        )

    @property
    def recebida(self):
        """A comissão registrou tudo o que se leva, e o portal não espera mais nada."""
        return (
            self.a_levar is not None
            and self.a_levar.recebida
            and not (self.requerimento_na_chamada and not self.requerimento_enviado)
        )

    @property
    def orientada(self):
        """A comissão mandou atender por outro meio."""
        return self.orientacao is not None and (self.orientacao.tipo != da_orientacao.NADA_A_FAZER)

    @property
    def nada_a_fazer(self):
        return self.orientacao is not None and not self.orientada

    @property
    def linhas_da_orientacao(self):
        return da_orientacao.linhas(self.orientacao, vencimento=self.vencimento, fuso=self.fuso)

    @property
    def incluida(self):
        """O resultado registrado confirma a vaga da pessoa (241)."""
        return (
            self.desfecho is not None
            and self.desfecho.especie in convocacao_nomes.DESFECHOS_QUE_INCLUEM
        )

    @property
    def trechos(self):
        return trechos_do_edital(self.conteudo)

    @property
    def so_resta_perguntar(self):
        """O Edital também não diz nada sobre convocação e matrícula, e há a quem perguntar."""
        return bool(self.canal) and not self.trechos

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
    def so_condicional(self):
        return self.obrigacoes is not None and self.obrigacoes.so_condicional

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
    # Antes do prazo vencido: não havia prazo a cumprir (FR-11881).
    if lido.nada_a_fazer:
        return NADA_A_FAZER
    # Também antes do prazo vencido: a parte da pessoa está feita, e nada mais a vence (217).
    if lido.recebida:
        return RECEBIDA
    if lido.estado == convocacao_nomes.CONVOCADO_VENCIMENTO_DECORRIDO:
        return VENCIDA
    if (lido.obrigacoes is not None and lido.obrigacoes.tarefas) or lido.requerimento_a_preencher:
        return TAREFA_NO_GPS
    if lido.a_levar is not None and lido.a_levar.pendentes:
        return A_LEVAR
    if lido.orientada:
        return ORIENTADA
    # O Requerimento pedido, não enviado e que a política não deixa preencher agora também cai no
    # Edital: "nada a fazer" seria falso.
    if lido.obrigacoes is None and not (lido.requerimento_na_chamada and lido.requerimento_enviado):
        return SO_NO_EDITAL
    return PARTE_FEITA


def _tarefa(lido):
    o = lido.obrigacoes
    if o is not None:
        so_o_requerimento = not o.tarefas_de_documento
        return {
            "titulo_do_bloco": o.titulo_do_que_falta,
            "frases": (o_que_fazer.SE_NAO_FOR_O_SEU_CASO,) if o.so_condicional else (),
            "acao": Elo(o.acao.rotulo, f"#{o.acao.ancora}"),
            "depois": _depois_de_enviar(o, so_o_requerimento),
        }
    return {
        "titulo_do_bloco": o_que_fazer.PREENCHER_E_ENVIAR,
        "frases": (o_que_fazer.SO_O_REQUERIMENTO,),
        "depois": QUANDO_O_REQUERIMENTO_CHEGAR,
        "acao": Elo(PREENCHER_O_REQUERIMENTO, lido.pagina_do_requerimento),
    }


def _tarefa_e_orientacao(lido):
    campos = _tarefa(lido)
    if lido.orientada:
        campos["por_outro_meio"] = PorOutroMeio(
            linhas=lido.linhas_da_orientacao,
            rotulo=ALEM_DO_ENVIO,
            titulo=da_orientacao.titulo(lido.orientacao),
        )
        campos["depois"] = (*campos["depois"], NAO_APARECE_AQUI)
    return campos


def _orientada(lido):
    """O que a comissão mandou fazer, e o que já chegou por aqui, se algo foi pedido."""
    recebido = ""
    if lido.obrigacoes is not None:
        recebido = RECEBEMOS_O_QUE_SE_PEDIU if lido.pede_obrigatorio else ""
    elif lido.requerimento_enviado:
        recebido = requerimento_recebido(lido.politica)
    return {
        "titulo_do_bloco": da_orientacao.titulo(lido.orientacao),
        "por_outro_meio": PorOutroMeio(linhas=lido.linhas_da_orientacao),
        "frases": _sem_vazias(recebido, SE_NENHUM_FOR_O_CASO if lido.so_se_for_o_caso else ""),
        "acao": _acao_de_quem_atende_fora(lido),
        "depois": DEPOIS_DA_ENTREGA if lido.entrega_pessoal else DEPOIS_DE_ATENDER,
        "contato": DUVIDA if lido.canal else "",
        "secundarios": (*lido.conferir_o_requerimento, Elo(VER_O_EDITAL, lido.edital)),
        "trechos": lido.trechos,
        "trechos_abertos": False,
    }


def _recebida(lido):
    em = da_convocacao.data_e_hora(lido.a_levar.registrado_em)
    return {
        "titulo_do_bloco": (
            o_que_fazer.AGUARDAR_A_ANALISE
            if lido.a_levar.em_analise
            else o_que_fazer.AGUARDAR_O_RESULTADO
        ),
        "frases": (f"Recebemos os seus documentos. Registrado em {em}.", NAO_FALTA_NADA_SEU),
        "depois": O_RESULTADO_APARECE,
        "secundarios": (*lido.conferir_o_requerimento, Elo(VER_O_EDITAL, lido.edital)),
    }


def _levar_o_que_falta(lido):
    """O que faltou, com o motivo na lista, e o local e o prazo de novo (217, P-09)."""
    n = len(lido.a_levar.pendentes)
    return {
        "titulo_do_bloco": _titulo_do_que_falta(lido),
        "frases": (
            f"A comissão registrou que {'falta' if n == 1 else 'faltam'} "
            f"{o_que_fazer.documentos(n)}.",
        ),
        "convite_ao_trecho": O_MOTIVO_ESTA_NA_LISTA,
        "por_outro_meio": PorOutroMeio(linhas=lido.linhas_da_orientacao),
        "acao": Elo(
            VER_O_QUE_LEVAR if lido.entrega_pessoal else VER_O_QUE_TER_EM_MAOS, "#o-que-levar"
        ),
        # Sem *"a entrega não aparece aqui"*: a lista abaixo mostra o que já se registrou.
        "depois": DEPOIS_DA_ENTREGA[:1] if lido.entrega_pessoal else DEPOIS_DE_ATENDER,
        "contato": DUVIDA if lido.canal else "",
        "secundarios": (Elo(VER_O_EDITAL, lido.edital),),
    }


def _titulo_do_que_falta(lido):
    return LEVAR_O_QUE_FALTA if lido.entrega_pessoal else APRESENTAR_O_QUE_FALTA


def _ver_a_lista(lido):
    return VER_O_QUE_LEVAR if lido.entrega_pessoal else VER_O_QUE_TER_EM_MAOS


def _acao_de_quem_atende_fora(lido):
    """A lista do que levar, ou o endereço em que se atende: a única ação que a página tem a dar."""
    local = lido.orientacao.local or ""
    if not lido.entrega_pessoal and lido.do_edital and local.startswith(("https://", "http://")):
        if " " not in local.strip():
            return Elo(f"Abrir {local.split('//', 1)[1].split('/', 1)[0]}", local.strip())
    if lido.a_levar is not None and lido.a_levar.ha_o_que_levar:
        return Elo(_ver_a_lista(lido), "#o-que-levar")
    return None


def _nada_a_fazer(lido):
    if lido.do_edital:
        # Quem disse foi o Edital, e a razão é a dele (217, FR-12072).
        porque = (
            MATRICULA_COM_OS_DA_INSCRICAO
            if lido.conteudo.get("matriculationRequest")
            or _titulo_da_secao(lido.conteudo, "matricula")
            else VALEM_OS_DA_INSCRICAO
        )
        frases = (f"{porque} {NAO_PRECISA_IR}",)
    else:
        frases = (da_orientacao.POR_QUE_NADA,)
    return {
        "titulo_do_bloco": da_orientacao.NAO_PRECISA_FAZER_NADA,
        "frases": frases,
        "depois": A_COMISSAO_REGISTRA,
        "contato": DUVIDA if lido.canal else "",
        "secundarios": (Elo(VER_O_EDITAL, lido.edital),),
    }


def _depois_de_enviar(obrigacoes, so_o_requerimento):
    if obrigacoes.so_condicional:
        # Quem não está no caso não vai enviar, e a página não mudaria para essa pessoa.
        return O_RESULTADO_APARECE
    return QUANDO_O_REQUERIMENTO_CHEGAR if so_o_requerimento else QUANDO_TUDO_CHEGAR


def _so_no_edital(lido):
    """Nada se pede por aqui, e ninguém disse como atender (FR-11820).

    **O trecho do Edital vem antes da pergunta**: em metade dos modelos, é ele que diz que não há
    nada a fazer, e mandar perguntar preocupava a pessoa e enchia a caixa da equipe.
    """
    protocolo = getattr(lido.inscricao, "protocolo", "")
    if lido.so_resta_perguntar:
        return {
            "titulo_do_bloco": o_que_fazer.PERGUNTAR,
            "frases": _sem_vazias(
                o_que_fazer.SEM_ORIENTACAO,
                o_que_fazer.ESCREVA_JA if lido.prazo_correndo else "",
                lido.linha_do_requerimento,
            ),
            "contato": FALE_COM,
            "ao_perguntar": o_que_fazer.ao_perguntar_como_atender(protocolo),
            "secundarios": (*lido.conferir_o_requerimento, Elo(VER_O_EDITAL, lido.edital)),
        }
    edital = Elo(VER_O_EDITAL, lido.edital)
    return {
        "titulo_do_bloco": o_que_fazer.VER_NO_EDITAL,
        "frases": _sem_vazias(
            o_que_fazer.SEM_PEDIDO,
            o_que_fazer.FACA_NO_PRAZO if lido.prazo_correndo else "",
            lido.linha_do_requerimento,
        ),
        "convite_ao_trecho": o_que_fazer.LEIA_O_TRECHO if lido.trechos else "",
        "trechos": lido.trechos,
        "contato": DUVIDA if lido.canal else "",
        "ao_perguntar": o_que_fazer.ao_perguntar(protocolo),
        # Com o trecho na tela, o Edital inteiro é conferência; sem ele, é a ação.
        "acao": None if lido.trechos else edital,
        "secundarios": lido.conferir_o_requerimento + ((edital,) if lido.trechos else ()),
    }


def _parte_feita(lido):
    o = lido.obrigacoes
    if o is None:
        return {
            "titulo_do_bloco": o_que_fazer.AGUARDAR_A_ANALISE,
            "depois": O_RESULTADO_APARECE,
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
    if not lido.pede_obrigatorio:
        titulo = o_que_fazer.NADA_OBRIGATORIO
    elif o.conferencia_terminada:
        # A análise acabou: *"aguardar a análise"* contradiria a frase logo abaixo (154, FR-6205).
        titulo = o_que_fazer.AGUARDAR_O_RESULTADO
    else:
        titulo = o_que_fazer.AGUARDAR_A_ANALISE
    return {
        "titulo_do_bloco": titulo,
        "depois": O_RESULTADO_APARECE,
        "frases": _sem_vazias(o.frase_de_conclusao, o.frase_do_opcional),
        "secundarios": secundarios,
    }


def _vencida(lido):
    return {"titulo_do_bloco": o_que_fazer.AGUARDAR_O_RESULTADO, **_depois_do_prazo(lido)}


def _depois_do_prazo(lido):
    secundarios = lido.conferir_o_requerimento + (Elo(VER_O_EDITAL, lido.edital),)
    if lido.obrigacoes is not None:
        # A frase do contato sai do texto e volta com o endereço em link; o que ficou sem envio está
        # no resumo, logo abaixo.
        return {
            "frases": (
                *lido.obrigacoes.frase_do_fechamento[:-1],
                *_sem_vazias(SE_ATENDEU_FORA if lido.orientada else ""),
            ),
            "contato": ENVIOU_E_NAO_APARECE,
            "secundarios": (Elo(VER_O_EDITAL, lido.edital),),
        }
    decorrido = da_convocacao.frase_do_prazo_decorrido(lido.vencimento)
    if lido.a_levar is not None and lido.a_levar.pendentes:
        # O que faltou, sem mandar levar: o prazo passou (217).
        faltou = o_que_fazer.juntar(documento.nome for documento in lido.a_levar.pendentes)
        return {
            "frases": (decorrido, f"Faltou: {faltou}."),
            "contato": NAO_CONSEGUIU,
            "secundarios": secundarios,
        }
    if lido.pede_algo:
        return {
            "frases": (
                decorrido,
                *_sem_vazias(lido.linha_do_requerimento, SE_ATENDEU_FORA if lido.orientada else ""),
            ),
            "contato": ENVIOU_E_NAO_APARECE,
            "secundarios": secundarios,
        }
    # **Nada de "algo enviado"** (FR-11808): esta convocação não pediu envio nenhum.
    return {
        "frases": (decorrido, SE_ATENDEU_FORA),
        "contato": NAO_CONSEGUIU,
        "secundarios": secundarios,
    }


def _fechada(lido):
    return {"titulo_do_bloco": o_que_fazer.NADA_MAIS_A_ENVIAR, **_com_o_processo_encerrado(lido)}


def _com_o_processo_encerrado(lido):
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


def _vaga_confirmada(lido):
    """A vaga é da pessoa: o que ela já terminou aqui, e onde ler os próximos passos (241).

    **O trecho na página, e não um link**: o link abria o documento inteiro, e a pessoa ainda
    precisava achar nele a seção que o título prometia.
    """
    trechos = trechos_depois_da_vaga(lido.conteudo)
    if not trechos:
        guia = SEM_ORIENTACAO
    else:
        guia = LEIA_E_ANOTE if trechos[0].chave == ACESSO_AO_CURSO else LEIA_O_EDITAL
    return {
        "titulo_do_bloco": PROXIMOS_PASSOS,
        "frases": _sem_vazias(
            NADA_MAIS_POR_AQUI,
            lido.linha_do_requerimento if lido.obrigacoes is None else "",
        ),
        "guia": guia,
        "trechos": trechos,
        "contato": FICOU_COM_DUVIDA if trechos else PARA_SABER_O_QUE_VEM,
        "ao_perguntar": o_que_fazer.ao_perguntar(getattr(lido.inscricao, "protocolo", "")),
        "secundarios": (() if lido.obrigacoes is not None else lido.conferir_o_requerimento)
        + (Elo(VER_O_EDITAL, lido.edital),),
    }


def _resultado(lido):
    if lido.incluida:
        return _vaga_confirmada(lido)
    texto, elo, fim = _proximo_passo(lido)
    secundarios = () if lido.obrigacoes is not None else lido.conferir_o_requerimento
    if elo is None:
        secundarios += (Elo(VER_O_EDITAL, lido.edital),)
    return {
        "titulo_do_bloco": f"Resultado registrado: {lido.rotulo_do_desfecho}",
        "frases": _sem_vazias(lido.linha_do_requerimento if lido.obrigacoes is None else ""),
        "proximo_passo": texto,
        "proximo_passo_no_edital": elo,
        "proximo_passo_fim": fim,
        "encerrou_sem_incluir": True,
        "contato": DUVIDA,
        "secundarios": secundarios,
    }


def _proximo_passo(lido):
    """O caminho para recorrer, **só do Edital publicado** (FR-6414 da `156`, FR-11809)."""
    if lido.desfecho.especie == convocacao_nomes.INDEFERIMENTO:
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


def _nome_da_acao(lido, situacao):
    """O segundo passo tem o nome do que se pediu, e não *"Sua parte"* (FR-11818).

    Aberta, é a ação. **Encerrada, é o que se pediu, em nome e não em verbo**: *"Preencher e
    enviar"* ao lado de *"Prazo encerrado"* convidaria a um ato que não existe mais.
    """
    o = lido.obrigacoes
    if situacao == TAREFA_NO_GPS:
        if o is not None:
            return o.nome_do_passo
        return o_que_fazer.nome_do_passo(a_corrigir=0, a_enviar=0, requerimento=True)
    if situacao == SO_NO_EDITAL:
        return PERGUNTAR_COMO_ATENDER if lido.so_resta_perguntar else o_que_fazer.VER_NO_EDITAL
    if situacao == ORIENTADA:
        return da_orientacao.titulo(lido.orientacao)
    if lido.do_edital and lido.nada_a_fazer:
        return DOCUMENTOS_DA_INSCRICAO
    if lido.entrega_pessoal and not lido.requerimento_na_chamada:
        return ENTREGA_PESSOAL
    documentos = o is not None and o.pede_documento_obrigatorio
    pedido = (documentos, lido.requerimento_na_chamada)
    if situacao == PARTE_FEITA:
        return O_QUE_SE_FEZ.get(pedido, "Enviar documento opcional")
    return O_QUE_SE_PEDIU.get(pedido, ATENDIMENTO_A_CONVOCACAO)


def _sua_parte(lido, situacao):
    nome = _nome_da_acao(lido, situacao)
    if situacao == TAREFA_NO_GPS:
        # O Requerimento que falta já está no nome do passo.
        return Passo(nome, AGORA + COM_VOCE, "agora", _contagens(lido, "A corrigir", "A enviar"))
    if situacao == RECEBIDA:
        return Passo(ENTREGA_PESSOAL, FEITO, "feito")
    if situacao == A_LEVAR:
        return Passo(_titulo_do_que_falta(lido), AGORA + COM_VOCE, "agora")
    if situacao == ORIENTADA and (a_partir := _antes_do_inicio(lido)):
        # Ainda não começou: *"agora"* mandaria a pessoa ao local antes da hora (217).
        return Passo(nome, a_partir + COM_VOCE, "agora")
    if situacao in (ORIENTADA, SO_NO_EDITAL):
        return Passo(nome, AGORA + COM_VOCE, "agora")
    if lido.do_edital and lido.nada_a_fazer:
        return Passo(nome, JA_ENVIADOS, "feito")
    if lido.entrega_pessoal and situacao == VENCIDA and not lido.requerimento_na_chamada:
        return Passo(nome, PRAZO_ENCERRADO, "encerrado", A_ENTREGA_NAO_APARECE)
    if lido.pede_obrigatorio:
        if situacao == RESULTADO and lido.incluida and not lido.obrigatorio_todo_recebido:
            return Passo(nome, NADA_PENDENTE, "feito")
        # Com orientação, *"feito"* afirmaria o que o sistema não viu (FR-11805).
        if lido.obrigatorio_todo_recebido and not lido.orientada:
            return Passo(nome, FEITO, "feito")
        # Com o resultado, ou com o Processo encerrado antes do vencimento, dizer "prazo encerrado"
        # inventaria um prazo que talvez não tenha vencido.
        estado = PRAZO_ENCERRADO if situacao == VENCIDA else ENVIO_ENCERRADO
        return Passo(nome, estado, "encerrado")
    if lido.nada_a_fazer:
        return Passo(nome, NADA_PEDIDO, "encerrado")
    so_opcional = lido.pede_algo and not lido.orientada
    if situacao == RESULTADO and lido.incluida and not so_opcional:
        return Passo(nome, NADA_PENDENTE, "feito")
    return Passo(nome, NADA_OBRIGATORIO if so_opcional else SEM_REGISTRO, "encerrado")


def _antes_do_inicio(lido):
    inicio = lido.orientacao.inicio
    if inicio is None or lido.agora is None or lido.agora >= inicio:
        return ""
    return f"A partir de {da_convocacao.data_e_hora(inicio)}"


def _com_a_comissao(lido, situacao):
    nome = "Análise pela comissão"
    contagens = _contagens(lido, "Aguardando conferência", "Conferidos")
    if situacao == RESULTADO:
        return Passo(nome, FEITO, "feito")
    if situacao == FECHADA:
        # **Ninguém mais confere nem registra** (D-015 da `118`): "agora" prometeria um ato que o
        # sistema recusa.
        return Passo(nome, f"Processo {_participio(lido)}", "encerrado")
    if situacao == TAREFA_NO_GPS:
        if contagens or lido.requerimento_enviado:
            return Passo(nome, EM_PARALELO + COM_A_COMISSAO, "", contagens)
        return Passo(nome, DEPOIS + COM_A_COMISSAO)
    if situacao == A_LEVAR:
        return Passo(nome, DEPOIS + COM_A_COMISSAO)
    if situacao in (ORIENTADA, SO_NO_EDITAL):
        return Passo(nome, DEPOIS + COM_A_COMISSAO, "", FORA_DO_GPS_NAO_APARECE)
    if situacao == VENCIDA:
        return Passo(
            nome,
            AGORA + COM_A_COMISSAO,
            "agora",
            AINDA_VAI_REGISTRAR if lido.pede_algo else FORA_DO_GPS_NAO_APARECE,
        )
    terminou = (
        (lido.obrigacoes is not None and lido.obrigacoes.conferencia_terminada)
        # Recebido no local, já se conferiu; sem nada pedido, não há o que analisar (217).
        or (situacao == RECEBIDA and not lido.a_levar.em_analise)
        or (situacao == NADA_A_FAZER and lido.do_edital)
    )
    detalhe = AINDA_VAI_REGISTRAR if terminou else A_ANALISE_NAO_TERMINOU
    return Passo(nome, AGORA + COM_A_COMISSAO, "agora", " ".join(_sem_vazias(contagens, detalhe)))


def _o_resultado(lido, situacao):
    nome = "Resultado da convocação"
    if situacao == RESULTADO:
        # Resultado que não inclui a pessoa não leva o verde do passo atual.
        marca = "agora" if lido.incluida else "agora encerrado"
        return Passo(nome, lido.rotulo_do_desfecho or "Registrado", marca)
    if situacao == FECHADA:
        return Passo(nome, SEM_REGISTRO, "encerrado")
    return Passo(nome, DEPOIS, "", APARECE_AQUI)


# --- O trecho do Edital --------------------------------------------------------------------------


def trechos_do_edital(conteudo):
    """O texto publicado das seções de matrícula e de convocação que não estão vazias (D-009).

    Inteiro, com o título que o Edital lhe deu, e sem resumo nem dedução: quem interpreta o Edital
    não é o sistema (FR-11803).
    """
    trechos = []
    # A matrícula primeiro: é nela que os modelos dizem se há o que fazer.
    for chave in ("matricula", "convocacao"):
        texto = _texto_da_secao(conteudo, chave)
        if texto:
            trechos.append(Trecho(_titulo_da_secao(conteudo, chave), texto))
    return tuple(trechos)


def trecho_do_recurso(conteudo):
    """O que o Edital diz sobre recorrer, para onde a página só cita o título; vazio sem a seção."""
    titulo, texto = _titulo_da_secao(conteudo, "recursos"), _texto_da_secao(conteudo, "recursos")
    return (Trecho(titulo, texto),) if titulo and texto else ()


ACESSO_AO_CURSO = "acesso-ao-curso"
# As partes que o documento reúne sob a matrícula, com ela por último (241, FR-14302).
_DA_MATRICULA = next(s for s in secoes.APRESENTACAO if s.principal == "matricula")
DEPOIS_DA_VAGA = (
    *(parte for parte in _DA_MATRICULA.ordem if parte != _DA_MATRICULA.principal),
    _DA_MATRICULA.principal,
)


def trechos_depois_da_vaga(conteudo):
    """O que o Edital publicou para depois da vaga, uma seção por trecho (241, FR-14302).

    **O acesso ao curso primeiro**: é onde os Editais dizem quando chega a senha e em quantos dias a
    matrícula se cancela por falta de acesso. Junto das regras da matrícula, como o documento o
    traz, esse prazo ficava no meio de quase cinco mil caracteres.

    **Sem nenhuma, a da convocação**: é nela que o Edital de bolsista diz como virão as orientações.
    Com as outras, ela não entra: fala de como se é chamado, e a pessoa já foi.
    """
    textos = _textos(conteudo)
    for chaves in (DEPOIS_DA_VAGA, ("convocacao",)):
        trechos = tuple(
            Trecho(_titulo_da_parte(conteudo, chave), textos[chave], chave)
            for chave in chaves
            if textos.get(chave)
        )
        if trechos:
            return trechos
    return ()


def _titulo_da_parte(conteudo, chave):
    """O da seção; por perguntas, a parte que o documento põe sob outra tem o nome do catálogo."""
    if secoes.apresentacao_de(conteudo) == secoes.POR_PERGUNTAS:
        return secoes.POR_CHAVE[chave].title
    return _titulo_da_secao(conteudo, chave)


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
